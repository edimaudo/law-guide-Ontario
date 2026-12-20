# Law Guide Ontario


## Product scope



## Agentic Web architecture

The model agent graph runs in the browser. FastAPI serves the application, public JSON artifacts and deterministic first-party capabilities.

| Artifact | Location | Purpose |
|---|---|---|
| Agent manifest | `/agent-manifest.json` | Publishes the `ontario_justice` network, front agent, visitor-selected router mode and peer policy |
| Agent network | `/agents/ontario_justice.network.json` | Resolved JSON graph with triage, legal research and intake/packet agents |
| Network links | `/links.json` | Publishes the current network-link map; no external peer is configured by default |
| Browser runtime | `/static/js/agent-runtime.js` | Validates the network, delegates between internal agents, streams inference and dispatches actions |
| Application interface | `/` | Lets residents search, open guided pathways, use the assistant and run confirmed website actions |
| First-party capabilities | `/api/*` | Legal search, pathway retrieval, date calculations, directory search and packet generation |

The `triage_front_man` delegates grounded research to `ontario_law_researcher` and local planning to `intake_packet_builder`. The directory is exposed as the `search_clinic_directory` first-party website action; it is not a separate agent or peer. The directory search is read-only. Checklist updates are local to the page. Printable packets are created locally or from sanitized information supplied to the packet endpoint after the user's confirmation.

The published network is declarative JSON and can be discovered by compatible agentic websites. The browser runtime supports optional peer composition, but this deployment publishes no external peer links and permits no peer origins by default. No second application or external clinic connection is needed.

## Inference and privacy

The AI assistant is optional. A visitor can configure a compatible inference endpoint, model and API key in Assistant settings. The key is stored in the current site's browser storage and sent only to the selected model endpoint. Supported profiles include OpenAI, OpenRouter, Otari, Ollama and a custom OpenAI-compatible endpoint. A live endpoint and provider-specific CORS/tool-call compatibility are separate from the regular legal search and guided pathways, which remain available without a configured model.

Private intake values remain in the form until cleared or the page is left. Persistent case records are stored in an encrypted browser-local vault using PBKDF2-derived AES-GCM keys; the passphrase is never stored or sent to the server. The published agent network denies private-context flow in all directions by default. The model does not receive the structured private intake fields. Directory searches use only their separately reviewed three-field search payload. The PII scanner catches common identifiers but is not a complete detector.

Runtime diagnostics remain available in the page for application-level operation but are hidden from the default resident-facing experience. There are no clinic peer settings, clinic MCP credentials or referral controls in the application. The interface uses a first-party system-font stack and does not load third-party font assets.

## Project structure

```text
law-guide-ontario/
  law_guide/
    main.py
    data/
      agents/                 Published main agent network
      ontario_clinics.json    Read-only directory records
      source_review/          Review candidates from the weekly source monitor
    security/                 Request and personal-information screening
    services/                 Legal search, directory, pathways and packet logic
    templates/                Jinja2 pages
    static/css/               Responsive styles and accessibility preferences
    static/js/                Browser runtime and application behaviour
  agentic_pii_guard/          Standalone Python PII scanner and network-policy linter
  scripts/                    Single-app launcher and directory-source updater
  tests/                      Service, network, API, accessibility and browser journeys
  docs/                       Conformance, legal coverage, privacy and release notes
  .github/workflows/          Weekly directory source review workflow
  vercel.json                 Vercel Python deployment configuration
  requirements.txt
  requirements-dev.txt
  pyproject.toml
```

## Run locally

Python 3.11 or later is required.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/run_local.py
```

On Windows PowerShell, activate with `.venv\\Scripts\\Activate.ps1`. The application runs at `http://127.0.0.1:8000`. There is one FastAPI service; the directory is bundled with it.

For Vercel, deploy from the project root with the included `vercel.json`. The main application and its bundled data, templates and static assets are included in the Python function build. No clinic URL, clinic CORS allowlist or referral credential is required.

## Directory maintenance

The updater checks the official CLEO PDF (`https://www.cleo.on.ca/wp-content/uploads/ontario.pdf`) weekly. If the PDF hash is unchanged, it exits without creating a candidate. If the source changes, it stores the PDF, extracted text and a manifest under `law_guide/data/source_review/`; the scheduled GitHub workflow opens a review pull request. It never overwrites `law_guide/data/ontario_clinics.json` automatically. A maintainer reviews clinic names, office addresses, phone numbers, websites, satellite locations and service notes before updating the live records and source hash.

Run the check manually with `python scripts/update_clinic_directory.py`. The live dataset currently contains 82 organization records from the March 2026 CLEO directory. Satellite-area notes are not verified catchment boundaries or independently confirmed clinic offices. The official [Legal Aid Ontario clinic locator](https://www.legalaid.on.ca/legal-clinics/) remains the authoritative route for address-based catchment checks.

## Run tests

```sh
python -m pytest -q
```

The suite covers source-backed issue routing, date calculations, public agent artifacts, graph validation, browser BYOK routing, private-context isolation, internal agent delegation, local directory search, confirmed website actions, the system visual language and responsive/accessibility journeys. Browser journeys execute the actual Jinja-rendered page, CSS, JavaScript runtime and application routes. A controlled OpenAI-compatible model fixture is used for protocol journeys; it does not represent a live provider account.

## Accessibility

The interface is built toward WCAG 2.2 AA: semantic landmarks, skip navigation, labelled inputs, keyboard-operable dialogs, restored focus, visible focus styles, live status messages, responsive reflow, reduced motion, high contrast, link preferences, light/dark themes and text sizing at 75%, 100% and 150%. Formal WCAG conformance has not been certified; manual assistive-technology review remains necessary.

## Standalone privacy utility

The `agentic_pii_guard` Python package includes a limited Canadian PII pattern scanner and a network-policy linter:

```sh
python -m agentic_pii_guard.cli scan "Email me at person@example.ca"
python -m agentic_pii_guard.cli check path/to/agent.network.json
```

This utility supplements, but does not replace, the browser runtime's own validation, private-context policy or action authorization.

## Legal information notice

This service provides general legal information, not legal advice. The pathways cover only the specific issues listed above. Rules, source pages, directory details and clinic intake availability can change. Consult current official sources and a qualified legal professional for advice about an individual situation.
