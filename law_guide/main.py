"""FastAPI application for Law Guide Ontario."""
from __future__ import annotations

import os
import json
import re
import uuid
import httpx
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request as StarletteRequest
from starlette.responses import PlainTextResponse, Response

from law_guide.security.pii_guard import guard_outbound_text
from law_guide.services.legal_services import calculate_n12_date_check, match_guided_pathway, search_legal_sources
from law_guide.services.packet_service import create_packet, create_packet_pdf

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES = Jinja2Templates(directory=str(BASE_DIR / "templates"))

Locale = Literal["en-CA", "fr-CA"]
Topic = Literal["housing", "employment", "family", "income-assistance", "consumer"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class SearchRequest(StrictModel):
    query: str = Field(min_length=3, max_length=500)
    locale: Locale


class PathwayRequest(StrictModel):
    legal_topic: Topic
    issue_type: str = Field(min_length=1, max_length=80)
    locale: Locale


class DateCheckRequest(StrictModel):
    notice_type: str = Field(max_length=12)
    date_received: date
    termination_date: date
    n12_reason: Literal["landlord_personal_use", "purchaser_personal_use", "unknown"]
    locale: Locale


class SourceItem(StrictModel):
    title: str = Field(min_length=1, max_length=250)
    publisher: str = Field(default="", max_length=250)
    url: str = Field(min_length=1, max_length=1000)


class PacketRequest(StrictModel):
    legal_topic: Topic
    summary: str = Field(min_length=1, max_length=1800)
    locale: Locale
    pathway_title: str = Field(min_length=1, max_length=180)
    checklist: list[str] = Field(default_factory=list, max_length=20)
    next_steps: list[str] = Field(default_factory=list, max_length=12)
    sources: list[SourceItem] = Field(default_factory=list, max_length=10)


class ClinicReferralRequest(StrictModel):
    recipient_id: str = Field(pattern=r"^[a-z0-9-]{2,100}$")
    consent: Literal[True]
    consent_version: Literal["2026-12-17-v1"]
    idempotency_key: str = Field(pattern=r"^[0-9a-fA-F-]{36}$")
    locale: Locale
    legal_topic: Topic
    full_name: str = Field(min_length=2, max_length=160)
    email: str = Field(default="", max_length=254)
    phone: str = Field(default="", max_length=40)
    preferred_contact: Literal["email", "phone"]
    summary: str = Field(min_length=10, max_length=1800)

    @model_validator(mode="after")
    def validate_contact(self):
        if self.preferred_contact == "email" and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", self.email):
            raise ValueError("Enter a valid email address for the selected contact method.")
        if self.preferred_contact == "phone" and len(re.sub(r"\D", "", self.phone)) < 10:
            raise ValueError("Enter a valid phone number for the selected contact method.")
        if self.email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", self.email):
            raise ValueError("Enter a valid email address.")
        if self.phone and not 10 <= len(re.sub(r"\D", "", self.phone)) <= 15:
            raise ValueError("Enter a valid phone number.")
        if not self.email and not self.phone:
            raise ValueError("Provide an email address or phone number.")
        if not guard_outbound_text(self.summary)["allowed"]:
            raise ValueError("Remove identifying numbers, addresses and contact details from the summary. Contact details have separate fields.")
        return self


app = FastAPI(
    title="Law Guide Ontario",
    description="Bilingual, source-backed legal information and guided pathways for Ontario.",
    version="1.0.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
app.mount("/agents", StaticFiles(directory=str(BASE_DIR / "data" / "agents")), name="agent-artifacts")


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: StarletteRequest, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        response.headers.setdefault("Cache-Control", "no-store" if request.url.path.startswith("/api/") else "no-cache")
        peer_url = os.getenv("CLINIC_FINDER_URL", "http://127.0.0.1:8001").rstrip("/")
        peer_origin = f"{urlparse(peer_url).scheme}://{urlparse(peer_url).netloc}"
        csp = "; ".join([
            "default-src 'self'",
            "base-uri 'self'",
            "form-action 'self'",
            "frame-ancestors 'none'",
            "object-src 'none'",
            "img-src 'self' data:",
            "font-src 'self' data:",
            "style-src 'self'",
            "script-src 'self'",
            f"connect-src 'self' https: http://localhost:* http://127.0.0.1:* {peer_origin}",
        ])
        response.headers.setdefault("Content-Security-Policy", csp)
        if request.method in {"GET", "HEAD", "OPTIONS"} and (
            request.url.path in {"/agent-manifest.json", "/links.json"}
            or request.url.path.startswith("/agents/")
        ):
            response.headers["Access-Control-Allow-Origin"] = "*"
            response.headers["Access-Control-Allow-Methods"] = "GET, HEAD, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "Accept, Content-Type"
            response.headers["Vary"] = "Origin"
        return response


app.add_middleware(SecurityHeadersMiddleware)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"error": "Enter valid information and try again."}, status_code=422)
    return PlainTextResponse("The submitted information is not valid.", status_code=422)


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"error": "The request could not be completed."}, status_code=exc.status_code)
    return PlainTextResponse("Page not found.", status_code=exc.status_code)


