# Worldwide Agentic Web MVP Profile 0.3 alignment

**Profile reference:** [Worldwide Agentic Web MVP specification](https://github.com/cognizant-ai-labs/agentic-web/blob/main/docs/worldwide_agentic_web_mvp_spec.md)  
**Network data model:** [Neuro SAN Agent Network HOCON reference](https://github.com/cognizant-ai-lab/neuro-san/blob/main/docs/agent_hocon_reference.md)  
**Implementation status:** Browser runtime and published network artifacts are implemented. The limitations below remain explicit release conditions; this document does not claim third-party certification.

## Conformance matrix

| MVP requirement | Implementation | Status / boundary |
|---|---|---|
| Resolved declarative agent network | `law_guide/data/agents/ontario_justice.network.json`; first agent is `triage_front_man`; distinct research and intake agents; JSON-compatible parameter schemas | Implemented. No unresolved includes, environment substitutions or publisher-local paths in the published network. |
| Public agent manifest | `/agent-manifest.json` with network name, front agent, resolved network URL, router mode and peer policy | Implemented. Manifest is dynamically generated so the peer origin reflects `CLINIC_FINDER_URL`. |
| Public peer links | `/links.json` maps `clinic_directory` to the published `clinic_finder` network | Implemented. Caller-owned changes are not written back to the publisher's file. |
| Browser execution | `law_guide/static/js/agent-runtime.js` parses and validates the published JSON, delegates across internal agents, streams model output and dispatches tools/actions | Implemented in JavaScript on the caller page. Legal information search and the guided pathway remain available when inference is not configured. |
| Network validation | Duplicate names, missing agents/tools, invalid front agents, unsupported input schemas, private-context policy leaks, and executable/server-only definitions are rejected before model use | Implemented for the supported portable profile. It intentionally rejects coded-tool bundles and server-executable definitions. |
| Pluggable inference | Browser-stored provider profile with OpenAI-compatible streaming requests; provider presets for OpenAI, OpenRouter, Ollama and custom; Otari profile requires an operator-supplied compatible endpoint | BYOK implemented. There is no publisher-funded default inference endpoint. Provider interoperability was tested with a controlled OpenAI-compatible test router, not live accounts for each provider. |
| BYOK credential boundary | Credential is stored in caller-origin local storage and added only to selected model requests; peer and MCP requests use `credentials: omit` and do not inherit the model key | Implemented and exercised in a browser integration test. Same-origin JavaScript remains inside the user's trust boundary; local storage is not protection against compromised same-origin scripts. |
| Peer-network resolution | Terminal URL segment identifies the exact network; manifest is fetched from parent path; manifest match is exact; resolved network is fetched and validated; peer agents execute in the caller runtime | Implemented and tested against the separate clinic peer. |
| Peer-origin consent | User sees peer origin and purpose before a manifest fetch; approval is session-scoped; denied contact stops before any peer request | Implemented and tested for approval and denial. The site manifest also restricts allowed peer origins. |
| Redirect policy | Peer manifest/network artifacts use normal browser Fetch redirect handling; browser CORS checks every cross-origin response. The final network-definition URL becomes the base for relative capabilities. First-party artifacts stay same-origin; MCP POST and credential/token requests reject redirects. | Implemented and covered by a Chromium peer-execution journey using a cross-origin final artifact response. The test bridge emulates the browser's final `Response.url` because Playwright's route bridge cannot intercept Chromium's automatic follow-up request after a fulfilled 302. It also exercises the Fetch-failure path, but `route.fulfill` bypasses Chromium's CORS enforcement; live public-origin CORS validation remains outstanding. |
| Private context (`sly_data`) | Intake fields remain in page memory until cleared or navigation. Persistent cases use a browser-local PBKDF2-SHA-256 / AES-256-GCM encrypted vault with a user passphrase and encrypted backup export/import; no plaintext intake is autosubmitted to the server. Intake fields are not appended to model messages; each network agent declares empty allow rules in all four directions; outbound peer context is filtered through the caller agent's explicit `to_downstream` rule | Deny-by-default implemented and tested for the current network. No personal intake field is forwarded to the clinic peer. The in-memory form is cleared when the user clears intake or leaves the page; encrypted saved cases remain until explicitly deleted. |
| MCP baseline | Clinic peer publishes a read-only JSON-RPC MCP endpoint with `initialize`, `tools/list`, and `tools/call`; tool schemas are checked before use | Implemented. The runtime also retains and re-sends `Mcp-Session-Id` for stateful Streamable HTTP servers and clears an expired session on HTTP 404 without retrying a tool call. The clinic tool itself is read-only and stateless. |
| MCP consent and credentials | User approves a third-party MCP origin before discovery; credentials are endpoint-scoped and separate from model-provider credentials; optional authorization-code PKCE flow is supported | Implemented for the supported browser-mediated flow. Provider/service-specific OAuth registration and production identity-provider interoperability still require deployment configuration and live testing. |
| MCP session transport | Streamable HTTP session identifiers returned by an MCP server are retained per endpoint and sent on subsequent notifications and tool requests | Implemented and browser-tested with a stateful session fixture. Servers that do not issue a session identifier remain usable as stateless MCP endpoints. |
| Registered site actions | Local actions declare input schema, effect and handler. Arguments are schema-validated. `write` and `irreversible` actions require user confirmation before dispatch. | Implemented. `update_intake_checklist` writes only to the page-local workspace. `prepare_printable_packet` opens a browser-local print view after confirmation. The separate user-facing packet control creates a sanitized PDF by calling `/api/packet.pdf`; a separate explicit option can create a browser-local print view containing private intake details. The referral form is a distinct user action, not an agent site action. |
| Write outcomes | Read failures and non-read action failures are distinguished; uncertain non-read outcomes are logged as unknown and are not retried automatically | Implemented for runtime-dispatched site/MCP actions. The agent network currently has no remote write action. The separate referral gateway API requires its own explicit consent and a configured recipient. |
| Execution limits | Bounded agent depth, steps, invocation count, remote calls, HTTP calls, per-network elapsed time, global elapsed time, request timeout and response size | Implemented with runtime ceilings. Cycles are checked through active network/agent ancestry; repeated invocation on a separate completed branch is permitted. |
| Observable execution | Inspector exposes active network/router, approved session origins and redacted event log | Implemented. API keys, authorization values and private-context values are not recorded. |
| CORS/public artifacts | Root and clinic manifests, networks and links are readable as public JSON assets with CORS; MCP transport has its own POST/preflight policy | Implemented and tested at route, browser-journey and two-service socket level. Production defaults require the exact caller origin in `CLINIC_ALLOWED_ORIGINS`; loopback regex access is opt-in and used only by the test harness. HTTPS deployment still needs environment-specific validation. |

## Public artifacts

Main site:

- `GET /agent-manifest.json`
- `GET /links.json`
- `GET /agents/ontario_justice.network.json`

Clinic peer:

- `GET /agents/agent-manifest.json`
- `GET /agents/clinic_finder.network.json`
- `POST /agents/mcp`

The network JSON files follow the published Neuro SAN data model. The runtime does not load or execute third-party code bundles. Peer network instructions are treated as untrusted model input and cannot override the caller's local action policy, router or execution limits.

## Key design decisions

- The browser runtime owns orchestration, consent, action authorization, model routing and execution limits. FastAPI serves the site, published artifacts and deterministic first-party capabilities; it does not run the model agent graph.
- The source-backed search and guided pathway are the fallback when a resident has no model profile, the selected router is unavailable, or an agent network fails validation.
- The clinic site is a separate publisher and peer. It exposes a read-only directory lookup; it cannot receive the inference credential or the caller's private intake context.
- The `prepare_printable_packet` action is deliberately named for its actual effect. The app does not claim to transmit a referral unless a configured receiving gateway returns a receipt. The adapter is implemented, but no clinic recipient/API credentials are configured in the current deployment.

## Remaining interoperability and release work

1. Run deployed browser-to-browser-origin tests over HTTPS against the final production origins. This environment uses real browser execution with test-client bridges for application APIs and a separate local HTTP smoke test; it is not a public-host deployment test.
2. Test live BYOK connectivity, model tool-call compatibility, SSE streaming and CORS against each provider the deployment intends to list as supported. The current automated suite uses a controlled OpenAI-compatible endpoint.
3. Run a deployed HTTPS redirect test against the actual peer and artifact-hosting CDN. The browser runtime now follows peer-artifact redirects using normal Fetch behavior and relies on CORS as required by MVP 0.3; the final definition URL is used to resolve relative capabilities. First-party artifacts remain same-origin-only, and MCP/authentication requests reject redirects.
4. If an actual clinic referral is required, configure a real receiving clinic and validate its required fields, consent wording, authentication, secure transport, retention policy and idempotent submission/receipt contract. The outbound adapter and user consent flow are implemented; no recipient is enabled in the current deployment, so no referral is currently submitted.
5. Re-validate the clinic directory extract and clinic availability before public release. Its 82 records come from the March 2026 CLEO source snapshot; postal-prefix matches do not establish catchment, eligibility or current intake.
6. Complete a manual accessibility audit (keyboard, screen reader, zoom/reflow and mobile assistive technologies). Automated checks do not amount to WCAG certification.
7. Obtain legal-professional review of the issue guides and deadline wording. Source checking is not a legal review.

The project therefore implements the browser runtime, network publication, peer composition, BYOK, MCP, private-context boundary, action controls and execution bounds required by the profile's core model. The remaining provider interoperability, public deployment, referral and professional-review limitations must not be represented as completed capabilities.


### User-managed connections

Assistant settings now expose a browser-local override for the published `clinic_directory` peer link. Overrides are validated as HTTPS (or loopback development) links to the exact `/agents/clinic_finder` network path. Adding an origin does not approve contact: the runtime still requests origin-specific consent before loading the peer manifest or network. Users can restore the published link. The MCP settings list stored server URLs and authentication type without exposing tokens, and allow removal of individual credentials. Published peer manifests and network definitions use standard browser Fetch redirect following, as specified by MVP 0.3. The browser enforces CORS on the redirect chain; the runtime validates the final URL and resolves relative capability endpoints from the final network-definition URL. This profile does not require the final definition URL to remain on the manifest origin. The caller still obtains consent for the peer origin before starting the peer fetch. First-party artifacts do not follow cross-origin redirects. MCP POST requests and OAuth/token credential requests continue to reject redirects so authorization material is not forwarded to a different endpoint.


### Directory discovery and referral boundary

The clinic peer now supports a separate city/region/clinic-name search endpoint in addition to postal-prefix search. Each request contains exactly one location value, legal topic and locale; street-address-like queries are rejected. Search results include stable clinic identifiers for referral-recipient matching. A consent-gated referral form and outbound gateway adapter are implemented, but submission is disabled until a receiving clinic provides a secure HTTPS endpoint, bearer credential and explicit recipient allowlist. The adapter requires HTTP 202 plus a receipt ID, does not follow redirects and does not persist the payload.
