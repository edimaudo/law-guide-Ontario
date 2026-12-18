from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlparse

from law_guide.services.legal_services import (
    GUIDE_SOURCES,
    ISSUE_SOURCE_IDS,
    TOPIC_GUIDES,
    EXTRA_SOURCE_IDS,
    load_sources,
    match_guided_pathway,
    search_legal_sources,
)
from law_guide.services.triage_service import SUPPORTED_PATHWAYS
from law_guide.services.triage_service import DATA_FILE as TOPIC_RESOURCES_FILE

FORBIDDEN_HOST = "stepstojustice.ca"
ALLOWED_LEGAL_HOSTS = {
    "ontario.ca", "www.ontario.ca", "tribunalsontario.ca", "tm2.tribunalsontario.ca",
    "laws-lois.justice.gc.ca", "antifraudcentre-centreantifraude.ca", "centreantifraude.ca",
    "canada.ca", "www.canada.ca",
}
LOCALES = ("en-CA", "fr-CA")


def _assert_official_https(url: str) -> None:
    parsed = urlparse(url)
    assert parsed.scheme == "https"
    assert parsed.hostname in ALLOWED_LEGAL_HOSTS
    assert FORBIDDEN_HOST not in (parsed.hostname or "").lower()


def test_legal_source_catalogues_contain_only_official_sources():
    legal = load_sources()
    topics = json.loads(TOPIC_RESOURCES_FILE.read_text(encoding="utf-8"))

    for locale_data in legal["locales"].values():
        for source in locale_data["sources"]:
            _assert_official_https(source["url"])
            assert FORBIDDEN_HOST not in source["publisher"].lower()
            assert "steps to justice" not in source["title"].lower()

    for topic in topics["topics"].values():
        for locale in LOCALES:
            _assert_official_https(topic[locale]["url"])
            assert FORBIDDEN_HOST not in topic[locale]["publisher"].lower()


def test_every_classified_pathway_has_an_official_issue_source_mapping():
    mapped = {
        (topic, issue)
        for topic, issue_map in ISSUE_SOURCE_IDS.items()
        for issue in issue_map
    }
    # N12 uses its dedicated curated source collection; all other 16 issue
    # types use an independent issue-specific source mapping.
    assert len(SUPPORTED_PATHWAYS) == 17
    assert mapped == SUPPORTED_PATHWAYS - {("housing", "n12_landlord_personal_use")}

    for topic, issue_map in ISSUE_SOURCE_IDS.items():
        for issue, ids in issue_map.items():
            for locale in LOCALES:
                locale_map = GUIDE_SOURCES[topic][locale]
                assert set(ids).issubset(locale_map)
                for _, _, url in (locale_map[source_id] for source_id in ids):
                    _assert_official_https(url)


def test_all_guided_pathways_resolve_to_official_sources_in_both_languages():
    for topic, issue_map in TOPIC_GUIDES.items():
        for issue, localized in issue_map.items():
            for locale in LOCALES:
                if locale not in localized:
                    continue
                pathway = match_guided_pathway(topic, issue, locale)
                assert pathway["status"] == "matched"
                assert pathway["sources"]
                for source in pathway["sources"]:
                    _assert_official_https(source["url"])
                    assert source["locale"] == locale


def test_n12_extra_sources_resolve_in_both_languages():
    legal = load_sources()
    for locale, source_ids in EXTRA_SOURCE_IDS.items():
        available = {source["id"] for source in legal["locales"][locale]["sources"]}
        assert set(source_ids).issubset(available)


def test_non_n12_issue_never_falls_through_to_n12_corpus():
    examples = [
        ("My workplace is unsafe", "en-CA"),
        ("My manager is harassing me at work", "en-CA"),
        ("My landlord wants to increase my rent", "en-CA"),
        ("I am worried about family violence and safety", "en-CA"),
        ("Je pense avoir été victime d’une fraude", "fr-CA"),
    ]
    for query, locale in examples:
        result = search_legal_sources(query, locale)
        assert result["sources"]
        assert all("n12" not in source["id"].lower() for source in result["sources"])
        assert all("stepstojustice.ca" not in source["url"].lower() for source in result["sources"])
        assert all(source["locale"] == locale for source in result["sources"])


def test_steps_to_justice_is_not_referenced_by_application_code_or_content():
    app_root = Path(__file__).resolve().parents[1] / "law_guide"
    forbidden = ("stepstojustice.ca", "steps to justice", "justice pas-à-pas")
    for path in app_root.rglob("*"):
        if path.is_file() and path.suffix.lower() in {".py", ".json", ".html", ".js", ".css"}:
            body = path.read_text(encoding="utf-8").lower()
            assert not any(term in body for term in forbidden), f"UI reference leaked into app content: {path}"
