# Product and judging alignment — Law Guide Ontario

## Product and runtime implementation

Law Guide Ontario now includes a browser-executed multi-agent network aligned to the core Worldwide Agentic Web MVP Profile 0.3 model. The published root network has a triage front agent, a grounded Ontario legal researcher and an intake/packet agent. A separate clinic service publishes a peer network and a read-only MCP directory-search tool. The browser runtime validates the published artifacts, performs internal delegation and peer composition, routes inference through the visitor's selected provider, enforces execution budgets, obtains user consent and records a redacted execution trace.

The first-party source search, guided pathways, date estimates and local action workspace remain deterministic. They continue to work when AI inference is not configured. The model is not treated as an authoritative legal source; its legal claims must be grounded in results returned by the source-backed site actions.

## User experience

The interface is a responsive, bilingual, search-led legal-information site for people without legal training. The first screen has one starting point: describe what happened or enter words from a notice. The page then shows the matching pathway. Supporting tools, legal sources, assistant configuration and the Agent Spec Inspector remain behind disclosures. The inspector is a developer/judge tool, not the primary resident journey.

Accessibility features include semantic landmarks, skip navigation, associated labels, keyboard-operable dialogs, visible focus, focus restoration, live status messages, text scaling, light/dark modes, high contrast, increased spacing, underlined links, reduced motion and responsive layouts. Automated tests are regression evidence, not certification; manual accessibility review remains required.

## What a demonstration can verify

1. Search for a colloquial N12 landlord-use scenario in English and French and view source-backed guidance.
2. Configure a BYOK router and run the browser-hosted triage agent; inspect calls to the internal researcher and intake agent.
3. Configure a test or permitted OpenAI-compatible endpoint and confirm the key is sent to that router only.
4. Ask the agent to use the clinic directory. Review the peer origin and purpose, approve, and confirm the exact named peer network and MCP tool load in the caller's browser.
5. Repeat and decline peer contact; confirm no request reaches the peer.
6. Inspect the execution log and confirm that the selected router, peer consent, MCP operation and action receipt appear without credentials or private intake values.
7. Ask the intake agent to update the local action checklist. Confirm the `write` action waits for explicit approval.
8. Ask for a printable legal information packet. Confirm the `irreversible` local print action waits for approval, excludes private intake by default and sends no clinic referral.
9. Exercise budgets, invalid network rejection, bilingual search, keyboard interaction and responsive reflow.

## Product boundaries

The application does not determine legal rights, provide legal advice, decide whether a notice is valid, confirm clinic eligibility or submit a referral. The clinic peer is a read-only directory search, not a referral receiver. Its source snapshot contains 82 listings from March 2026 and must be re-reviewed before public release.

The core browser agent architecture is implemented and tested, including peer artifact redirects using standard Fetch behavior and browser-enforced CORS. The release still requires public HTTPS/CORS deployment checks, live provider interoperability checks, legal-professional review and a manual accessibility audit. See `docs/spec-conformance.md` for the detailed feature matrix and limitations.