@app.get("/", response_class=HTMLResponse, name="home")
async def home(request: Request, lang: str | None = None):
    locale = lang if lang in {"en-CA", "fr-CA"} else request.cookies.get("lgo_locale", "en-CA")
    if locale not in {"en-CA", "fr-CA"}:
        locale = "en-CA"
    peer_url = os.getenv("CLINIC_FINDER_URL", "http://127.0.0.1:8001").rstrip("/")
    response = TEMPLATES.TemplateResponse(
        request,
        "index.html",
        {
            "locale": locale,
            "clinic_finder_url": peer_url,
        },
    )
    response.set_cookie("lgo_locale", locale, max_age=31536000, samesite="lax", secure=request.url.scheme == "https")
    return response


@app.get("/agent-manifest.json")
async def agent_manifest():
    peer_url = os.getenv("CLINIC_FINDER_URL", "http://127.0.0.1:8001").rstrip("/")
    parsed_peer = urlparse(peer_url)
    peer_origin = f"{parsed_peer.scheme}://{parsed_peer.netloc}"
    manifest = {
        "version": 1,
        "site": {
            "name": "Law Guide Ontario",
            "description": "Bilingual, source-backed Ontario legal information and guided pathways.",
        },
        "networks": [{
            "name": "ontario_justice",
            "front_man": "triage_front_man",
            "hocon": "/agents/ontario_justice.network.json",
        }],
        "llm_router": {
            "mode": "visitor-byok",
            "protocol": "openai-chat-completions-compatible",
            "default_configured": False,
            "supported_profiles": ["openai", "openrouter", "otari", "ollama", "custom"],
        },
        "peer_policy": {"allow_origins": [peer_origin]},
        "capabilities": {"site_actions": ["search_legal_qa", "match_guided_pathway", "calculate_legal_deadline", "update_intake_checklist", "prepare_printable_packet"]},
    }
    return JSONResponse(manifest, headers={"Access-Control-Allow-Origin": "*", "Cache-Control": "public, max-age=300"})


@app.get("/links.json")
async def published_links():
    peer_url = os.getenv("CLINIC_FINDER_URL", "http://127.0.0.1:8001").rstrip("/")
    return JSONResponse({
        "version": 1,
        "networks": {
            "ontario_justice": {
                "clinic_directory": f"{peer_url}/agents/clinic_finder"
            }
        }
    }, headers={"Access-Control-Allow-Origin": "*", "Cache-Control": "public, max-age=300"})


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "service": "law-guide-ontario",
        "legal_coverage": [
            "housing:n12_landlord_personal_use",
            "housing:repairs_or_maintenance",
            "housing:rent_or_payment",
            "housing:rent_increase",
            "employment:unpaid_wages",
            "employment:termination",
            "employment:workplace_harassment",
            "employment:workplace_safety",
            "family:separation_or_divorce",
            "family:child_or_spousal_support",
            "family:family_safety",
            "income-assistance:benefits_application",
            "income-assistance:benefits_denial_or_cutoff",
            "consumer:refund_or_product",
            "consumer:debt_or_collections",
            "consumer:debt_lawsuit",
            "consumer:scam_or_identity_theft",
        ],
        "triage_topics": ["housing", "employment", "family", "income-assistance", "consumer"],
        "locales": ["en-CA", "fr-CA"],
        "agent_runtime": {"manifest": "/agent-manifest.json", "network": "/agents/ontario_justice.network.json"},
    }


