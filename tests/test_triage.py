from __future__ import annotations

import pytest

from law_guide.services.triage_service import classify_legal_issue
from law_guide.services.legal_services import search_legal_sources


@pytest.mark.parametrize("query", [
    "I received an N12 notice from my landlord",
    "My landlord says a family member wants to move in",
    "My landlord wants to live in my apartment",
    "My landlord is taking back the apartment for personal use",
])
def test_english_n12_plain_language_routes_to_the_n12_guide(query):
    result = search_legal_sources(query, "en-CA")
    assert result["status"] == "matched"
    assert result["issue_type"] == "n12_landlord_personal_use"
    assert result["sources"]
    assert all(source["locale"] == "en-CA" for source in result["sources"])


@pytest.mark.parametrize("query", [
    "Mon propriétaire veut emménager dans mon logement",
    "Mon proprio veut reprendre mon logement",
    "Avis pour usage personnel du propriétaire",
])
def test_french_n12_colloquial_phrases_route_to_the_french_guide(query):
    result = search_legal_sources(query, "fr-CA")
    assert result["status"] == "matched"
    assert result["issue_type"] == "n12_landlord_personal_use"
    assert result["sources"]
    assert all(source["locale"] == "fr-CA" for source in result["sources"])


@pytest.mark.parametrize(("query", "locale", "topic", "issue_type", "resource_url"), [
    ("My employer has not paid my wages", "en-CA", "employment", "unpaid_wages", "https://stepstojustice.ca/legal-topic/employment-and-work/"),
    ("I was fired from my job", "en-CA", "employment", "termination", "https://stepstojustice.ca/legal-topic/employment-and-work/"),
    ("I am separating from my spouse", "en-CA", "family", "separation_or_divorce", "https://stepstojustice.ca/legal-topic/family-law/"),
    ("ODSP was cut off", "en-CA", "income-assistance", "benefits_denial_or_cutoff", "https://stepstojustice.ca/legal-topic/income-assistance/"),
    ("A collection agency contacted me about a debt", "en-CA", "consumer", "debt_or_collections", "https://stepstojustice.ca/legal-topic/debt-and-consumer-rights/"),
    ("Mon employeur ne m’a pas payé", "fr-CA", "employment", "unpaid_wages", "https://stepstojustice.ca/fr/legal-topic/employment-and-work/"),
    ("Je me sépare de mon conjoint", "fr-CA", "family", "separation_or_divorce", "https://stepstojustice.ca/fr/legal-topic/family-law/"),
    ("Mes prestations ont diminué", "fr-CA", "income-assistance", "benefits_denial_or_cutoff", "https://stepstojustice.ca/fr/legal-topic/income-assistance/"),
    ("Une agence de recouvrement m’a contacté", "fr-CA", "consumer", "debt_or_collections", "https://stepstojustice.ca/fr/legal-topic/debt-and-consumer-rights/"),
])
def test_non_n12_issues_are_classified_but_not_answered_locally(query, locale, topic, issue_type, resource_url):
    result = search_legal_sources(query, locale)
    if issue_type in {"unpaid_wages", "termination", "separation_or_divorce", "benefits_denial_or_cutoff", "refund_or_product", "debt_or_collections", "child_or_spousal_support"}:
        assert result["status"] == "matched"
        assert result["topic"] == topic
        assert result["issue_type"] == issue_type
        assert result["sources"]
    else:
        assert result["status"] == "no_verified_source"
        assert result["topic"] == topic
        assert result["issue_type"] == issue_type
        assert result["sources"] == []
        assert result["topic_resource"]["url"] == resource_url


def test_ambiguous_or_unknown_search_does_not_default_to_housing():
    result = classify_legal_issue("I need help with a problem", "en-CA")
    assert result["status"] == "needs_clarification"
    assert result["topic"] is None
    assert len(result["clarification_options"]) == 5


def test_general_landlord_question_does_not_assume_n12():
    result = classify_legal_issue("I have a question about my landlord", "en-CA")
    assert result["status"] == "needs_clarification"
    assert result["topic"] == "housing"
    assert result["issue_type"] == "housing_unspecified"


def test_mixed_legal_areas_asks_user_to_choose_a_starting_point():
    result = classify_legal_issue("My employer fired me and my landlord wants me to move", "en-CA")
    assert result["status"] == "needs_clarification"
    assert result["issue_type"] == "multiple_topics"
    assert {item["append_text"] for item in result["clarification_options"]} == {"housing issue", "employment issue"}


@pytest.mark.parametrize(("query", "locale"), [
    ("My landlord told me I have to move out", "en-CA"),
    ("My landlord says repairs or renovations mean I must move out", "en-CA"),
    ("Mon propriétaire me demande de déménager et je ne sais pas pourquoi", "fr-CA"),
    ("Mon propriétaire me demande de partir pour des rénovations", "fr-CA"),
])
def test_move_out_reason_followups_do_not_claim_n12_or_repeat_the_same_question(query, locale):
    result = classify_legal_issue(query, locale)
    if result["status"] == "needs_clarification":
        option = next((item for item in result["clarification_options"] if "not sure" in item["append_text"].lower() or "ne sais pas" in item["append_text"].lower()), None)
        assert option is not None
        result = classify_legal_issue(option["append_text"], locale)
    assert result["status"] == "no_verified_source"
    assert result["issue_type"] != "n12_landlord_personal_use"


def test_other_housing_issue_option_leads_to_a_honest_coverage_result():
    result = classify_legal_issue("another housing issue", "en-CA")
    assert result["status"] == "no_verified_source"
    assert result["issue_type"] == "other_housing_issue"


def test_new_pathways_route_plain_language_issues():
    from law_guide.services.triage_service import classify_legal_issue
    cases = [
        ("I owe rent and received an N4", "housing", "rent_or_payment"),
        ("My landlord wants to increase my rent", "housing", "rent_increase"),
        ("I think I was scammed", "consumer", "scam_or_identity_theft"),
        ("I am being sued in Small Claims Court for a debt", "consumer", "debt_lawsuit"),
        ("My workplace is unsafe", "employment", "workplace_safety"),
        ("My manager is harassing me at work", "employment", "workplace_harassment"),
        ("I am worried about family violence and safety", "family", "family_safety"),
    ]
    for query, topic, issue in cases:
        result = classify_legal_issue(query, "en-CA")
        assert result["status"] == "matched"
        assert (result["topic"], result["issue_type"]) == (topic, issue)
