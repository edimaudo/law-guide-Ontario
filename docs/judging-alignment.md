# Product and judging alignment — Law Guide Ontario

## Product and runtime implementation

Law Guide Ontario provides a browser-executed multi-agent network aligned with the core Worldwide Agentic Web MVP Profile 0.3 model. The published network contains a triage front agent, a grounded Ontario legal researcher and an intake/packet agent. The browser runtime validates the published artifacts, performs internal delegation, routes inference through the visitor's selected provider, enforces execution budgets and records a redacted execution trace.

The app exposes legal search, guided pathways, preliminary date estimates, checklist updates, printable packets and a read-only clinic directory as first-party website actions. The directory is bundled in the main application. There is no second clinic application, clinic peer network, clinic MCP service or referral workflow.

The source search, guided pathways, date estimates and local action workspace remain deterministic. They continue to work when AI inference is not configured. The model is not treated as an authoritative legal source; legal claims must be grounded in results returned by the source-backed site actions.

## User experience

The interface is a responsive, bilingual, search-led legal-information site for people without legal training. The first screen uses one concise headline and one direct search entry point, following the requested Steps to Justice UI/UX reference. Steps to Justice is not a legal source. Residents can also choose from five consistent legal-topic categories. The free-legal-help directory is a separate section outside the topic grid; it is not presented as a sixth legal topic. The page then shows the matching pathway. The interface uses an Apple Human Interface Guidelines-informed system: platform typography, semantic colours, quiet materials, consistent controls and progressive disclosure. Supporting tools and legal sources remain behind disclosures. Assistant configuration is optional, and runtime diagnostics are hidden from the default resident-facing experience.

Accessibility features include semantic landmarks, skip navigation, associated labels, keyboard-operable dialogs, visible focus, focus restoration, live status messages, text scaling, light/dark modes, high contrast, increased spacing, underlined links, reduced motion and responsive layouts. Automated checks are regression evidence, not certification; manual accessibility review remains required.

## Demonstration journeys

1. Search for an N12 landlord-use scenario in English and French and view source-backed guidance.
2. Configure a BYOK router and run the browser-hosted triage agent; inspect delegation to the internal researcher and intake/packet agent.
3. Confirm the model key is sent only to the selected inference endpoint.
4. Search the bundled legal-clinic directory by postal prefix or city. Review the exact fields sent to Law Guide Ontario's own API and confirm that no clinic is contacted.
5. Inspect the execution log and confirm that tool calls and action results appear without credentials or private intake values.
6. Ask the intake agent to update the local action checklist. Confirm the `write` action waits for explicit approval.
7. Ask for a printable legal information packet. Confirm the `irreversible` local print action waits for approval and excludes private intake by default.
8. Exercise execution budgets, invalid-network rejection, bilingual search, keyboard interaction and responsive reflow.

## Product boundaries

The application provides general legal information, not legal advice. It does not decide whether a notice is valid, determine clinic eligibility or submit documents or referrals to a clinic. The built-in directory contains 82 records from the CLEO March 2026 source snapshot. Directory matches do not prove catchment, eligibility, language availability or current intake.

The public agent network is discoverable by compatible agentic websites. Optional peer-composition support remains in the generic browser runtime, but the current deployment has no external peer link and no peer origin in its allowlist. The MVP does not require a clinic integration.

Public HTTPS deployment, live inference-provider interoperability, legal-professional review and manual accessibility review remain release considerations. See `docs/spec-conformance.md` for the implementation profile and boundaries.