@app.post("/api/search")
async def search(payload: SearchRequest):
    if not guard_outbound_text(payload.query)["allowed"]:
        return JSONResponse({"error": "The search text may contain identifying information. Remove personal details before searching."}, status_code=422)
    try:
        return search_legal_sources(payload.query, payload.locale)
    except ValueError as error:
        return JSONResponse({"error": str(error)}, status_code=400)


@app.post("/api/pathway")
async def pathway(payload: PathwayRequest):
    try:
        return match_guided_pathway(payload.legal_topic, payload.issue_type, payload.locale)
    except ValueError as error:
        return JSONResponse({"error": str(error)}, status_code=400)


@app.post("/api/date-check")
async def date_check(payload: DateCheckRequest):
    try:
        received = payload.date_received
        termination = payload.termination_date
        return calculate_n12_date_check(
            payload.notice_type, received, termination, payload.n12_reason, payload.locale,
        )
    except (ValueError, TypeError) as error:
        return JSONResponse({"error": str(error) or "Enter valid calendar dates."}, status_code=400)


@app.post("/api/packet", response_class=HTMLResponse)
async def packet(payload: PacketRequest):
    summary_guard = guard_outbound_text(payload.summary)
    if not summary_guard["allowed"]:
        return JSONResponse(
            {"error": "The packet summary may contain personal information. Remove identifying details before preparing the packet."},
            status_code=422,
        )
    safe_sources: list[dict[str, str]] = []
    allowed_hosts = {"stepstojustice.ca", "tribunalsontario.ca", "tm2.tribunalsontario.ca", "www.legalaid.on.ca", "legalaid.on.ca"}
    for source in payload.sources:
        parsed = urlparse(source.url)
        if parsed.scheme != "https" or parsed.hostname not in allowed_hosts:
            continue
        safe_sources.append({"title": source.title, "publisher": source.publisher, "url": source.url})
    try:
        html, filename = create_packet({
            "locale": payload.locale,
            "legal_topic": payload.legal_topic,
            "pathway_title": payload.pathway_title,
            "summary": payload.summary,
            "checklist": payload.checklist, "next_steps": payload.next_steps,
            "sources": safe_sources,
        })
    except ValueError as error:
        return JSONResponse({"error": str(error)}, status_code=422)
    return HTMLResponse(
        html,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )


def referral_configuration() -> tuple[str | None, str | None, dict[str, str]]:
    endpoint = os.getenv("CLINIC_REFERRAL_GATEWAY_URL", "").strip()
    token = os.getenv("CLINIC_REFERRAL_GATEWAY_TOKEN", "").strip()
    try:
        recipients = json.loads(os.getenv("CLINIC_REFERRAL_RECIPIENTS_JSON", "{}"))
    except json.JSONDecodeError:
        recipients = {}
    if not isinstance(recipients, dict): recipients = {}
    recipients = {key: value for key, value in recipients.items() if isinstance(key, str) and re.fullmatch(r"[a-z0-9-]{2,100}", key) and isinstance(value, str) and value.strip()}
    if endpoint:
        parsed = urlparse(endpoint)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            endpoint = ""
    return endpoint or None, token or None, recipients


@app.get("/api/referrals/status")
async def referral_status():
    endpoint, token, recipients = referral_configuration()
    configured = bool(endpoint and token and recipients)
    return JSONResponse({
        "configured": configured,
        "available_recipients": [{"id": key, "name": value} for key, value in recipients.items()] if configured else [],
        "message": "Secure clinic referral is not configured for a receiving clinic." if not configured else "Secure referral gateway configured.",
    }, headers={"Cache-Control": "no-store"})


