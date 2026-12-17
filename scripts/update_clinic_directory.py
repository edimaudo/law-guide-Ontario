"""Check the official CLEO clinic directory and prepare a review candidate.

This deliberately never overwrites the live directory. A changed upstream PDF
creates a source snapshot for human review before publication.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "clinic_finder" / "data" / "ontario_clinics.json"
REVIEW_DIR = ROOT / "clinic_finder" / "data" / "source_review"
DEFAULT_URL = "https://www.cleo.on.ca/wp-content/uploads/ontario.pdf"


def download_source(url: str, timeout: int = 30) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "LawGuideOntarioDirectoryUpdater/1.0"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        content_type = response.headers.get("Content-Type", "").lower()
        payload = response.read(20 * 1024 * 1024 + 1)
    if len(payload) > 20 * 1024 * 1024:
        raise ValueError("The official directory PDF exceeded the 20 MB safety limit.")
    if not payload.startswith(b"%PDF-"):
        raise ValueError(f"The source did not return a PDF (content type: {content_type or 'unknown'}).")
    return payload


def extract_text(pdf_bytes: bytes) -> str:
    try:
        from pypdf import PdfReader
        from io import BytesIO
        reader = PdfReader(BytesIO(pdf_bytes), strict=True)
        if len(reader.pages) < 5 or len(reader.pages) > 100:
            raise ValueError("The source PDF page count is outside the expected range.")
        pages = [page.extract_text() or "" for page in reader.pages]
        text = "\n\n".join(pages)
    except Exception as exc:
        raise ValueError(f"Could not safely extract the official directory PDF: {exc}") from exc
    if len(text.strip()) < 5000:
        raise ValueError("The PDF text extraction was unexpectedly short; no update candidate was produced.")
    return text


def check_update(url: str = DEFAULT_URL) -> dict:
    live = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    pdf = download_source(url)
    digest = hashlib.sha256(pdf).hexdigest()
    current_digest = live.get("source_sha256")
    if current_digest == digest:
        return {"status": "unchanged", "sha256": digest, "live_records": len(live.get("clinics", []))}

    extracted = extract_text(pdf)
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    stamp = date.today().isoformat()
    prefix = f"cleo-directory-{stamp}"
    pdf_path = REVIEW_DIR / f"{prefix}.pdf"
    text_path = REVIEW_DIR / f"{prefix}.txt"
    manifest_path = REVIEW_DIR / f"{prefix}.json"
    pdf_path.write_bytes(pdf)
    text_path.write_text(extracted, encoding="utf-8")
    manifest = {
        "status": "review_required",
        "source_url": url,
        "checked_on": stamp,
        "sha256": digest,
        "previous_sha256": current_digest,
        "live_record_count": len(live.get("clinics", [])),
        "extracted_page_count": extracted.count("\f") + 1,
        "candidate_files": [pdf_path.name, text_path.name],
        "publication_policy": "Do not replace ontario_clinics.json automatically. Review changed clinic names, addresses, phones, websites, office locations and service notes, then update normalized records and source_sha256 in a separate reviewed change.",
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-url", default=DEFAULT_URL)
    args = parser.parse_args()
    result = check_update(args.source_url)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
