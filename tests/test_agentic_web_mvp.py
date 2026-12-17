from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from clinic_finder.main import app as clinic_app, CLINICS, DIRECTORY
from law_guide.main import app as main_app

ROOT = Path(__file__).resolve().parents[1]


def test_main_site_publishes_valid_network_manifest_and_named_peer_link(monkeypatch):
    peer_origin = "https://clinics.example.ca"
    monkeypatch.setenv("CLINIC_FINDER_URL", peer_origin)
    client = TestClient(main_app)

    manifest_response = client.get("/agent-manifest.json")
    assert manifest_response.status_code == 200
    assert manifest_response.headers["access-control-allow-origin"] == "*"
    manifest = manifest_response.json()
    assert [(entry["name"], entry["front_man"]) for entry in manifest["networks"]] == [
        ("ontario_justice", "triage_front_man")
    ]
    assert manifest["networks"][0]["hocon"] == "/agents/ontario_justice.network.json"
    assert manifest["peer_policy"]["allow_origins"] == [peer_origin]
    assert manifest["llm_router"]["mode"] == "visitor-byok"

    links_response = client.get("/links.json")
    assert links_response.status_code == 200
    assert links_response.headers["access-control-allow-origin"] == "*"
    assert links_response.json()["networks"]["ontario_justice"]["clinic_directory"] == (
        f"{peer_origin}/agents/clinic_finder"
    )

    network_response = client.get("/agents/ontario_justice.network.json")
    assert network_response.status_code == 200
    assert network_response.headers["access-control-allow-origin"] == "*"
    network = network_response.json()
    assert network["tools"][0]["name"] == manifest["networks"][0]["front_man"]
    assert {agent["name"] for agent in network["tools"]} >= {
        "triage_front_man", "ontario_law_researcher", "intake_packet_builder", "clinic_directory"
    }
    for agent in network["tools"]:
        for direction in ("to_downstream", "from_downstream", "to_upstream", "to_tracing"):
            assert agent["allow"][direction]["sly_data"] == []


