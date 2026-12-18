"""Read-only Ontario community legal clinic directory used by Law Guide Ontario."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from law_guide.security.pii_guard import guard_outbound_text

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "ontario_clinics.json"
DIRECTORY: dict[str, Any] = json.loads(DATA_PATH.read_text(encoding="utf-8"))
CLINICS: list[dict[str, Any]] = DIRECTORY["clinics"]


def clinic_identifier(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.casefold()).strip("-")
    return slug[:100]


def search_directory(
    *, postal_prefix: str | None = None, location_query: str | None = None, limit: int = 20,
) -> list[dict[str, Any]]:
    """Search published office entries. Results never imply catchment or eligibility."""
    prefix = (postal_prefix or "").strip().upper()
    query = (location_query or "").strip().casefold()
    if bool(prefix) == bool(query):
        raise ValueError("Provide either a three-character postal prefix or a city, region or clinic name.")
    if prefix and not re.fullmatch(r"[A-Z]\d[A-Z]", prefix):
        raise ValueError("Enter only the first three characters of a Canadian postal code.")
    if query:
        if len(query) < 2 or len(query) > 80:
            raise ValueError("Enter between 2 and 80 characters for a city or clinic search.")
        if not guard_outbound_text(query)["allowed"]:
            raise ValueError("Use a city, region or clinic name, not a street address or personal information.")

    matches: list[dict[str, Any]] = []
    for item in CLINICS:
        postal_match = bool(prefix and str(item.get("postal_code", "")).upper().startswith(prefix))
        text_match = bool(query and any(
            query in str(item.get(field, "")).casefold()
            for field in ("name", "city", "region", "scope_notes")
        ))
        satellite_match = bool(query and any(query in str(area).casefold() for area in item.get("satellite_areas", [])))
        if postal_match or text_match or satellite_match:
            matches.append(item)
    return matches[:max(1, min(limit, 30))]


def public_directory_response(
    *, postal_prefix: str | None = None, location_query: str | None = None,
    legal_topic: str, locale: str,
) -> dict[str, Any]:
    matches = search_directory(postal_prefix=postal_prefix, location_query=location_query)
    clinics = []
    for item in matches:
        phone_display = item.get("phone") or item.get("toll_free") or ""
        clinics.append({
            "name": item["name"],
            "clinic_id": clinic_identifier(item["name"]),
            "address": ", ".join(part for part in (
                item.get("address"), item.get("city"), "ON", item.get("postal_code"),
            ) if part),
            "phone": re.sub(r"[^+0-9]", "", item.get("phone", "")),
            "phone_display": phone_display,
            "url": item.get("website") or DIRECTORY["source"],
            "services": item.get("scope_notes") or "Confirm service scope directly with the organization.",
            "languages": "Confirm language availability directly with the organization",
        })

    if locale == "fr-CA":
        if postal_prefix:
            notice = (
                "Ces bureaux ont un code postal publié qui commence par le préfixe fourni. "
                "Cela ne confirme pas le territoire desservi, l’admissibilité juridique ni l’accueil actuel. "
                "Communiquez directement avec l’organisme pour confirmer s’il dessert votre adresse et traite votre problème."
            )
        else:
            notice = (
                "Ces entrées correspondent à la ville, à la région ou au nom de clinique indiqué. "
                "Un bureau ou un secteur satellite ne confirme pas le territoire desservi, l’admissibilité juridique ni l’accueil actuel. "
                "Communiquez directement avec chaque organisme pour confirmer ses services et sa disponibilité."
            )
        official_url = "https://www.legalaid.on.ca/fr/legal-clinics/"
    else:
        if postal_prefix:
            notice = (
                "These are directory offices whose published postal code begins with the supplied prefix. "
                "The office postal code does not establish catchment, legal eligibility or current intake. "
                "Contact each organization directly to confirm whether it serves your address and handles your issue."
            )
        else:
            notice = (
                "These entries match the city, region or clinic name you entered. "
                "A listed office or satellite area does not establish catchment, legal eligibility or current intake. "
                "Contact each organization directly to confirm its service area and availability."
            )
        official_url = "https://www.legalaid.on.ca/legal-clinics/"

    return {
        "status": "directory_entries_found" if clinics else "official_directory_required",
        "locale": locale,
        "legal_topic": legal_topic,
        "clinics": clinics,
        "notice": notice,
        "directory_url": official_url,
        "directory_source": DIRECTORY["source"],
        "source_version": DIRECTORY["source_version"],
    }
