from __future__ import annotations

from datetime import date

import pytest

from law_guide.security.pii_guard import guard_clinic_payload, guard_outbound_text, inspect_outbound_text
from law_guide.services.legal_services import calculate_n12_date_check, match_guided_pathway, search_legal_sources
from law_guide.services.packet_service import create_packet


def test_english_n12_search_returns_locale_matched_sources():
    result = search_legal_sources("I received an N12 notice from my landlord", "en-CA")
    assert result["status"] == "matched"
    assert result["sources"]
    assert all(source["locale"] == "en-CA" for source in result["sources"])
    assert any(source["publisher"] == "Landlord and Tenant Board" for source in result["sources"])
    assert any("ontario.ca/laws/statute/06r17" in source["url"] for source in result["sources"])
    assert all("stepstojustice.ca" not in source["url"].lower() for source in result["sources"])


def test_french_pathway_uses_french_source_records():
    result = match_guided_pathway("housing", "N12", "fr-CA")
    assert result["status"] == "matched"
    assert result["title"] == "Votre propriétaire dit qu’une personne veut emménager"
    assert len(result["steps"]) == 3
    assert all(source["locale"] == "fr-CA" for source in result["sources"])
    assert all(source["url"].startswith("https://") for source in result["sources"])


@pytest.mark.parametrize(("query", "locale"), [
    ("My landlord is harassing me", "en-CA"),
])
def test_unsupported_issues_fail_closed(query, locale):
    result = search_legal_sources(query, locale)
    assert result["status"] == "no_verified_source"
    assert result["sources"] == []
    assert result["topic_resource"]["url"].startswith("https://www.ontario.ca/")
    assert result["topic_resource"]["publisher"] == "Ontario e-Laws"


def test_n12_date_check_calculates_calendar_days_and_landlord_window():
    result = calculate_n12_date_check(
        "N12", date(2026, 10, 1), date(2026, 12, 1), "landlord_personal_use", "en-CA"
    )
    assert result["days_between_dates"] == 61
    assert result["minimum_notice_days"] == 60
    assert result["preliminary_notice_check"] == "at_least_60_calendar_days"
    assert result["landlord_l2_filing_date"] == "2026-12-31"
    assert "not a tenant deadline" in result["explanation"].lower()
    assert "cannot check" in result["explanation"].lower()


def test_n12_date_check_flags_less_than_60_days():
    result = calculate_n12_date_check(
        "N12", date(2026, 10, 1), date(2026, 11, 29), "unknown", "en-CA"
    )
    assert result["days_between_dates"] == 59
    assert result["preliminary_notice_check"] == "less_than_60_calendar_days"


def test_post_september_2026_landlord_own_use_explanation_is_qualified():
    result = calculate_n12_date_check(
        "N12", date(2026, 9, 21), date(2027, 1, 19), "landlord_personal_use", "en-CA"
    )
    assert result["days_between_dates"] == 120
    assert "120 days’ notice may affect whether the landlord must pay compensation" in result["explanation"]
    assert "cannot decide whether the exception applies" in result["explanation"]
    assert "Form T5" not in result["explanation"]


def test_purchaser_own_use_is_not_mixed_with_landlord_exception():
    result = calculate_n12_date_check(
        "N12", date(2026, 9, 21), date(2027, 1, 19), "purchaser_personal_use", "en-CA"
    )
    assert "does not apply when the notice says a buyer plans to move in" in result["explanation"]
    assert "Form T5" not in result["explanation"]


def test_date_check_rejects_termination_before_received_date():
    with pytest.raises(ValueError, match="cannot be earlier"):
        calculate_n12_date_check(
            "N12", date(2026, 12, 2), date(2026, 12, 1), "unknown", "en-CA"
        )


def test_pii_guard_detects_email_phone_full_postal_and_street_address():
    text = "Call 416-555-0134 or email person@example.ca. Address: 12 King Street. M3J 2G6."
    kinds = {finding.kind for finding in inspect_outbound_text(text)}
    assert {"phone", "email", "street-address", "postal-code"}.issubset(kinds)
    assert guard_outbound_text(text)["allowed"] is False


def test_clinic_payload_allows_only_exact_three_field_request():
    valid = {"postal_prefix": "M3J", "legal_topic": "housing", "locale": "en-CA"}
    assert guard_clinic_payload(valid)
    assert not guard_clinic_payload({**valid, "issue_description": "My landlord served an N12"})
    assert not guard_clinic_payload({**valid, "postal_prefix": "M3J 2G6"})


def test_packet_blocks_identifying_information_and_escapes_html():
    with pytest.raises(ValueError, match="personal information"):
        create_packet({
            "locale": "en-CA", "legal_topic": "housing", "pathway_title": "N12",
            "summary": "Contact me at person@example.ca", "checklist": [], "sources": [],
        })
    html, filename = create_packet({
        "locale": "en-CA", "legal_topic": "housing", "pathway_title": "N12 <script>",
        "summary": "General information only.", "checklist": ["Keep a copy of the notice."],
        "sources": [{"title": "Official source", "publisher": "Tribunals Ontario", "url": "https://tribunalsontario.ca/"}],
    })
    assert filename.startswith("law-guide-ontario-en-packet-")
    assert "N12 &lt;script&gt;" in html
    assert "<script>" not in html
    assert "community legal clinic can help" in html.lower()

