# Law Guide Ontario

Law Guide Ontario is a bilingual Ontario legal-information application built with **FastAPI, Jinja2, CSS and browser JavaScript**. It combines deterministic source-backed guidance with an optional browser-executed multi-agent assistant. The app remains usable without an inference profile.

## User experience

The first screen starts with search. A person describes what happened in everyday language; they do not need to know a form number or choose a legal category. Matching guidance opens one action at a time. **Back** and **Next** move through the actions, and focus moves to the current heading. Optional tools, legal sources and the Agent Spec Inspector remain behind disclosures.

The current catalogue includes seventeen issue-specific pathways across five issue areas:

- **Housing:** N12 landlord/purchaser personal use; repairs and maintenance; rent arrears / N4 notices; rent increases.
- **Employment:** unpaid wages; termination or layoff.
- **Family:** separation/divorce; parenting and support issues after separation (general orientation only).
- **Income assistance:** Ontario Works / ODSP applications; refusals, reductions or cutoffs.
- **Consumer:** product/refund disputes; collection-agency contact.

English (`en-CA`) and French (`fr-CA`) use separate source records. These are limited legal-information guides, not comprehensive advice. Unsupported issues are routed to public topic resources without inventing an answer. Source-check dates are not legal-professional approval.

The N12 and selected employment/benefit date calculations perform limited calendar arithmetic only. They do not decide a legal claim or determine every deadline exception. Check the decision or notice and current official rules.

## Agentic Web architecture

The browser runs the published agent graph. FastAPI serves the application, resolved network JSON and first-party deterministic capabilities; it does not run the model agent graph.

| Published/runtime artifact | Location | Purpose |
|---|---|---|
| Main agent manifest | `/agent-manifest.json` | Publishes the `ontario_justice` network, front agent, router mode and peer-origin policy |
| Main network | `/agents/ontario_justice.network.json` | Neuro SAN-style data-only graph with triage, research and intake/packet agents |
| Peer links | `/links.json` | Maps the named `clinic_directory` reference to the clinic peer network URL |
| Browser runtime | `/static/js/agent-runtime.js` | Validates the graph, runs agents, streams inference, checks consent, enforces budgets and dispatches capabilities |
| Clinic peer manifest | `/agents/agent-manifest.json` on the clinic service | Publishes the exact `clinic_finder` network |
| Clinic peer network | `/agents/clinic_finder.network.json` | Data-only peer graph with a read-only directory search capability |
| Clinic MCP endpoint | `/agents/mcp` on the clinic service | Exposes the directory search over JSON-RPC MCP |

The `triage_front_man` delegates grounded research to `ontario_law_researcher` and local planning to `intake_packet_builder`. The triage agent may request the `clinic_directory` peer. Peer artifacts are fetched and run by the caller's browser after an origin-and-purpose consent prompt. The peer inherits the caller's selected inference router; it does not receive the caller's model credential.

## Inference and privacy

The AI assistant is optional. The visitor configures a compatible inference endpoint, model and API key in Assistant settings. The key is stored in the current site's browser storage and sent only to the selected model endpoint. Supported presets include OpenAI, OpenRouter and Ollama; a custom compatible endpoint is available. The Otari option requires the operator to enter the compatible endpoint supplied by that provider. A live endpoint and provider-specific CORS/tool-call compatibility must be tested before advertising a provider as production-ready.

Private intake values remain in the form until cleared or the page is left. Persistent case records are stored only in an encrypted browser-local vault using PBKDF2-derived AES-GCM keys; the passphrase is never stored or sent to the server. The vault supports multiple cases and encrypted backup export/import. The published agent network denies private-context flow in all directions by default. The clinic peer receives only the user-approved directory search arguments; no name, contact details, full postal code, case narrative or model credential is sent. The PII scanner catches common identifiers but is not a complete detector.

The Agent Spec Inspector shows the active network and router, approved peer origins, and a redacted execution log. It does not display credentials or private intake values.

## Clinic directory and printable packet

The clinic directory is a separate service and peer site. It contains 82 records from the CLEO March 2026 source snapshot and supports postal-prefix or city/region/clinic-name search. It is not a live, guaranteed-complete province-wide directory. Search results do not establish catchment, eligibility or current intake. Users must confirm directly with a clinic.

`prepare_printable_packet` creates a downloadable PDF information packet from sanitized pathway, checklist, next-step and source data after explicit confirmation. If the user explicitly chooses to include private intake details, the browser creates a separate local print view; those details are not sent to the PDF endpoint or application server. The separate referral workflow and outbound adapter require an approved receiving clinic, secure HTTPS gateway, bearer credential and recipient allowlist. No recipient is configured in the current development deployment, so referral submission is disabled until those details are supplied.

## Project structure

