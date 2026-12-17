from __future__ import annotations

from fastapi.testclient import TestClient

from law_guide.main import app
from clinic_finder.main import app as clinic_app

main_client = TestClient(app)
clinic_client = TestClient(clinic_app)


def test_home_is_bilingual_and_sets_privacy_headers():
    response = main_client.get("/?lang=fr-CA")
    assert response.status_code == 200
    assert '<html lang="fr-CA"' in response.text
    assert "Law Guide Ontario" in response.text
    assert "Content-Security-Policy" in response.headers
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert "lgo_locale=fr-CA" in response.headers.get("set-cookie", "")


def test_health_and_static_assets():
    assert main_client.get("/api/health").json()["status"] == "ok"
    css = main_client.get("/static/css/site.css")
    js = main_client.get("/static/js/app.js")
    assert css.status_code == 200 and "--primary: #08679f" in css.text
    assert js.status_code == 200 and "function runSearch" in js.text


def test_search_api_returns_verified_n12_sources_from_plain_language():
    response = main_client.post("/api/search", json={
        "query": "I received an N12 notice from my landlord", "locale": "en-CA",
    })
    assert response.status_code == 200
    assert response.json()["status"] == "matched"
    assert response.json()["issue_type"] == "n12_landlord_personal_use"
    assert response.json()["sources"]


def test_search_api_understands_plain_language_without_form_number():
    response = main_client.post("/api/search", json={
        "query": "My landlord says a family member wants to move in", "locale": "en-CA",
    })
    assert response.status_code == 200
    assert response.json()["status"] == "matched"


def test_search_api_clarifies_a_general_landlord_problem_instead_of_assuming_n12():
    response = main_client.post("/api/search", json={
        "query": "I have a question about my landlord", "locale": "en-CA",
    })
    assert response.status_code == 200
    assert response.json()["status"] == "needs_clarification"
    assert response.json()["topic"] == "housing"
    assert response.json()["clarification_options"]


def test_search_api_links_to_an_official_topic_resource_for_uncovered_work_issue():
    response = main_client.post("/api/search", json={
        "query": "My employer has not paid my wages", "locale": "en-CA",
    })
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "matched"
    assert body["topic"] == "employment"
    assert body["issue_type"] == "unpaid_wages"
    assert body["sources"]
    assert any("Filing a claim" in source["title"] for source in body["sources"])


def test_search_api_rejects_the_old_client_supplied_topic_contract():
    response = main_client.post("/api/search", json={
        "topic": "housing", "issue_type": "N12", "keywords": "I received an N12 notice", "locale": "en-CA",
    })
    assert response.status_code == 422


def test_search_api_rejects_unknown_fields():
    response = main_client.post("/api/search", json={
        "query": "N12 notice", "locale": "en-CA", "topic": "housing",
    })
    assert response.status_code == 422


def test_search_api_blocks_common_identifiers():
    response = main_client.post("/api/search", json={
        "query": "Call 416-555-0134 about my N12", "locale": "en-CA",
    })
    assert response.status_code == 422
    assert "identifying information" in response.json()["error"]


def test_pathway_api_does_not_return_unsupported_issues():
    response = main_client.post("/api/pathway", json={
        "legal_topic": "employment", "issue_type": "unpaid wages", "locale": "en-CA",
    })
    assert response.status_code == 200
    assert response.json()["status"] == "no_verified_pathway"
    assert response.json()["steps"] == []


def test_date_api_uses_typed_dates_and_returns_preliminary_result():
    response = main_client.post("/api/date-check", json={
        "notice_type": "N12", "date_received": "2026-10-01", "termination_date": "2026-12-01",
        "n12_reason": "landlord_personal_use", "locale": "en-CA",
    })
    assert response.status_code == 200
    assert response.json()["days_between_dates"] == 61
    assert response.json()["termination_alignment"] == "requires_manual_confirmation"


def test_packet_endpoint_returns_printable_html_attachment():
    response = main_client.post("/api/packet", json={
        "legal_topic": "housing", "summary": "General N12 pathway information. No personal details.",
        "locale": "en-CA", "pathway_title": "N12 pathway", "checklist": ["Keep a copy of the notice."],
        "sources": [{"title": "Official source", "publisher": "Tribunals Ontario", "url": "https://tribunalsontario.ca/"}],
    })
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "attachment; filename=\"law-guide-ontario-en-packet-" in response.headers["content-disposition"]
    assert "General N12 pathway information" in response.text



def test_packet_pdf_returns_valid_pdf_attachment_without_private_fields():
    response = main_client.post("/api/packet.pdf", json={
        "legal_topic": "housing", "summary": "General N12 pathway information. No personal details.",
        "locale": "en-CA", "pathway_title": "N12 pathway",
        "checklist": ["Keep a copy of the notice."],
        "next_steps": ["Review the notice dates."],
        "sources": [{"title": "Official source", "publisher": "Tribunals Ontario", "url": "https://tribunalsontario.ca/"}],
    })
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF-")
    assert "attachment; filename=\"law-guide-ontario-en-packet-" in response.headers["content-disposition"]
    from io import BytesIO
    from pypdf import PdfReader
    extracted = "\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(response.content)).pages)
    assert "General N12 pathway information" in extracted



