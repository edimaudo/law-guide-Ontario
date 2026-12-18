"""Small Canadian-identifier scanner used as a risk-reduction control.

This module is not a complete personal-information detector. Data minimization,
strict request schemas, local-only storage and explicit consent remain primary.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class Finding:
    kind: str
    label: str
    start: int
    end: int


def _luhn(value: str) -> bool:
    digits = re.sub(r"\D", "", value)
    if len(digits) != 9:
        return False
    total = 0
    for index, char in enumerate(digits):
        number = int(char)
        if index % 2:
            number *= 2
            if number > 9:
                number -= 9
        total += number
    return total % 10 == 0


_PATTERNS: tuple[tuple[str, str, re.Pattern[str], object], ...] = (
    ("sin", "Canadian Social Insurance Number", re.compile(r"\b(?:[1-7]|9)\d{2}[ -]?\d{3}[ -]?\d{3}\b"), _luhn),
    ("ontario-health-card", "Ontario health card number", re.compile(r"\b\d{4}[ -]?\d{3}[ -]?\d{3}(?:[ -]?[A-Z]{2})?\b", re.I), lambda value: len(re.sub(r"\D", "", value)) == 10),
    ("phone", "North American telephone number", re.compile(r"\b(?:\+?1[ .-]?)?\(?[2-9]\d{2}\)?[ .-]?[2-9]\d{2}[ .-]?\d{4}\b"), lambda _value: True),
    ("postal-code", "Full Canadian postal code", re.compile(r"\b[ABCEGHJ-NPRSTVXY]\d[ABCEGHJ-NPRSTV-Z][ -]?\d[ABCEGHJ-NPRSTV-Z]\d\b", re.I), lambda _value: True),
    ("street-address", "Street address", re.compile(r"\b\d{1,6}\s+(?:[A-Za-z0-9.'’\-]+\s+){0,5}(?:Street|St\.?|Avenue|Ave\.?|Road|Rd\.?|Boulevard|Blvd\.?|Drive|Dr\.?|Court|Ct\.?|Crescent|Cres\.?|Lane|Ln\.?|Way|Place|Pl\.?|Terrace|Parkway|Pkwy)\b", re.I), lambda _value: True),
    ("email", "Email address", re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I), lambda _value: True),
)


def inspect_outbound_text(text: str) -> list[Finding]:
    value = str(text or "")
    findings: list[Finding] = []
    for kind, label, pattern, validator in _PATTERNS:
        for match in pattern.finditer(value):
            if validator(match.group(0)):
                findings.append(Finding(kind, label, match.start(), match.end()))
    return sorted(findings, key=lambda item: (item.start, -item.end))


def guard_outbound_text(text: str) -> dict[str, object]:
    findings = inspect_outbound_text(text)
    return {
        "allowed": not findings,
        "findings": [finding.__dict__ for finding in findings],
    }


def guard_clinic_payload(payload: dict[str, object]) -> bool:
    """Accept only the exact, minimal clinic lookup schema."""
    if set(payload) != {"postal_prefix", "legal_topic", "locale"}:
        return False
    prefix = str(payload.get("postal_prefix", "")).strip().upper()
    topic = str(payload.get("legal_topic", ""))
    locale = str(payload.get("locale", ""))
    return bool(re.fullmatch(r"[A-Z]\d[A-Z]", prefix)) and topic in {
        "housing", "employment", "family", "income-assistance", "consumer"
    } and locale in {"en-CA", "fr-CA"}
