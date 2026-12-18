# Implementation status and release boundaries

**Application:** Law Guide Ontario
**Build snapshot:** 18 December 2026

This document records implemented product scope and explicit release boundaries. It is not a test report and does not claim that an external deployment, model provider or legal-professional review has been completed.

## Application structure

Law Guide Ontario is a single FastAPI application. The community legal clinic directory is a first-party, read-only resource bundled with the main application. There is no separate clinic application, external clinic peer, clinic MCP service, referral gateway or outbound clinic intake workflow.

## Resident-facing capabilities

- Bilingual English/French legal information and guided pathways for 17 recognized issue types across five legal topics.
- A search-led home page and five legal-topic choices.
- A separate top-level **Find free legal help** section, outside the legal-topic grid, for the community legal clinic directory.
- A read-only directory containing 82 organization records from the CLEO March 2026 source snapshot, with a weekly source-change review workflow.
- An optional browser-executed agent assistant using visitor-configured BYOK inference. Deterministic legal search and guided pathways remain available without a configured model.
- A private intake workspace and browser-local encrypted case vault with encrypted backup export/import. Structured private intake is not added to model messages or directory requests.
- Local checklist storage, preliminary date calculations and printable information packets.
- Separate packet privacy modes: the standard PDF sends non-private packet fields to Law Guide Ontario for server-side PDF generation; the optional private-detail print view is built in the browser and does not submit those private details to the server. The confirmation copy changes with the selected mode.
- Bilingual branded 404 and 500 pages.
- A bilingual, persistent general-information notice in the main page content that clarifies the site is not a substitute for legal advice and covers selected issues only.
- Display preferences for text size, light/dark appearance, contrast, spacing, link underlining and reduced motion.

## Public application interfaces

- `/agent-manifest.json`, `/links.json` and `/agents/ontario_justice.network.json` publish the declarative agent network.
- `/api/search` and `/api/pathway` provide deterministic, source-backed legal search and guided pathways.
- `/api/date-check` provides preliminary date arithmetic for the supported N12 workflow.
- `/api/clinic-directory/lookup` and `/api/clinic-directory/search` query the bundled read-only directory.
- `/api/packet.pdf` creates the standard sanitized PDF attachment.
- `/accessibility` exposes the machine-readable accessibility target metadata.

## Release boundaries

- A public HTTPS deployment is needed before third-party agentic websites can discover and call the published network.
- Live BYOK interoperability depends on the visitor's selected inference provider, credentials, browser CORS policy and supported streaming/tool-call protocol. No default model provider is funded or configured by the application.
- The directory source monitor creates human-review candidates; it does not auto-publish changed records.
- Legal guides, source mappings, date wording and directory data require ongoing maintenance. The application provides general legal information, not legal advice.
- The product targets WCAG 2.2 AA but does not claim formal certification.