def test_packet_pdf_rejects_personal_information_in_next_steps():
    response = main_client.post("/api/packet.pdf", json={
        "legal_topic": "housing", "summary": "General information only.", "locale": "en-CA",
        "pathway_title": "N12 pathway", "checklist": [],
        "next_steps": ["Email person@example.ca"], "sources": [],
    })
    assert response.status_code == 422


def test_packet_pdf_rejects_personal_information():
    response = main_client.post("/api/packet.pdf", json={
        "legal_topic": "housing", "summary": "Contact me at person@example.ca", "locale": "en-CA",
        "pathway_title": "N12 pathway", "checklist": [], "sources": [],
    })
    assert response.status_code == 422


def test_packet_does_not_include_untrusted_external_link_hosts():
    response = main_client.post("/api/packet", json={
        "legal_topic": "housing", "summary": "General information only.", "locale": "en-CA",
        "pathway_title": "N12 pathway", "checklist": [],
        "sources": [{"title": "Untrusted", "publisher": "Other", "url": "https://example.com/fake"}],
    })
    assert response.status_code == 200
    assert "example.com/fake" not in response.text


def test_main_api_rejects_unknown_fields():
    response = main_client.post("/api/pathway", json={
        "legal_topic": "housing", "issue_type": "N12", "locale": "en-CA", "private_name": "Jane Doe",
    })
    assert response.status_code == 422
    assert "error" in response.json()


def test_clinic_peer_only_returns_m3j_entries_and_catchment_caveat():
    response = clinic_client.post("/api/lookup", json={
        "postal_prefix": "M3J", "legal_topic": "housing", "locale": "en-CA",
    })
    assert response.status_code == 200
    assert response.json()["status"] == "directory_entries_found"
    assert len(response.json()["clinics"]) == 2
    assert all(clinic["clinic_id"] for clinic in response.json()["clinics"])
    assert len({clinic["clinic_id"] for clinic in response.json()["clinics"]}) == 2
    assert "does not establish" in response.json()["notice"].lower()


def test_clinic_peer_other_prefix_is_not_invented_as_a_match():
    response = clinic_client.post("/api/lookup", json={
        "postal_prefix": "M4B", "legal_topic": "housing", "locale": "en-CA",
    })
    assert response.status_code == 200
    assert response.json()["clinics"] == []
    assert response.json()["status"] == "official_directory_required"


def test_clinic_peer_rejects_extra_fields_and_full_postal_codes():
    extra = clinic_client.post("/api/lookup", json={
        "postal_prefix": "M3J", "legal_topic": "housing", "locale": "en-CA", "case_summary": "Do not send",
    })
    full = clinic_client.post("/api/lookup", json={
        "postal_prefix": "M3J 2G6", "legal_topic": "housing", "locale": "en-CA",
    })
    assert extra.status_code == 422
    assert full.status_code == 422


def test_clinic_service_page_is_bilingual_and_semantically_structured():
    english = clinic_client.get("/?lang=en-CA")
    french = clinic_client.get("/?lang=fr-CA")
    assert english.status_code == french.status_code == 200
    assert '<html lang="en-CA">' in english.text
    assert '<html lang="fr-CA">' in french.text
    for page in (english.text, french.text):
        assert 'href="#main"' in page
        assert '<main id="main">' in page
        assert page.count("<h1>") == 1
        assert "aria-labelledby=" in page
        assert "eyebrow" not in page
        assert "disclaimer" not in page
        assert "Hide this website" not in page
        assert "<footer" not in page



def test_clinic_peer_cors_preflight_allows_the_local_main_app_origin():
    response = clinic_client.options("/api/lookup", headers={
        "Origin": "http://127.0.0.1:8000",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    })
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:8000"
    assert "POST" in response.headers["access-control-allow-methods"]


def test_clinic_peer_cors_does_not_reflect_an_unapproved_origin():
    response = clinic_client.options("/api/lookup", headers={
        "Origin": "https://unapproved.example",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    })
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_search_routes_new_housing_employment_and_family_pathways():
    cases = [
        ("I owe rent and received an N4", "housing", "rent_or_payment"),
        ("My landlord wants to increase my rent", "housing", "rent_increase"),
        ("I think I was scammed", "consumer", "scam_or_identity_theft"),
        ("I am being sued in Small Claims Court for a debt", "consumer", "debt_lawsuit"),
        ("My workplace is unsafe", "employment", "workplace_safety"),
        ("My manager is harassing me at work", "employment", "workplace_harassment"),
        ("I am worried about family violence and safety", "family", "family_safety"),
    ]
    for query, topic, issue_type in cases:
        search = main_client.post("/api/search", json={"query": query, "locale": "en-CA"})
        assert search.status_code == 200
        result = search.json()
        assert result["status"] == "matched"
        assert (result["topic"], result["issue_type"]) == (topic, issue_type)
        pathway = main_client.post("/api/pathway", json={"legal_topic": topic, "issue_type": issue_type, "locale": "en-CA"})
        assert pathway.status_code == 200
        assert pathway.json()["status"] == "matched"
        assert len(pathway.json()["steps"]) == 3


