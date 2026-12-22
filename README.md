# Law Guide Ontario

Law Guide Ontario is a bilingual (English and French) legal-information application for people dealing with selected legal problems in Ontario. It helps visitors find plain-language information, follow issue-specific steps, identify official sources, locate community legal clinics and prepare an information summary.

The application provides general information, not legal advice. Its guides cover selected issues and are not a complete statement of Ontario or Canadian law.

## Key features

- **Legal search:** Plain-language search with issue triage and links to official legislation, court, tribunal and government sources.
- **Guided pathways:** 17 supported issue types across housing, employment, family, income assistance and consumer matters. Each pathway provides relevant information, next steps, document guidance and source links.
- **Optional AI assistant:** A browser-based assistant that can use a visitor-configured OpenAI-compatible provider. Supported profiles include OpenAI, OpenRouter, Otari, Ollama and custom endpoints. The deterministic search and pathway features work without AI configuration.
- **Free legal-help directory:** A read-only directory of 82 organization records from the CLEO March 2026 source snapshot. Search by the first three characters of a postal code or by city, region or clinic name. Results do not confirm catchment, eligibility or current intake.
- **Case workspace:** A local checklist, private intake form and encrypted browser-local case vault. Cases can be saved, restored, deleted, and exported or imported as encrypted backups.
- **Information packets:** Create a PDF from non-private pathway information. An optional private-detail print view is generated in the browser; private intake details are not sent to the application server for that view.
- **Reading preferences:** English/French interface, text sizing, light/dark appearance, high contrast, increased spacing, underlined links and reduced motion.

The legal pathways use official Ontario and Canadian government, court and tribunal sources. Steps to Justice informed interface design only; it is not used as a legal source.

## Architecture

Law Guide Ontario is a single FastAPI application. It uses Jinja2 templates, CSS and browser-native JavaScript. It has no React, Node.js or separate frontend build.

| Layer | Implementation |
|---|---|
| Web application | FastAPI, Pydantic request models and Uvicorn |
| Pages and presentation | Jinja2, CSS and vanilla JavaScript |
| Legal content | JSON source catalogues, topic resources and guided-pathway mappings |
| Clinic directory | JSON data bundled with the application; read-only first-party API |
| AI orchestration | Browser runtime that validates and executes the published agent network; inference requests go directly to the visitor's selected provider |
| Case privacy | Browser-local storage with PBKDF2-SHA-256 key derivation and AES-256-GCM encryption |
| Deployment | Vercel configuration in `vercel.json` |

### Main interfaces

- `GET /` — application interface
- `GET /agent-manifest.json` — public agent manifest
- `GET /links.json` — published network links
- `GET /agents/ontario_justice.network.json` — resolved agent network
- `POST /api/search` — source-backed legal search
- `POST /api/pathway` — retrieve a supported guided pathway
- `POST /api/date-check` — preliminary N12 date calculation
- `POST /api/clinic-directory/lookup` and `POST /api/clinic-directory/search` — read-only directory search
- `POST /api/packet.pdf` — generate a PDF from non-private packet content
- `GET /api/health` — service and coverage status
- `GET /accessibility` — accessibility target metadata

The browser runtime handles agent routing, model-provider requests, network validation and action authorization. FastAPI provides the application, public agent artifacts and deterministic first-party capabilities. No external agent peer, MCP endpoint or clinic system is connected by default.

## Setup

Requirements: Python 3.11 or later.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

On Windows PowerShell, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

No server-side API key or external service credential is required to run the core application. The `.env.example` file documents the optional `HOST` and `PORT` overrides.

## Run locally

```bash
python scripts/run_local.py
```

Open `http://127.0.0.1:8000`.

To change the bind address or port, set `HOST` or `PORT` before starting the app. For Vercel, deploy from the project root using the included `vercel.json` configuration.

## Run tests

Install the browser used by the end-to-end tests:

```bash
python -m playwright install chromium
```

Run the complete suite:

```bash
python -m pytest -q
```

Run service, API, security and non-browser tests only:

```bash
python -m pytest -q -m "not browser"
```

Run browser journeys only:

```bash
python -m pytest -q -m browser
```

Browser journeys exercise the rendered page, JavaScript runtime and FastAPI routes. Model-provider protocol tests use a controlled test endpoint; they do not verify a visitor's live provider account or credentials.

## Accessibility

The interface targets WCAG 2.2 AA. It includes semantic page landmarks, skip navigation, labelled controls, keyboard-operable dialogs, focus management, visible focus indicators, live status messages, responsive layouts, text scaling, contrast and reading preferences, and reduced-motion support.

Automated accessibility and browser regression tests are included. They do not establish formal WCAG conformance. Manual keyboard and assistive-technology review is still required.

## Privacy and security

- The application does not require user accounts or a server-side database for its current features.
- Structured private intake fields remain in the browser and are not added to model messages or clinic-directory requests.
- The case vault is stored in the browser and encrypted with a passphrase-derived key. Cases are available only in the browser profile where they are saved; account-based or cloud sync is not provided. The passphrase is not stored or sent to the server. Keep encrypted backups and the passphrase secure; losing the passphrase means the backup cannot be decrypted.
- Assistant provider profiles and API keys are stored in origin-scoped browser storage and sent only to the provider selected by the visitor. This storage is accessible to JavaScript running on the same site and is not a secure enclave.
- Legal search text is screened for common personal-information patterns before it is sent to the Law Guide Ontario API. This scanner is limited and cannot detect every identifier or sensitive detail. Avoid entering identifying information in searches or AI conversations.
- Directory searches send the selected three-character postal prefix or city/region/clinic query, legal topic and interface language to this application's API. They do not contact a clinic.
- The standard PDF endpoint receives non-private packet fields only. When private details are selected, the browser generates the print view without submitting those details to the server.
- Security headers, a restrictive Content Security Policy, strict request models and bounded agent execution are enabled.

Provider-side retention and hosting or reverse-proxy logs are outside the application's control. Review the selected provider's privacy terms before configuring the assistant.

## Directory maintenance

The directory is bundled with the application and is not a live clinic feed. A weekly GitHub Actions workflow checks the official CLEO directory PDF. When the source changes, it creates a review pull request with the new source files; it does not replace the live records. A maintainer must review and update the normalized directory data. Use the official [Legal Aid Ontario clinic locator](https://www.legalaid.on.ca/legal-clinics/) to confirm catchment and current service information.

## Standalone privacy utility

The `agentic_pii_guard` package provides a limited Canadian personal-information pattern scanner and an agent-network policy linter:

```bash
python -m agentic_pii_guard.cli scan "Email me at person@example.ca"
python -m agentic_pii_guard.cli check path/to/agent.network.json
```
