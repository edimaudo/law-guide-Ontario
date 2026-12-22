from __future__ import annotations

import json
from pathlib import Path

from agentic_pii_guard.cli import check_network
from agentic_pii_guard import guard_outbound_text


def test_standalone_guard_detects_canadian_pii_patterns():
    result = guard_outbound_text("Email me at person@example.ca or call 416-555-0134")
    assert result["allowed"] is False
    assert {finding["kind"] for finding in result["findings"]} == {"email", "phone"}


def test_network_linter_requires_explicit_privacy_and_write_schemas(tmp_path: Path):
    path = tmp_path / "sample.network.json"
    path.write_text(json.dumps({
        "sly_data": {"allow": []},
        "actions": [{"name": "save", "effect": "write", "inputSchema": {"type": "object", "properties": {"title": {"type": "string"}}}}],
    }), encoding="utf-8")
    assert check_network(path) == []


def test_network_linter_rejects_missing_privacy_and_action_schema(tmp_path: Path):
    path = tmp_path / "unsafe.network.json"
    path.write_text(json.dumps({"actions": [{"name": "send", "effect": "irreversible"}]}), encoding="utf-8")
    errors = check_network(path)
    assert any("sly_data" in error for error in errors)
    assert any("object input schema" in error for error in errors)


def test_network_linter_accepts_agentic_web_directional_sly_data_allow_lists(tmp_path: Path):
    path = tmp_path / "ontario_justice.network.json"
    directions = ("to_downstream", "from_downstream", "to_upstream", "to_tracing")
    path.write_text(json.dumps({
        "tools": [{
            "name": "triage_front_man",
            "allow": {direction: {"sly_data": []} for direction in directions},
        }]
    }), encoding="utf-8")
    assert check_network(path) == []