def test_referral_status_is_unavailable_without_configured_recipient(monkeypatch):
    monkeypatch.delenv("CLINIC_REFERRAL_GATEWAY_URL", raising=False)
    monkeypatch.delenv("CLINIC_REFERRAL_GATEWAY_TOKEN", raising=False)
    monkeypatch.delenv("CLINIC_REFERRAL_RECIPIENTS_JSON", raising=False)
    response = main_client.get("/api/referrals/status")
    assert response.status_code == 200
    assert response.json()["configured"] is False
    assert response.json()["available_recipients"] == []


def test_referral_submission_fails_closed_without_gateway(monkeypatch):
    monkeypatch.delenv("CLINIC_REFERRAL_GATEWAY_URL", raising=False)
    monkeypatch.delenv("CLINIC_REFERRAL_GATEWAY_TOKEN", raising=False)
    monkeypatch.delenv("CLINIC_REFERRAL_RECIPIENTS_JSON", raising=False)
    response = main_client.post("/api/referrals", json={
        "recipient_id": "example-clinic", "consent": True, "consent_version": "2026-12-17-v1",
        "idempotency_key": "00000000-0000-4000-8000-000000000001", "locale": "en-CA", "legal_topic": "housing",
        "full_name": "Example Person", "email": "person@example.ca", "phone": "",
        "preferred_contact": "email", "summary": "I need help understanding my housing options.",
    })
    assert response.status_code == 503
    assert "not configured" in response.json()["error"].lower()


def test_referral_submission_rejects_unconfigured_recipient_before_network(monkeypatch):
    monkeypatch.setenv("CLINIC_REFERRAL_GATEWAY_URL", "https://referrals.example.ca/api/intake")
    monkeypatch.setenv("CLINIC_REFERRAL_GATEWAY_TOKEN", "test-secret")
    monkeypatch.setenv("CLINIC_REFERRAL_RECIPIENTS_JSON", '{"allowed-clinic":"Allowed Clinic"}')
    response = main_client.post("/api/referrals", json={
        "recipient_id": "other-clinic", "consent": True, "consent_version": "2026-12-17-v1",
        "idempotency_key": "00000000-0000-4000-8000-000000000002", "locale": "en-CA", "legal_topic": "housing",
        "full_name": "Example Person", "email": "person@example.ca", "phone": "",
        "preferred_contact": "email", "summary": "I need help understanding my housing options.",
    })
    assert response.status_code == 422
    assert "not an enabled referral recipient" in response.json()["error"].lower()


def test_referral_requires_explicit_consent_and_contact_method():
    no_consent = main_client.post("/api/referrals", json={
        "recipient_id": "example-clinic", "consent": False, "consent_version": "2026-12-17-v1",
        "idempotency_key": "00000000-0000-4000-8000-000000000003", "locale": "en-CA", "legal_topic": "housing",
        "full_name": "Example Person", "email": "person@example.ca", "phone": "",
        "preferred_contact": "email", "summary": "I need help understanding my housing options.",
    })
    assert no_consent.status_code == 422
    no_contact = main_client.post("/api/referrals", json={
        "recipient_id": "example-clinic", "consent": True, "consent_version": "2026-12-17-v1",
        "idempotency_key": "00000000-0000-4000-8000-000000000004", "locale": "en-CA", "legal_topic": "housing",
        "full_name": "Example Person", "email": "", "phone": "",
        "preferred_contact": "email", "summary": "I need help understanding my housing options.",
    })
    assert no_contact.status_code == 422


def test_clinic_location_search_returns_province_directory_matches_with_caveat():
    response = clinic_client.post("/api/search", json={
        "location_query": "Ottawa", "legal_topic": "housing", "locale": "en-CA",
    })
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "directory_entries_found"
    assert payload["clinics"]
    assert all("clinic_id" in clinic for clinic in payload["clinics"])
    assert "does not establish catchment" in payload["notice"].lower()


def test_clinic_location_search_rejects_home_address_and_extra_fields():
    address = clinic_client.post("/api/search", json={
        "location_query": "12 King Street West", "legal_topic": "housing", "locale": "en-CA",
    })
    assert address.status_code == 400
    extra = clinic_client.post("/api/search", json={
        "location_query": "Ottawa", "legal_topic": "housing", "locale": "en-CA", "full_name": "Example",
    })
    assert extra.status_code == 422
