"""Command-line checks for JSON agent/network configuration and text PII scans."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .guard import guard_outbound_text


def _walk(value: Any):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from _walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk(child)


def check_network(path: Path) -> list[str]:
    errors: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"{path}: cannot read valid JSON ({exc})"]
    if not isinstance(data, dict):
        return [f"{path}: root must be a JSON object"]
    objects = list(_walk(data))
    privacy_blocks = [obj.get("sly_data") for obj in objects if "sly_data" in obj]
    if not privacy_blocks:
        errors.append(f"{path}: missing explicit sly_data privacy policy")
    for block in privacy_blocks:
        # Support both the standalone utility's {"sly_data": {"allow": [...]}}
        # form and the Agentic Web network's allow.<direction>.sly_data arrays.
        if isinstance(block, list):
            continue
        if not isinstance(block, dict) or not isinstance(block.get("allow"), list):
            errors.append(f"{path}: sly_data must declare an explicit allow list")
    for obj in objects:
        effect = str(obj.get("effect", obj.get("classification", ""))).lower()
        if effect in {"write", "irreversible"}:
            schema = obj.get("inputSchema", obj.get("input_schema", obj.get("schema")))
            if not isinstance(schema, dict) or schema.get("type") != "object" or not isinstance(schema.get("properties"), dict):
                errors.append(f"{path}: {effect} action '{obj.get('name', 'unnamed')}' needs an object input schema with properties")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agentic-pii-guard", description="Scan text for common Canadian identifiers or check agent network JSON privacy/schema declarations.")
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan", help="scan text supplied as an argument")
    scan.add_argument("text")
    check = sub.add_parser("check", help="check one or more JSON manifest/network files")
    check.add_argument("files", nargs="+", type=Path)
    args = parser.parse_args(argv)
    if args.command == "scan":
        result = guard_outbound_text(args.text)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["allowed"] else 1
    errors: list[str] = []
    for path in args.files:
        errors.extend(check_network(path))
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Checked {len(args.files)} JSON file(s): privacy declarations and write-action schemas present.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