@pytest.mark.parametrize(("query", "locale", "topic", "issue"), [
    ("My employer has not paid my wages", "en-CA", "employment", "unpaid_wages"),
    ("I was fired from my job", "en-CA", "employment", "termination"),
    ("My landlord will not fix the mould", "en-CA", "housing", "repairs_or_maintenance"),
    ("Mon propriétaire ne fait pas les réparations", "fr-CA", "housing", "repairs_or_maintenance"),
    ("ODSP was cut off", "en-CA", "income-assistance", "benefits_denial_or_cutoff"),
    ("Je me sépare de mon conjoint", "fr-CA", "family", "separation_or_divorce"),
    ("A business refuses to refund a defective product", "en-CA", "consumer", "refund_or_product"),
])
def test_source_backed_pathways_have_steps_documents_and_matching_sources(query, locale, topic, issue):
    result = search_legal_sources(query, locale)
    assert result["status"] == "matched"
    assert result["topic"] == topic
    assert result["issue_type"] == issue
    pathway = match_guided_pathway(topic, issue, locale)
    assert pathway["status"] == "matched"
    assert len(pathway["steps"]) >= 3
    assert len(pathway["required_docs"]) >= 3
    source_ids = {source["id"] for source in pathway["sources"]}
    assert {step["sourceId"] for step in pathway["steps"]}.issubset(source_ids)
    assert all(source["url"].startswith("https://") for source in pathway["sources"])
    assert all(source["locale"] == locale for source in pathway["sources"])

@pytest.mark.parametrize(("query", "locale", "topic", "issue"), [
    ("I want to apply for ODSP", "en-CA", "income-assistance", "benefits_application"),
    ("A collection agency called me about a debt", "en-CA", "consumer", "debt_or_collections"),
    ("Mon agence de recouvrement m’appelle au sujet d’une dette", "fr-CA", "consumer", "debt_or_collections"),
    ("I need help with child support after separation", "en-CA", "family", "child_or_spousal_support"),
])
def test_additional_issue_pathways_are_source_backed(query, locale, topic, issue):
    result = search_legal_sources(query, locale)
    assert result["status"] == "matched"
    assert (result["topic"], result["issue_type"]) == (topic, issue)
    pathway = match_guided_pathway(topic, issue, locale)
    assert pathway["status"] == "matched"
    assert len(pathway["steps"]) == 3
    assert len(pathway["required_docs"]) >= 3
    assert all(source["url"].startswith("https://") for source in pathway["sources"])


def test_new_rent_arrears_pathway_is_bilingual_and_source_backed():
    from law_guide.services.legal_services import match_guided_pathway
    for locale in ("en-CA", "fr-CA"):
        result = match_guided_pathway("housing", "rent_or_payment", locale)
        assert result["status"] == "matched"
        assert len(result["steps"]) == 3
        assert result["sources"]
        assert all(source["url"].startswith("https://") for source in result["sources"])


def test_new_workplace_harassment_pathway_is_bilingual_and_source_backed():
    from law_guide.services.legal_services import match_guided_pathway
    for locale in ("en-CA", "fr-CA"):
        result = match_guided_pathway("employment", "workplace_harassment", locale)
        assert result["status"] == "matched"
        assert len(result["steps"]) == 3
        assert result["sources"]


def test_new_family_safety_pathway_is_bilingual_and_has_immediate_safety_step():
    from law_guide.services.legal_services import match_guided_pathway
    for locale in ("en-CA", "fr-CA"):
        result = match_guided_pathway("family", "family_safety", locale)
        assert result["status"] == "matched"
        assert len(result["steps"]) == 3
        assert "911" in result["steps"][0]["summary"]



def test_new_rent_increase_and_scam_pathways_are_bilingual():
    from law_guide.services.legal_services import match_guided_pathway
    for topic, issue in (("housing", "rent_increase"), ("consumer", "scam_or_identity_theft")):
        for locale in ("en-CA", "fr-CA"):
            result = match_guided_pathway(topic, issue, locale)
            assert result["status"] == "matched"
            assert len(result["steps"]) == 3
            assert result["sources"]


def test_workplace_safety_and_debt_lawsuit_pathways_are_bilingual():
    from law_guide.services.legal_services import match_guided_pathway
    for topic, issue in (("employment", "workplace_safety"), ("consumer", "debt_lawsuit")):
        for locale in ("en-CA", "fr-CA"):
            result = match_guided_pathway(topic, issue, locale)
            assert result["status"] == "matched"
            assert len(result["steps"]) == 3
            assert result["sources"]
