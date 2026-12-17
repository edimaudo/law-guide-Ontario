"""Separate FastAPI clinic-directory service.

The caller contacts this service directly from the browser only after the user
approves a consent card. The request model deliberately rejects all extra fields.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from agentic_pii_guard.guard import guard_outbound_text
from pydantic import BaseModel, ConfigDict, Field

BASE_DIR = os.path.dirname(__file__)
TEMPLATES = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

app = FastAPI(title="Ontario Community Legal Clinic Finder", version="1.0.0", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

allowed_origins = [
    item.strip() for item in os.getenv(
        "CLINIC_ALLOWED_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000"
    ).split(",") if item.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=os.getenv("CLINIC_ALLOWED_ORIGIN_REGEX") or None,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept", "Authorization", "MCP-Protocol-Version", "MCP-Session-Id"],
    allow_credentials=False,
)


class ClinicLookup(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    postal_prefix: str = Field(pattern=r"^[A-Za-z]\d[A-Za-z]$")
    legal_topic: Literal["housing", "employment", "family", "income-assistance", "consumer"]
    locale: Literal["en-CA", "fr-CA"]


class ClinicLocationSearch(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    location_query: str = Field(min_length=2, max_length=80)
    legal_topic: Literal["housing", "employment", "family", "income-assistance", "consumer"]
    locale: Literal["en-CA", "fr-CA"]


DIRECTORY_PATH = Path(BASE_DIR) / "data" / "ontario_clinics.json"
DIRECTORY = json.loads(DIRECTORY_PATH.read_text(encoding="utf-8"))
CLINICS = DIRECTORY["clinics"]


def search_directory(postal_prefix: str | None = None, location_query: str | None = None, limit: int = 20):
    prefix = (postal_prefix or "").strip().upper()
    query = (location_query or "").strip().casefold()
    if prefix and not re.fullmatch(r"[A-Z]\d[A-Z]", prefix):
        raise ValueError("Enter only the first three characters of a Canadian postal code.")
    if query and len(query) < 2:
        raise ValueError("Enter at least two characters for the city or clinic search.")
    if query and not guard_outbound_text(query)["allowed"]:
        raise ValueError("The location search may contain identifying information. Use a city or clinic name, not a street address.")
    matches = []
    for item in CLINICS:
        postal_match = bool(prefix and item.get("postal_code", "").upper().startswith(prefix))
        text_match = bool(query and any(query in str(item.get(field, "")).casefold() for field in ("name", "city", "region", "scope_notes")))
        satellite_match = bool(query and any(query in str(area).casefold() for area in item.get("satellite_areas", [])))
        if (prefix and postal_match) or (query and (text_match or satellite_match)):
            matches.append(item)
    return matches[:max(1, min(limit, 30))]


def clinic_identifier(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.casefold()).strip("-")
    return slug[:100]


def _public_clinic(item: dict[str, Any]) -> dict[str, Any]:
    result = {key: item[key] for key in ("name", "region", "city", "address", "postal_code", "phone", "toll_free", "website", "type", "scope_notes", "satellite_areas")}
    result["clinic_id"] = clinic_identifier(item["name"])
    return result



@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Cache-Control", "no-store" if request.url.path.startswith("/api/") else "no-cache")
    response.headers.setdefault("Content-Security-Policy", "default-src 'self'; base-uri 'self'; frame-ancestors 'none'; object-src 'none'; img-src 'self' data:; style-src 'self'; script-src 'self'; form-action 'self'")
    if request.method in {"GET", "HEAD", "OPTIONS"} and request.url.path.startswith("/agents/") and request.url.path != "/agents/mcp":
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, HEAD, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Accept, Content-Type"
    return response


@app.get("/", response_class=HTMLResponse)
async def index(request: Request, lang: str = "en-CA"):
    locale = lang if lang in {"en-CA", "fr-CA"} else "en-CA"
    return TEMPLATES.TemplateResponse(request, "index.html", {"locale": locale})


@app.get("/agents/agent-manifest.json")
async def agent_manifest():
    return JSONResponse({
        "version": 1,
        "site": {"name": "Ontario Community Legal Clinic Directory", "description": "Public Ontario community and specialty legal clinic directory."},
        "networks": [{"name": "clinic_finder", "front_man": "clinic_finder_front_man", "hocon": "clinic_finder.network.json"}],
        "llm_router": {"mode": "caller-inherited", "default_configured": False},
        "peer_policy": {"allow_origins": []},
        "capabilities": {"mcp": ["mcp"]},
        "publisher": {"source": DIRECTORY["source"], "source_version": DIRECTORY["source_version"]},
    }, headers={"Access-Control-Allow-Origin": "*", "Cache-Control": "public, max-age=300"})


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "clinic-finder-peer", "request_fields": ["postal_prefix", "legal_topic", "locale"], "directory_records": len(CLINICS), "mcp_endpoint": "/agents/mcp"}


@app.post("/api/lookup")
async def lookup(payload: ClinicLookup):
    prefix = payload.postal_prefix.upper()
    matches = search_directory(postal_prefix=prefix)
    return {
        "status": "directory_entries_found" if matches else "official_directory_required",
        "locale": payload.locale,
        "postal_prefix": prefix,
        "legal_topic": payload.legal_topic,
        "clinics": [
            {
                "name": item["name"],
                "clinic_id": clinic_identifier(item["name"]),
                "address": ", ".join(part for part in (item.get("address"), item.get("city"), "ON", item.get("postal_code")) if part),
                "phone": re.sub(r"[^+0-9]", "", item.get("phone", "")),
                "phone_display": item.get("phone", "") or item.get("toll_free", ""),
                "url": item.get("website") or DIRECTORY["source"],
                "services": item.get("scope_notes") or "Confirm service scope directly with the clinic.",
                "languages": "Confirm language availability directly with the clinic",
            } for item in matches
        ],
        "notice": (
            "These are directory offices whose published postal code begins with the supplied prefix. The office postal code prefix does not establish a catchment match, legal eligibility or current intake. Contact each organization to confirm whether it serves your address and handles your issue."
            if payload.locale == "en-CA" else
            "Ces bureaux ont un code postal publié qui commence par le préfixe fourni. Cela ne confirme pas le secteur desservi, l’admissibilité ou l’accueil actuel. Communiquez avec l’organisme pour confirmer s’il dessert votre adresse et traite votre problème."
        ),
        "directory_url": "https://www.legalaid.on.ca/legal-clinics/" if payload.locale == "en-CA" else "https://www.legalaid.on.ca/fr/legal-clinics/",
        "directory_source": DIRECTORY["source"],
    }


@app.post("/api/search")
async def search_clinics(payload: ClinicLocationSearch):
    query = payload.location_query.strip()
    try:
        matches = search_directory(location_query=query, limit=20)
    except ValueError as error:
        return JSONResponse({"error": str(error)}, status_code=400)
    return {
        "status": "directory_entries_found" if matches else "official_directory_required",
        "locale": payload.locale, "location_query": query, "legal_topic": payload.legal_topic,
        "clinics": [{
            "name": item["name"], "clinic_id": clinic_identifier(item["name"]),
            "address": ", ".join(part for part in (item.get("address"), item.get("city"), "ON", item.get("postal_code")) if part),
            "phone": re.sub(r"[^+0-9]", "", item.get("phone", "")),
            "phone_display": item.get("phone", "") or item.get("toll_free", ""),
            "url": item.get("website") or DIRECTORY["source"],
            "services": item.get("scope_notes") or "Confirm service scope directly with the clinic.",
            "languages": "Confirm language availability directly with the clinic",
        } for item in matches],
        "notice": (
            "These are directory entries matching the city, region or clinic name you entered. A listed office or satellite area does not establish catchment, legal eligibility or current intake. Contact each organization to confirm its service area and availability."
            if payload.locale == "en-CA" else
            "Ces entrées correspondent à la ville, à la région ou au nom de clinique indiqué. Un bureau ou un secteur satellite ne confirme pas le territoire desservi, l’admissibilité ou l’accueil actuel. Communiquez avec chaque organisme pour confirmer son territoire et sa disponibilité."
        ),
        "directory_url": "https://www.legalaid.on.ca/legal-clinics/" if payload.locale == "en-CA" else "https://www.legalaid.on.ca/fr/legal-clinics/",
        "directory_source": DIRECTORY["source"],
    }


MCP_TOOL = {
    "name": "search_legal_clinics",
    "description": "Search the published Ontario legal clinic directory by city, clinic name or exact office postal prefix. This does not determine catchment, legal eligibility or current intake.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "postal_prefix": {"type": "string", "pattern": "^[A-Za-z][0-9][A-Za-z]$", "description": "Optional first three characters of a postal code; matches office postal code only."},
            "location_query": {"type": "string", "minLength": 2, "maxLength": 80, "description": "Optional city, region or clinic name. Do not enter a person's home address."},
            "legal_topic": {"type": "string", "enum": ["housing", "employment", "family", "income-assistance", "consumer"]},
            "locale": {"type": "string", "enum": ["en-CA", "fr-CA"]},
        },
        "required": ["legal_topic", "locale"],
        "additionalProperties": False,
    },
    "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
}


@app.options("/agents/mcp")
async def mcp_options():
    return Response(status_code=204, headers={
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type, Accept, Authorization, MCP-Protocol-Version, MCP-Session-Id",
        "Access-Control-Max-Age": "600",
    })


@app.post("/agents/mcp")
async def mcp_endpoint(request: Request):
    message = await request.json()
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0" or not isinstance(message.get("method"), str):
        return JSONResponse({"jsonrpc": "2.0", "id": message.get("id") if isinstance(message, dict) else None, "error": {"code": -32600, "message": "Invalid JSON-RPC request."}}, status_code=400, headers={"Access-Control-Allow-Origin": "*"})
    method = message["method"]
    request_id = message.get("id")
    if method == "notifications/initialized":
        return Response(status_code=202, headers={"Access-Control-Allow-Origin": "*"})
    if method == "initialize":
        result = {
            "protocolVersion": "2025-11-25",
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "ontario-clinic-directory", "version": "1.0.0"},
            "instructions": "Public Ontario legal clinic directory. Confirm geographic coverage, service scope and current intake directly with each organization.",
        }
    elif method == "tools/list":
        result = {"tools": [MCP_TOOL]}
    elif method == "tools/call":
        params = message.get("params") or {}
        if params.get("name") != "search_legal_clinics":
            result = None
            error = {"code": -32601, "message": "The requested MCP tool is not available."}
        else:
            arguments = params.get("arguments") or {}
            required = {"legal_topic", "locale"}
            allowed = {"postal_prefix", "location_query", "legal_topic", "locale"}
            if not isinstance(arguments, dict) or required - arguments.keys() or arguments.keys() - allowed:
                result = None
                error = {"code": -32602, "message": "The clinic search arguments are invalid."}
            elif arguments.get("legal_topic") not in {"housing", "employment", "family", "income-assistance", "consumer"} or arguments.get("locale") not in {"en-CA", "fr-CA"}:
                result = None
                error = {"code": -32602, "message": "The clinic search topic or language is invalid."}
            else:
                try:
                    matches = search_directory(arguments.get("postal_prefix"), arguments.get("location_query"))
                    locale = arguments["locale"]
                    result_data = {
                        "source": DIRECTORY["source"],
                        "source_version": DIRECTORY["source_version"],
                        "retrieved_on": DIRECTORY["retrieved_on"],
                        "directory_caveat": (DIRECTORY["caveat"] if locale == "en-CA" else "Le code postal du bureau ou du point de service ne confirme pas le secteur desservi, l’admissibilité juridique ou l’accueil actuel. Communiquez directement avec l’organisme pour confirmer les services, le territoire, les langues et l’accueil actuel."),
                        "legal_topic_to_confirm": arguments["legal_topic"],
                        "results": [_public_clinic(item) for item in matches],
                        "result_count": len(matches),
                        "official_locator": "https://www.legalaid.on.ca/fr/legal-clinics/" if locale == "fr-CA" else "https://www.legalaid.on.ca/legal-clinics/",
                    }
                    result = {"content": [{"type": "text", "text": json.dumps(result_data, ensure_ascii=False)}], "structuredContent": result_data, "isError": False}
                    error = None
                except ValueError as exc:
                    result = {"content": [{"type": "text", "text": str(exc)}], "isError": True}
                    error = None
        if error:
            return JSONResponse({"jsonrpc": "2.0", "id": request_id, "error": error}, headers={"Access-Control-Allow-Origin": "*"})
    else:
        return JSONResponse({"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "Method not found."}}, headers={"Access-Control-Allow-Origin": "*"})
    if request_id is None:
        return Response(status_code=202, headers={"Access-Control-Allow-Origin": "*"})
    return JSONResponse({"jsonrpc": "2.0", "id": request_id, "result": result}, headers={"Access-Control-Allow-Origin": "*"})


# Mount after explicitly registered manifest and MCP routes so they are not shadowed.
app.mount("/agents", StaticFiles(directory=os.path.join(BASE_DIR, "agents")), name="agent-artifacts")
