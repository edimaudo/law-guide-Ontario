from __future__ import annotations

import hashlib
import importlib.util
import json
from io import BytesIO
from pathlib import Path

from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("update_clinic_directory", ROOT / "scripts" / "update_clinic_directory.py")
updater = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(updater)


def make_source_pdf() -> bytes:
    stream = BytesIO()
    pdf = canvas.Canvas(stream)
    for page in range(8):
        for line in range(45):
            pdf.drawString(40, 780 - line * 16, f"Ontario community legal Ontario legal clinic directory source entry {page}-{line}. Contact information and service coverage are subject to confirmation.")
        pdf.showPage()
    pdf.save()
    return stream.getvalue()


def test_unchanged_directory_source_does_not_create_candidate(tmp_path, monkeypatch):
    live_path = tmp_path / "ontario_clinics.json"
    review_path = tmp_path / "review"
    pdf = make_source_pdf()
    live_path.write_text(json.dumps({"source_sha256": hashlib.sha256(pdf).hexdigest(), "clinics": [{"name": "Example"}]}))
    monkeypatch.setattr(updater, "DATA_PATH", live_path)
    monkeypatch.setattr(updater, "REVIEW_DIR", review_path)
    monkeypatch.setattr(updater, "download_source", lambda _url: pdf)
    result = updater.check_update("https://example.org/directory.pdf")
    assert result["status"] == "unchanged"
    assert not review_path.exists()


def test_changed_directory_source_creates_review_candidate_without_mutating_live_data(tmp_path, monkeypatch):
    live_path = tmp_path / "ontario_clinics.json"
    review_path = tmp_path / "review"
    original = {"source_sha256": "old-digest", "clinics": [{"name": "Existing clinic"}]}
    live_path.write_text(json.dumps(original))
    pdf = make_source_pdf()
    monkeypatch.setattr(updater, "DATA_PATH", live_path)
    monkeypatch.setattr(updater, "REVIEW_DIR", review_path)
    monkeypatch.setattr(updater, "download_source", lambda _url: pdf)
    result = updater.check_update("https://example.org/directory.pdf")
    assert result["status"] == "review_required"
    assert (review_path / result["candidate_files"][0]).read_bytes() == pdf
    assert (review_path / result["candidate_files"][1]).stat().st_size > 5000
    assert json.loads(live_path.read_text()) == original
