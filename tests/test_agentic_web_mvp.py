from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from law_guide.main import app as main_app
from law_guide.services.clinic_directory import CLINICS, DIRECTORY

ROOT = Path(__file__).resolve().parents[1]
client = TestClient(main_app)


def test_main_site_publishes_one_network_and_no_default_external_peers():
    manifest_response = client.get("/agent-manifest.json")
    assert manifest_response.status_code == 200
    assert manifest_response.headers["access-control-allow-origin"] == "*"
    manifest = manifest_response.json()
    assert [(item["name"], item["front_man"]) for item in manifest["networks"]] == [
        ("ontario_justice", "triage_front_man")
    ]
    assert manifest["networks"][0]["hocon"] == "/agents/ontario_justice.network.json"
    assert manifest["peer_policy"]["allow_origins"] == []
    assert manifest["llm_router"]["mode"] == "visitor-byok"
    expected_site_actions = {
        "search_legal_qa",
        "match_guided_pathway",
        "search_clinic_directory",
        "calculate_legal_deadline",
        "update_intake_checklist",
        "prepare_printable_packet",
    }
    assert manifest["actions"]["version"] == 1
    assert set(manifest["actions"]["agentTools"]) == expected_site_actions
    assert "capabilities" not in manifest

    links_response = client.get("/links.json")
    assert links_response.status_code == 200
    assert links_response.headers["access-control-allow-origin"] == "*"
    assert links_response.json() == {"version": 1, "networks": {"ontario_justice": {}}}

    network_response = client.get("/agents/ontario_justice.network.json")
    assert network_response.status_code == 200
    assert network_response.headers["access-control-allow-origin"] == "*"
    network = network_response.json()
    agents = {agent["name"]: agent for agent in network["tools"]}
    assert set(agents) == {"triage_front_man", "ontario_law_researcher", "intake_packet_builder"}
    assert "website_search_clinic_directory" in agents["triage_front_man"]["tools"]
    assert set(agents["ontario_law_researcher"]["tools"]) == {
        "website_search_legal_qa", "website_match_guided_pathway"
    }
    assert set(agents["intake_packet_builder"]["tools"]) == {
        "website_calculate_legal_deadline",
        "website_update_intake_checklist",
        "website_prepare_printable_packet",
    }
    assert "website_search_clinic_directory" in agents["triage_front_man"]["instructions"]
    assert "clinic_directory" not in agents
    assert "first-party" in agents["triage_front_man"]["instructions"].lower()
    for agent in agents.values():
        for direction in ("to_downstream", "from_downstream", "to_upstream", "to_tracing"):
            assert agent["allow"][direction]["sly_data"] == []


def test_directory_is_bundled_read_only_data_owned_by_the_main_site():
    assert len(CLINICS) == 82
    assert DIRECTORY["source_version"] == "March 2026"
    health = client.get("/api/health").json()
    assert health["clinic_directory"] == {
        "mode": "first_party_read_only", "records": 82, "source_version": "March 2026"
    }
    response = client.post("/api/clinic-directory/lookup", json={
        "postal_prefix": "M3J", "legal_topic": "housing", "locale": "en-CA"
    })
    assert response.status_code == 200
    assert response.json()["clinics"]
    assert "does not establish" in response.json()["notice"].lower()
    assert response.headers["cache-control"] == "no-store"


def test_only_the_main_resolved_agent_network_is_published():
    network = json.loads((ROOT / "law_guide/data/agents/ontario_justice.network.json").read_text())
    assert isinstance(network["tools"], list) and network["tools"]
    serialized = json.dumps(network)
    assert "${" not in serialized
    assert "file://" not in serialized
    assert "AGENT_TOOL_PATH" not in serialized
    assert "clinic_finder" not in serialized
    assert "search_legal_clinics" not in serialized


