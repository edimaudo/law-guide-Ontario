# Validation results

**Validation date:** 17 December 2026

## Automated checks

The final full test run completed with **116 passed** in 28.84 seconds. Historical counts from the earlier non-agent release are obsolete.

Validation commands:

```sh
python -m pytest -q
python -m compileall -q law_guide clinic_finder agentic_pii_guard scripts tests
python -m pip wheel . --no-deps --no-build-isolation -w /mnt/data/work/wheels
```

The JavaScript runtime and application bundles are parsed and executed by Chromium as part of the browser suite. The test suite includes:

- Bilingual, search-led issue routing and source-backed pathways across 17 supported issue types in housing, employment, family, income assistance and consumer issues; small-claims deadline arithmetic and bilingual route coverage.
- Date-calculation boundary tests and explicit disclaimers about preliminary estimates.
- Main and peer manifest/network/link publication, CORS headers, resolved JSON artifact shape and Neuro SAN-style structural validation.
- Duplicate-agent, missing-reference, unsafe executable-definition, schema and private-context leakage rejection.
- Clinic MCP initialize, initialized notification, tool discovery and call, invalid tool and invalid argument behaviour; postal-prefix and province-wide city/clinic-name search endpoints with exact three-field consent.
- Browser-executed three-agent internal delegation and a user-confirmed local write action.
- Browser BYOK credential routing, peer-origin consent, exact peer network resolution, MCP tool invocation, Streamable HTTP session-ID propagation and private-context non-disclosure. A Chromium peer journey covers a cross-origin final network-definition URL and verifies the final origin is used for peer execution.
- Peer-contact decline: zero peer requests after decline, a visible rejection and a denial event in the execution log.
- Redirected peer network definition: success path follows the returned final artifact URL into peer execution; fetch/CORS failure path stops before the redirected network is accepted. Validation also confirms loopback HTTP peer origins are accepted only during loopback HTTP development and rejected from HTTPS origins.
- Irreversible action confirmation, sanitized PDF packet generation, consent-gated referral payload validation, unconfigured-gateway fail-closed behaviour and no referral claim without a receiving-service receipt; encrypted-vault secure-context fallback.
- Accessibility source checks and browser journeys for language, navigation, dialogs, keyboard focus, 320–1440 CSS-pixel reflow and display preferences.

The browser tests use the actual page template, styles and JavaScript runtime in Chromium. They bridge application API calls to actual FastAPI test clients because this environment does not reliably permit Chromium navigation to loopback service URLs. The redirect test bridge fetches a CDN fixture using native browser Fetch and supplies the final response URL; it emulates the redirect outcome because Chromium's automatic follow-up request after a fulfilled 302 cannot be intercepted in this harness. It also injects the Fetch rejection expected when a redirect target fails CORS. Playwright `route.fulfill` bypasses Chromium's actual CORS enforcement, so public-origin browser testing is still required to validate real redirect and CORS behavior.

## Two-service HTTP acceptance

Both services were started independently and checked over local HTTP sockets. The live smoke run returned HTTP 200 for both health endpoints; HTTP 200 for the main and peer manifests, network definitions and links artifact; HTTP 200 for province-wide city search; HTTP 200 with a valid `%PDF-` signature for the PDF endpoint; and an explicit unconfigured status for referral readiness; CORS headers on each public JSON artifact; MCP preflight for the exact configured caller origin; rejection of an unrelated loopback origin; MCP initialization, initialized notification, tool listing and a directory-search call. The smoke test ran with the loopback-origin regex unset, proving that the production default is explicit origin allowlisting. This proves local service startup and route behaviour; it does not prove public HTTPS deployment, public DNS, provider CORS or CDN behaviour.

## Browser agent security checks

The browser integration tests verify that:

- the model-provider credential is attached to the selected inference endpoint;
- the peer receives no inference authorization header;
- MCP session identifiers returned during initialization are attached to subsequent notifications and tool calls;
- private intake fields do not appear in model request bodies, peer requests or execution logs;
- the peer receives only the explicitly approved search arguments;
- refusing peer contact prevents the manifest fetch;
- `write` and `irreversible` actions are not executed before confirmation;
- a local printable packet is not transmitted to a clinic;
- the runtime reports unknown write outcomes without retrying them.

The test router is a controlled OpenAI-compatible fixture. It validates runtime protocol behaviour but is not a live production credential test for OpenAI, OpenRouter, Otari or Ollama.

## Package and artifact validation

The Python wheel must include both FastAPI packages, all legal and clinic data, the JSON network artifacts, Jinja2 templates, styles and browser scripts. The source archive additionally includes the weekly CLEO source-check workflow, encrypted case-vault UI, referral gateway configuration contract and tests. The final source archive is separately checked using `unzip -t`.

## Accessibility acceptance

Automated checks cover semantics, labels, key contrast pairs, visible focus, dialog keyboard behaviour, status announcements, text scaling, themes, forced-colour fallback and responsive reflow. This is not a formal WCAG 2.2 AA audit. Manual keyboard, screen-reader, 200%/400% zoom, text-spacing and mobile assistive-technology testing remains required.

## Release gates and limitations

- Deploy the main application and clinic peer on HTTPS, set `CLINIC_FINDER_URL`, and restrict `CLINIC_ALLOWED_ORIGINS` to the public caller origin.
- Run browser-origin consent, peer fetch, CORS and MCP checks against the production domains.
- Test each advertised inference provider with its real endpoint, model, credential, CORS policy and streaming/tool-call support.
- Peer manifest and network-definition fetches follow normal browser redirects, with CORS enforced by the browser and the final definition URL used as the base for relative capabilities. First-party artifacts reject cross-origin redirects; MCP and credential/token requests reject all redirects. User-managed clinic peer-link overrides still require origin-specific consent; MCP credentials can be listed and removed in settings.
- The current clinic dataset contains 82 organization records from the CLEO March 2026 source snapshot. City/clinic-name search and postal-prefix search are available. A weekly source monitor prepares review candidates when the official PDF changes; it does not auto-publish. Catchment and intake must be confirmed with each clinic.
- The secure referral gateway adapter is implemented but remains disabled until a real receiving-clinic HTTPS endpoint, bearer credential and approved recipient allowlist are configured. The current deployment does not submit referrals. The `prepare_printable_packet` agent action remains a local document action.
- The legal guides and deadline wording have not received legal-professional approval.
- The PII scanner is a limited pattern detector, not a comprehensive privacy guarantee.
- Manual accessibility review remains outstanding; no certification is claimed.
