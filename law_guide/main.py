"""FastAPI application for Law Guide Ontario."""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request as StarletteRequest
from starlette.responses import PlainTextResponse, Response

from law_guide.security.pii_guard import guard_outbound_text
from law_guide.services.legal_services import calculate_n12_date_check, match_guided_pathway, search_legal_sources
from law_guide.services.packet_service import create_packet, create_packet_pdf
from law_guide.services.clinic_directory import DIRECTORY as CLINIC_DIRECTORY, public_directory_response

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



class ClinicDirectoryLookupRequest(StrictModel):
    postal_prefix: str = Field(pattern=r"^[A-Za-z]\d[A-Za-z]$")
    legal_topic: Topic
    locale: Locale


class ClinicDirectorySearchRequest(StrictModel):
    location_query: str = Field(min_length=2, max_length=80)
    legal_topic: Topic
    locale: Locale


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
            "connect-src 'self' https: http://localhost:* http://127.0.0.1:*",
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


def _error_locale(request: Request) -> str:
    locale = request.query_params.get("lang") or request.cookies.get("lgo_locale", "en-CA")
    return locale if locale in {"en-CA", "fr-CA"} else "en-CA"


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"error": "The request could not be completed."}, status_code=exc.status_code)
    if exc.status_code in {404, 500}:
        locale = _error_locale(request)
        return TEMPLATES.TemplateResponse(
            request,
            "error.html",
            {"locale": locale, "status_code": exc.status_code},
            status_code=exc.status_code,
        )
    return PlainTextResponse("The request could not be completed.", status_code=exc.status_code)


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"error": "Something went wrong. Please try again."}, status_code=500)
    return TEMPLATES.TemplateResponse(
        request,
        "error.html",
        {"locale": _error_locale(request), "status_code": 500},
        status_code=500,
    )


@app.get("/", response_class=HTMLResponse, name="home")
async def home(request: Request, lang: str | None = None):
    locale = lang if lang in {"en-CA", "fr-CA"} else request.cookies.get("lgo_locale", "en-CA")
    if locale not in {"en-CA", "fr-CA"}:
        locale = "en-CA"
    response = TEMPLATES.TemplateResponse(request, "index.html", {"locale": locale})
    response.set_cookie("lgo_locale", locale, max_age=31536000, samesite="lax", secure=request.url.scheme == "https")
    return response


@app.get("/agent-manifest.json")
async def agent_manifest():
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
        "peer_policy": {"allow_origins": []},
        "actions": {
            "version": 1,
            "agentTools": [
                "search_legal_qa",
                "match_guided_pathway",
                "search_clinic_directory",
                "calculate_legal_deadline",
                "update_intake_checklist",
                "prepare_printable_packet"
            ]
},
       # "peer_policy": {"allow_origins": []},
       # "capabilities": {"site_actions": ["search_legal_qa", "match_guided_pathway", "search_clinic_directory", "calculate_legal_deadline", "update_intake_checklist", "prepare_printable_packet"]},
    }
    return JSONResponse(manifest, headers={"Access-Control-Allow-Origin": "*", "Cache-Control": "public, max-age=300"})


@app.get("/links.json")
async def published_links():
    return JSONResponse(
        {"version": 1, "networks": {"ontario_justice": {}}},
        headers={"Access-Control-Allow-Origin": "*", "Cache-Control": "public, max-age=300"},
    )


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "service": "law-guide-ontario",
        "clinic_directory": {
            "mode": "first_party_read_only",
            "records": len(CLINIC_DIRECTORY["clinics"]),
            "source_version": CLINIC_DIRECTORY["source_version"],
        },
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


@app.post("/api/clinic-directory/lookup")
async def clinic_directory_lookup(payload: ClinicDirectoryLookupRequest):
    try:
        result = public_directory_response(
            postal_prefix=payload.postal_prefix,
            legal_topic=payload.legal_topic,
            locale=payload.locale,
        )
    except ValueError as error:
        return JSONResponse({"error": str(error)}, status_code=400)
    return JSONResponse(result, headers={"Cache-Control": "no-store"})


@app.post("/api/clinic-directory/search")
async def clinic_directory_search(payload: ClinicDirectorySearchRequest):
    try:
        result = public_directory_response(
            location_query=payload.location_query,
            legal_topic=payload.legal_topic,
            locale=payload.locale,
        )
    except ValueError as error:
        return JSONResponse({"error": str(error)}, status_code=400)
    return JSONResponse(result, headers={"Cache-Control": "no-store"})


@app.post("/api/packet", response_class=HTMLResponse)
async def packet(payload: PacketRequest):
    summary_guard = guard_outbound_text(payload.summary)
    if not summary_guard["allowed"]:
        return JSONResponse(
            {"error": "The packet summary may contain personal information. Remove identifying details before preparing the packet."},
            status_code=422,
        )
    safe_sources: list[dict[str, str]] = []
    allowed_hosts = {"ontario.ca", "www.ontario.ca", "tribunalsontario.ca", "tm2.tribunalsontario.ca", "laws-lois.justice.gc.ca", "antifraudcentre-centreantifraude.ca", "centreantifraude.ca", "canada.ca", "www.canada.ca"}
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


@app.post("/api/packet.pdf")
async def packet_pdf(payload: PacketRequest):
    """Create a downloadable PDF from sanitized, non-private packet content."""
    summary_guard = guard_outbound_text(payload.summary)
    if not summary_guard["allowed"]:
        return JSONResponse({"error": "The packet summary may contain personal information. Remove identifying details before preparing the packet."}, status_code=422)
    safe_sources: list[dict[str, str]] = []
    allowed_hosts = {"ontario.ca", "www.ontario.ca", "tribunalsontario.ca", "tm2.tribunalsontario.ca", "laws-lois.justice.gc.ca", "antifraudcentre-centreantifraude.ca", "centreantifraude.ca", "canada.ca", "www.canada.ca"}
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