def test_browser_runtime_validates_main_manifest_network_and_rejects_unsafe_shapes():
    import os
    from playwright.sync_api import sync_playwright

    configured_browser = os.getenv("CHROMIUM_PATH")
    if not configured_browser and Path("/usr/bin/chromium").is_file():
        configured_browser = "/usr/bin/chromium"

    manifest = client.get("/agent-manifest.json").json()
    links = client.get("/links.json").json()
    network = client.get("/agents/ontario_justice.network.json").json()
    entry = manifest["networks"][0]
    links_for_network = links["networks"][entry["name"]]

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=configured_browser)
        page = browser.new_page()
        page.set_content("<!doctype html><html><body></body></html>")
        page.add_script_tag(content=(ROOT / "law_guide/static/js/agent-runtime.js").read_text(encoding="utf-8"))
        result = page.evaluate("""({manifest, links, network, entry, linksForNetwork}) => {
          const runtime = window.AgentRuntime;
          const valid = {
            manifest: runtime.validateManifest(manifest),
            links: runtime.validateLinks(links, 'https://lawguide.example/'),
            network: runtime.validateNetwork(network, entry, linksForNetwork),
            emptyPeers: Object.keys(linksForNetwork).length === 0,
            piiEmail: runtime.containsPII('resident@example.ca'),
            piiStreet: runtime.containsPII('12 King Street West'),
            postalPrefixOnly: runtime.containsPII('M3J'),
            smallClaimsDefence: runtime.calculateDeadline({deadline_type:'small_claims_defence',trigger_date:'2026-12-01'}, 'en-CA').estimated_due_date
          };
          const legacyNames = structuredClone(network);
          const legacyActions = [
            'search_legal_qa', 'match_guided_pathway', 'search_clinic_directory',
            'calculate_legal_deadline', 'update_intake_checklist', 'prepare_printable_packet'
          ];
          for (const agent of legacyNames.tools) {
            agent.tools = (agent.tools || []).map(name =>
              typeof name === 'string' && name.startsWith('website_') && legacyActions.includes(name.slice(8))
                ? name.slice(8) : name
            );
          }
          valid.legacySiteActionNames = runtime.validateNetwork(legacyNames, entry, linksForNetwork);
          const duplicate = structuredClone(network);
          duplicate.tools.push(structuredClone(duplicate.tools[1]));
          valid.duplicate = runtime.validateNetwork(duplicate, entry, linksForNetwork);
          const missingReference = structuredClone(network);
          missingReference.tools[0].tools.push('undeclared_agent');
          valid.missingReference = runtime.validateNetwork(missingReference, entry, linksForNetwork);
          const unsafe = structuredClone(network);
          unsafe.tools[0].class = 'arbitrary.executable.Tool';
          valid.unsafeClass = runtime.validateNetwork(unsafe, entry, linksForNetwork);
          const leaky = structuredClone(network);
          leaky.tools[0].allow.to_downstream.sly_data = ['full_name'];
          valid.leakyPolicy = runtime.validateNetwork(leaky, entry, linksForNetwork);
          const overBudget = structuredClone(network);
          overBudget.max_steps = 31;
          valid.overBudget = runtime.validateNetwork(overBudget, entry, linksForNetwork);
          return valid;
        }""", {
            "manifest": manifest, "links": links, "network": network,
            "entry": entry, "linksForNetwork": links_for_network,
        })
        browser.close()

    assert result["manifest"] == []
    assert result["links"] == []
    assert result["network"] == []
    assert result["legacySiteActionNames"] == []
    assert result["emptyPeers"] is True
    assert result["piiEmail"] is True
    assert result["piiStreet"] is True
    assert result["postalPrefixOnly"] is False
    assert result["smallClaimsDefence"] == "2026-12-21"
    assert any("Duplicate agent name" in error for error in result["duplicate"])
    assert any("undeclared agent or peer" in error for error in result["missingReference"])
    assert any("executable or server-only" in error for error in result["unsafeClass"])
    assert any("explicitly deny sly_data" in error for error in result["leakyPolicy"])
    assert any("max_steps must be between 1 and 30" in error for error in result["overBudget"])
