# Worldwide Agentic Web MVP Profile 0.3 alignment

**Profile reference:** [Worldwide Agentic Web MVP specification](https://github.com/cognizant-ai-labs/agentic-web/blob/main/docs/worldwide_agentic_web_mvp_spec.md)  
**Network data model:** [Neuro SAN Agent Network HOCON reference](https://github.com/cognizant-ai-lab/neuro-san/blob/main/docs/agent_hocon_reference.md)

Law Guide Ontario publishes one resolved agent network and runs its graph in the visitor's browser. The application includes first-party deterministic actions for legal research, issue pathways, dates, checklist updates, packet preparation and read-only directory search. It does not publish or depend on an external clinic peer.

## Conformance matrix

| MVP capability | Implementation | Boundary |
|---|---|---|
| Resolved declarative agent network | `law_guide/data/agents/ontario_justice.network.json`; triage front agent, legal researcher and intake/packet agent | JSON data graph; no unresolved includes, environment substitutions, local paths or publisher-supplied executable bundles |
| Public agent manifest | `/agent-manifest.json` | Publishes network name, front agent, resolved network URL, visitor BYOK router mode and peer policy |
| Public network links | `/links.json` | Publishes the current network-link map. No external peer links are configured by default |
| Browser execution | `law_guide/static/js/agent-runtime.js` | Validates JSON, delegates between internal agents, streams inference and dispatches validated tools/actions |
| Website interaction | Registered first-party site actions backed by `/api/*` routes | Includes search, guided pathway retrieval, date calculation, local checklist updates, local packet creation and bundled directory search |
| Optional peer composition | Generic browser-runtime peer support and consent handling remain available for an explicitly configured network | This deployment has an empty peer allowlist and no external peer link. No clinic service is contacted |
| Network validation | Duplicate names, missing agents/tools, invalid front agents, unsupported schemas, private-context policy leaks and executable/server-only definitions are rejected | Supports the portable declarative subset; coded-tool bundles and server-executable definitions are rejected |
| Pluggable inference | Browser-stored OpenAI-compatible streaming profile with OpenAI, OpenRouter, Otari, Ollama and custom profiles | Visitor BYOK; no publisher-funded default inference endpoint. Provider interoperability still depends on the chosen endpoint's CORS and tool-call support |
| BYOK credential boundary | Credential is stored in caller-origin local storage and added only to selected model requests | Not sent to application APIs, directory data, peer requests or execution logs. Same-origin JavaScript remains inside the user's trust boundary |
| Private context (`sly_data`) | Page-memory intake and browser-local PBKDF2-SHA-256 / AES-256-GCM encrypted case vault | Every network agent denies private-context flow in all directions. Structured intake is not included in model messages or directory requests |
| Registered site actions | Local actions declare input schema, effect and handler. Write and irreversible actions require confirmation | Directory search is read-only. Checklist updates are page-local. Packet print/export is confirmed and local or sanitized first-party PDF generation |
| Execution limits | Bounded depth, steps, invocation count, remote calls, HTTP calls, elapsed time, request timeout and response size | Cycles are checked through active network/agent ancestry; repeated invocation on a separate completed branch is permitted |
| Observable execution | Inspector exposes active network/router and redacted execution events | Credentials, private-intake values and API-key material are not displayed |
| Public artifacts and CORS | Manifest, links and network JSON are public and include permissive read CORS | Deployment must make the main application publicly reachable over HTTPS for third-party callers |

## Published public artifacts

- `GET /agent-manifest.json`
- `GET /links.json`
- `GET /agents/ontario_justice.network.json`

The clinic directory is not a peer agent or separate service. It is included in `law_guide/data/ontario_clinics.json` and searched through first-party endpoints:

- `POST /api/clinic-directory/lookup`
- `POST /api/clinic-directory/search`

These endpoints accept only a three-character postal prefix or a city/region/clinic-name query, plus legal topic and locale. They do not accept contact details, a street address or a case narrative. They do not send data to any clinic.

## Key design decisions

- The browser runtime owns orchestration, inference routing, graph validation, action authorization and execution limits. FastAPI serves the application, JSON artifacts and deterministic first-party capabilities; it does not run the model graph.
- The built-in directory is a normal read-only application resource. It is not represented as an agent peer, MCP service or referral integration.
- `/links.json` has no external peers and `peer_policy.allow_origins` is empty. Generic peer-composition support in the runtime is dormant until a publisher deliberately adds and allowlists an external network.
- The source-backed legal search and guided pathways remain available when inference is not configured or unavailable.
- The `prepare_printable_packet` action creates a user-confirmed local print view. The separate packet endpoint generates a PDF only from sanitized, non-private content. No referral or external submission workflow exists.

## Deployment conditions

Public discovery by another agentic website requires deployment at a publicly reachable HTTPS origin. Browser BYOK also depends on the visitor's selected inference service and its browser CORS/tool-call behavior. These are deployment/provider conditions, not a requirement to connect Law Guide Ontario to a clinic or another peer agent.
