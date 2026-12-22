# Agentic Web conformance update

This update aligns the published first-party site actions with the Agentic Web MVP site-action convention.

## Implementation

- `/agent-manifest.json` declares the six first-party actions in `actions.agentTools`.
- The published `ontario_justice` network references those actions with their `website_` names.
- The browser runtime resolves each published `website_<action>` name to the existing first-party action handler. The model receives the published name; execution continues through the application's registered handler and existing schema/effect checks.
- Existing unprefixed action references remain supported by the browser runtime for backwards compatibility.
- Regression tests cover manifest/network parity, runtime validation, the public tool names offered to the model, and real browser journeys that execute legal search, checklist update, clinic lookup and packet preparation.
- The standalone PII/network linter accepts both its original `{ "sly_data": { "allow": [] } }` form and the directional `allow.<direction>.sly_data` arrays used by this application's published network.

## Verification run for this source package

- `python -m compileall -q law_guide agentic_pii_guard tests` — passed.
- `node --check law_guide/static/js/agent-runtime.js` — passed.
- `node --check law_guide/static/js/app.js` — passed.
- `PYTHONPATH=. python -m agentic_pii_guard.cli check law_guide/data/agents/ontario_justice.network.json` — passed.
- `PYTHONPATH=. pytest -q` — 122 passed, including the browser-journey tests.

## Deployment and remaining conformance check

This ZIP is a source update; it does not deploy the application. The official deployed-site conformance checker was not run as part of this package build. Its page check should be rerun against the deployed URL after deployment.

The manifest continues to use visitor-configured BYOK inference and intentionally does not claim a default provider endpoint. A `base_url` was not invented for M4; the checker must evaluate the configured browser runtime/model path when a usable provider profile is available.
