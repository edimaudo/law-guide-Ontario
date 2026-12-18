# Application build notes

**Build date:** 18 December 2026

## Application structure

Law Guide Ontario is a single FastAPI application. The clinic directory data and search service are part of the main `law_guide` package. There is no `clinic_finder` application, peer manifest, peer network, MCP directory endpoint, cross-origin directory API or referral gateway.

The main public agent artifacts are:

- `/agent-manifest.json`
- `/links.json` (empty external peer map)
- `/agents/ontario_justice.network.json`

The local directory API is available at `/api/clinic-directory/lookup` and `/api/clinic-directory/search`. These endpoints accept only a three-character postal prefix or a city/region/clinic-name query, plus the selected topic and locale. They operate on the bundled read-only dataset and do not send data to clinics.

## Current build contents

- Three internal agents: triage, legal research and intake/packet preparation.
- Browser-executed agent runtime and visitor BYOK settings.
- First-party legal search, guided pathways, deadline tools, action checklist and printable packet.
- Browser-local encrypted case vault and encrypted backup export/import.
- Built-in read-only Ontario community legal clinic directory with 82 source-attributed records.
- Weekly CLEO source-change review workflow; changed data is reviewed before publication.
- Bilingual interface with the Apple HIG-informed system visual language, five uniform topic choices plus a prominent sixth legal-help entry point in the same grid, accessibility preferences, light/dark themes and responsive layout.
- Standalone `agentic_pii_guard` package.

## Current automated suite

The current project suite contains 115 passing tests, including browser user journeys through the actual application template, runtime and FastAPI routes. A controlled OpenAI-compatible endpoint is used for model protocol journeys. It does not stand in for live third-party provider connectivity.

The browser journeys cover first-party directory search, no external directory requests, bilingual navigation, five topic-starter interactions, responsive reflow at a 320-pixel viewport, matching topic-card and legal-help tile sizing, initially hidden directory status feedback (no empty-state bar), the reference-aligned landing-page copy in English and French, display settings, BYOK routing, internal agent delegation, private intake isolation, action confirmation, local printable packet behavior and model response-size limits. Legal-source policy tests ensure Steps to Justice appears only in design/reference documentation and is absent from application code, source catalogues and pathway content. The 17 classified legal issue types resolve to official issue-specific sources where supported; non-N12 issues cannot fall through to the dedicated N12 corpus.

## Package and deployment

The Python package contains the main application, bundled legal and directory JSON data, agent network artifacts, templates, CSS and JavaScript. Runtime dependencies do not include `httpx`; it remains a test dependency for FastAPI's test client.

Vercel deployment is configured by the root `vercel.json`. One Python function serves the application and its first-party endpoints. No clinic URL, clinic CORS allowlist, referral gateway or separate peer deployment is required.

## Release boundaries

- A public HTTPS deployment is required before other websites can access the published network from the public internet.
- Live BYOK interoperability depends on the selected provider's endpoint, browser CORS, streaming and tool-call behavior.
- The 82-record directory is from the CLEO March 2026 source snapshot. The weekly process creates review candidates; it does not auto-publish changes.
- Legal guides and deadline wording have not received legal-professional approval.
- The PII scanner is a limited pattern detector, not a comprehensive privacy guarantee.
- Manual accessibility review remains outstanding; no formal WCAG certification is claimed.

## Legal source architecture update

The resident-facing legal source catalogue now uses official Ontario and federal legislation, court and tribunal materials, and government-agency guidance. The Steps to Justice website is retained only as a UI/UX and information-architecture reference in project documentation; it is not present in application code, legal source data, issue pathways or citations. English and French source mappings are maintained for the 17 recognized issue categories. A non-N12 query cannot receive N12-specific citations.