def test_peer_site_publishes_network_and_cors_enabled_read_only_mcp():
    client = TestClient(clinic_app)
    manifest = client.get("/agents/agent-manifest.json")
    network = client.get("/agents/clinic_finder.network.json")
    assert manifest.status_code == 200 and network.status_code == 200
    assert manifest.headers["access-control-allow-origin"] == "*"
    assert network.headers["access-control-allow-origin"] == "*"
    assert manifest.json()["networks"][0]["name"] == "clinic_finder"
    assert network.json()["tools"][0]["name"] == "clinic_finder_front_man"

    preflight = client.options(
        "/agents/mcp",
        headers={"Origin": "http://127.0.0.1:8000", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type,mcp-protocol-version"},
    )
    assert preflight.status_code in {200, 204}
    assert "POST" in preflight.headers["access-control-allow-methods"]
    assert "MCP-Protocol-Version" in preflight.headers["access-control-allow-headers"]

    initialized = client.post("/agents/mcp", json={
        "jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}},
    })
    assert initialized.status_code == 200
    assert initialized.json()["result"]["capabilities"]["tools"]["listChanged"] is False

    listing = client.post("/agents/mcp", json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert listing.status_code == 200
    assert [tool["name"] for tool in listing.json()["result"]["tools"]] == ["search_legal_clinics"]

    called = client.post("/agents/mcp", json={
        "jsonrpc": "2.0", "id": 3, "method": "tools/call",
        "params": {"name": "search_legal_clinics", "arguments": {
            "postal_prefix": "M3J", "legal_topic": "housing", "locale": "en-CA"
        }},
    })
    assert called.status_code == 200
    result = called.json()["result"]["structuredContent"]
    assert result["result_count"] > 0
    assert result["source_version"] == "March 2026"
    assert all(item.get("postal_code", "").startswith("M3J") for item in result["results"])
    assert "does not establish" in result["directory_caveat"].lower()
    assert result["official_locator"].startswith("https://www.legalaid.on.ca/")

    bad_call = client.post("/agents/mcp", json={
        "jsonrpc": "2.0", "id": 4, "method": "tools/call",
        "params": {"name": "search_legal_clinics", "arguments": {
            "postal_prefix": "M3J", "legal_topic": "housing", "locale": "en-CA", "street_address": "1 Main Street"
        }},
    })
    assert "error" in bad_call.json()

    bad_method = client.post("/agents/mcp", json={"jsonrpc": "2.0", "id": 5, "method": "tools/delete"})
    assert bad_method.json()["error"]["code"] == -32601


def test_clinic_directory_dataset_and_api_are_source_attributed_and_bounded():
    assert len(CLINICS) == 82
    assert DIRECTORY["source_version"] == "March 2026"
    client = TestClient(clinic_app)
    health = client.get("/api/health").json()
    assert health["directory_records"] == 82
    assert health["mcp_endpoint"] == "/agents/mcp"

    response = client.post("/api/lookup", json={"postal_prefix": "M3J", "legal_topic": "housing", "locale": "en-CA"})
    assert response.status_code == 200
    assert response.json()["clinics"]
    assert "does not establish" in response.json()["notice"].lower()
    assert "full_postal_code" not in response.json()
    invalid = client.post("/api/lookup", json={
        "postal_prefix": "M3J", "legal_topic": "housing", "locale": "en-CA", "full_address": "1 Main Street"
    })
    assert invalid.status_code == 422


def test_published_agent_files_are_resolved_json_not_local_hocon_references():
    main_network = json.loads((ROOT / "law_guide/data/agents/ontario_justice.network.json").read_text())
    clinic_network = json.loads((ROOT / "clinic_finder/agents/clinic_finder.network.json").read_text())
    for network in (main_network, clinic_network):
        assert isinstance(network["tools"], list) and network["tools"]
        serialized = json.dumps(network)
        assert "${" not in serialized
        assert "file://" not in serialized
        assert "AGENT_TOOL_PATH" not in serialized


def test_browser_runtime_validates_published_assets_and_rejects_unsafe_network_shapes():
    import os
    from playwright.sync_api import sync_playwright

    configured_browser = os.getenv("CHROMIUM_PATH")
    if not configured_browser and Path("/usr/bin/chromium").is_file():
        configured_browser = "/usr/bin/chromium"

    client = TestClient(main_app, base_url="http://127.0.0.1:8000")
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
            links: runtime.validateLinks(links, 'http://127.0.0.1:8000/'),
            network: runtime.validateNetwork(network, entry, linksForNetwork),
            localPeerManifestOnProduction: runtime.validateManifest({ ...manifest, peer_policy: { allow_origins: ['http://127.0.0.1:8001'] } }, 'https://lawguide.example/'),
            localPeerManifestOnDevelopment: runtime.validateManifest({ ...manifest, peer_policy: { allow_origins: ['http://127.0.0.1:8001'] } }, 'http://127.0.0.1:8000/'),
            localPeerLinkOnProduction: runtime.validateLinks({ version: 1, networks: { ontario_justice: { clinic_directory: 'http://127.0.0.1:8001/agents/clinic_finder' } } }, 'https://lawguide.example/'),
            localPeerLinkOnDevelopment: runtime.validateLinks({ version: 1, networks: { ontario_justice: { clinic_directory: 'http://127.0.0.1:8001/agents/clinic_finder' } } }, 'http://127.0.0.1:8000/'),
            piiEmail: runtime.containsPII('resident@example.ca'),
            piiStreet: runtime.containsPII('12 King Street West'),
            postalPrefixOnly: runtime.containsPII('M3J'),
            esaDeadline: runtime.calculateDeadline({deadline_type:'esa_claim',trigger_date:'2024-02-29'}, 'en-CA').estimated_due_date,
            benefitsReview: runtime.calculateDeadline({deadline_type:'benefits_internal_review',trigger_date:'2026-11-01'}, 'en-CA').estimated_due_date,
            smallClaimsDefence: runtime.calculateDeadline({deadline_type:'small_claims_defence',trigger_date:'2026-12-01'}, 'en-CA').estimated_due_date
          };
          const duplicate = structuredClone(network);
          duplicate.tools.push(structuredClone(duplicate.tools[1]));
          valid.duplicate = runtime.validateNetwork(duplicate, entry, linksForNetwork);
          const missingReference = structuredClone(network);
          missingReference.tools[1].tools.push('undeclared_agent');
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
            "manifest": manifest,
            "links": links,
            "network": network,
            "entry": entry,
            "linksForNetwork": links_for_network,
        })
        browser.close()

    assert result["manifest"] == []
    assert result["links"] == []
    assert result["network"] == []
    assert any("HTTPS" in error for error in result["localPeerManifestOnProduction"])
    assert result["localPeerManifestOnDevelopment"] == []
    assert any("HTTPS" in error for error in result["localPeerLinkOnProduction"])
    assert result["localPeerLinkOnDevelopment"] == []
    assert result["piiEmail"] is True
    assert result["piiStreet"] is True
    assert result["postalPrefixOnly"] is False
    assert result["esaDeadline"] == "2026-02-28"
    assert result["benefitsReview"] == "2026-12-01"
    assert any("Duplicate agent name" in error for error in result["duplicate"])
    assert any("undeclared agent or peer" in error for error in result["missingReference"])
    assert any("executable or server-only" in error for error in result["unsafeClass"])
    assert any("explicitly deny sly_data" in error for error in result["leakyPolicy"])
    assert any("max_steps must be between 1 and 30" in error for error in result["overBudget"])