@app.post("/api/referrals")
async def submit_clinic_referral(payload: ClinicReferralRequest):
    endpoint, token, recipients = referral_configuration()
    if not endpoint or not token or not recipients:
        return JSONResponse({"error": "Secure referral submission is not configured. Contact the clinic directly using its published contact details."}, status_code=503, headers={"Cache-Control": "no-store"})
    recipient_name = recipients.get(payload.recipient_id)
    if not recipient_name:
        return JSONResponse({"error": "The selected clinic is not an enabled referral recipient."}, status_code=422, headers={"Cache-Control": "no-store"})
    # The user explicitly consented to this one-time transfer. No intake notes,
    # documents, full postal code, income or immigration details are included.
    outbound = {
        "recipient_id": payload.recipient_id, "recipient_name": recipient_name,
        "consent_version": payload.consent_version, "consented_at": datetime.now(timezone.utc).isoformat(),
        "locale": payload.locale, "legal_topic": payload.legal_topic,
        "contact": {"full_name": payload.full_name, "email": payload.email, "phone": payload.phone, "preferred_method": payload.preferred_contact},
        "summary": payload.summary,
    }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0), follow_redirects=False, trust_env=False) as client:
            response = await client.post(endpoint, json=outbound, headers={
                "Authorization": f"Bearer {token}", "Content-Type": "application/json",
                "Accept": "application/json", "Idempotency-Key": payload.idempotency_key,
            })
    except httpx.HTTPError:
        return JSONResponse({"error": "The clinic referral service could not be reached. No submission receipt was returned."}, status_code=502, headers={"Cache-Control": "no-store"})
    if response.status_code != 202:
        return JSONResponse({"error": "The receiving service did not confirm the referral. Contact the clinic directly before trying again."}, status_code=502, headers={"Cache-Control": "no-store"})
    try: receipt = response.json()
    except ValueError: receipt = {}
    receipt_id = receipt.get("receipt_id") if isinstance(receipt, dict) else None
    if not isinstance(receipt_id, str) or not receipt_id.strip() or len(receipt_id) > 120:
        return JSONResponse({"error": "The receiving service accepted the request but did not return a usable receipt. Contact the clinic to confirm receipt."}, status_code=502, headers={"Cache-Control": "no-store"})
    return JSONResponse({"status": "accepted", "receipt_id": receipt_id, "recipient_name": recipient_name}, status_code=202, headers={"Cache-Control": "no-store"})


@app.post("/api/packet.pdf")
async def packet_pdf(payload: PacketRequest):
    """Create a downloadable PDF from sanitized, non-private packet content."""
    summary_guard = guard_outbound_text(payload.summary)
    if not summary_guard["allowed"]:
        return JSONResponse({"error": "The packet summary may contain personal information. Remove identifying details before preparing the packet."}, status_code=422)
    safe_sources: list[dict[str, str]] = []
    allowed_hosts = {"stepstojustice.ca", "tribunalsontario.ca", "tm2.tribunalsontario.ca", "www.legalaid.on.ca", "legalaid.on.ca"}
    for source in payload.sources:
        parsed = urlparse(source.url)
        if parsed.scheme == "https" and parsed.hostname in allowed_hosts:
            safe_sources.append({"title": source.title, "publisher": source.publisher, "url": source.url})
    try:
        pdf_bytes, filename = create_packet_pdf({
            "locale": payload.locale, "legal_topic": payload.legal_topic,
            "pathway_title": payload.pathway_title, "summary": payload.summary,
            "checklist": payload.checklist, "next_steps": payload.next_steps, "sources": safe_sources,
        })
    except ValueError as error:
        return JSONResponse({"error": str(error)}, status_code=422)
    return Response(pdf_bytes, media_type="application/pdf", headers={
        "Content-Disposition": f'attachment; filename="{filename}"',
        "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store",
    })


@app.get("/accessibility")
async def accessibility_page():
    return JSONResponse({"status": "available", "standard_target": "WCAG 2.2 AA"})