```text
law-guide-ontario/
  law_guide/
    main.py
    data/agents/             Main manifest-backed network and peer links
    security/                Request and personal-information screening
    services/                Legal search, triage, pathways and date logic
    templates/               Jinja2 pages
    static/css/              Responsive styles and accessibility preferences
    static/js/               Browser runtime and application behaviour
  clinic_finder/
    main.py
    agents/                  Peer manifest and resolved network
    data/                    Source-attributed clinic directory extract
  agentic_pii_guard/         Standalone Python PII scanner and network-policy linter
  scripts/                   Local two-service launcher
  tests/                     Service, network, API, accessibility and browser tests
  docs/                      Conformance, legal coverage, privacy and validation notes
  requirements.txt
  requirements-dev.txt
  pyproject.toml
```

The browser runtime is served from the main site's static assets; the network definitions are data artifacts.

## Run locally

Python 3.11 or later is required.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/run_local.py
```

On Windows PowerShell, activate with `.venv\\Scripts\\Activate.ps1`. The launcher starts:

- Law Guide Ontario: `http://127.0.0.1:8000`
- Community legal clinic peer: `http://127.0.0.1:8001`

The main site reads `CLINIC_FINDER_URL`. For deployment, set it to the clinic peer's public HTTPS URL and configure the peer's exact `CLINIC_ALLOWED_ORIGINS` caller origin. Do not use the loopback defaults in a public deployment.

## Run tests

```sh
python -m pytest -q
```

The suite includes service logic, strict route validation, public artifact publication, peer MCP protocol checks, graph validation, browser BYOK routing, private-context isolation, peer consent approval/denial, internal agent delegation, confirmed site actions and responsive/accessibility journeys. The browser suite exercises the actual Jinja-rendered page, CSS, JavaScript runtime and API handlers. Where browser loopback navigation is restricted by the test environment, application requests use a test-client bridge; separate socket-level checks are required for deployed HTTPS/CORS acceptance.

## Accessibility

The interface is built toward WCAG 2.2 AA: semantic landmarks, skip navigation, labelled inputs, keyboard-operable dialogs, restored focus, visible focus styles, live status messages, responsive reflow, reduced motion, high contrast, link preferences, light/dark themes, and text sizing at 75%, 100% and 150%. Automated checks include key contrast pairs, keyboard dialog behaviour and responsive widths. A manual audit with keyboard-only use, screen readers, browser zoom, text-spacing overrides, forced colours and mobile assistive technology is still required. Formal WCAG conformance has not been certified.

## Standalone privacy utility

The `agentic_pii_guard` Python package includes a limited Canadian PII pattern scanner and a network-policy linter:

```sh
python -m agentic_pii_guard.cli scan "Email me at person@example.ca"
python -m agentic_pii_guard.cli check path/to/agent.network.json
```

This utility supplements, but does not replace, the browser runtime's own validation, private-context policy or action authorization.

## Legal information notice

This service provides general legal information, not legal advice. The pathways cover only the specific issues listed above. Source links and wording were checked on 17 December 2026; this is not legal-professional review or a guarantee that every exception is covered. Legal rules, source pages, clinic service areas and intake availability can change. Consult current official sources and a qualified legal professional for advice about an individual situation.

### Weekly clinic-directory source maintenance

The directory updater checks the official CLEO PDF (`https://www.cleo.on.ca/wp-content/uploads/ontario.pdf`) weekly. If the PDF hash is unchanged, it exits without creating a new candidate. If the source changes, it stores the PDF, extracted text and a manifest under `clinic_finder/data/source_review/`; the scheduled GitHub workflow opens a review pull request. It never overwrites `ontario_clinics.json` automatically. A maintainer must reconcile clinic names, office addresses, phone numbers, websites, satellite locations and specialty scope before updating the live records and source hash.

Run the check manually with `python scripts/update_clinic_directory.py`. The live directory currently contains 82 organization records from the March 2026 CLEO directory. Satellite-area notes are not verified catchment boundaries or independently confirmed clinic offices. The official [Legal Aid Ontario clinic locator](https://www.legalaid.on.ca/legal-clinics/) remains the authoritative route for address-based catchment checks.

### Secure clinic referrals

The application now includes a consent-gated referral workflow and an outbound gateway adapter. It sends only the selected recipient, name, one contact method, legal topic and a short user-written summary. It does not send private notes, uploaded documents, full postal codes, income or immigration details. The gateway must be configured with `CLINIC_REFERRAL_GATEWAY_URL`, `CLINIC_REFERRAL_GATEWAY_TOKEN` and `CLINIC_REFERRAL_RECIPIENTS_JSON`. The endpoint must use HTTPS, accept an idempotent JSON POST and return HTTP 202 with a `receipt_id`. Redirects are not followed. Until a clinic supplies and approves this interface, referral submission remains disabled and users are directed to contact clinics using their published details. The application does not claim a referral was sent unless the receiving gateway returns a valid receipt.
