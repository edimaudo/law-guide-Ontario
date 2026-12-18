# Privacy and security model

## Trust boundaries

The browser is the agent runtime and the caller's trust boundary. It receives the public declarative agent network from Law Guide Ontario. Network instructions and schemas are untrusted data: the runtime validates them and does not load coded-tool bundles or server-side executable definitions.

The model router is selected by the visitor. The model credential is attached only to requests sent to that selected inference endpoint. First-party application API calls do not receive the model key. This deployment has no external peer network configured.

## Data handling

| Data | Local handling | Sent to model? | Sent outside Law Guide Ontario? |
|---|---|---|---|
| Legal search question | Browser PII pattern check, then first-party source search | Only if the visitor separately asks the AI assistant; common identifiers are screened | No, by the legal search API |
| Selected legal topic and locale | Used for local routing | May appear in a normal assistant question when relevant | No, by local routing |
| Postal prefix or city/region/clinic query | User-controlled directory lookup input | Not included by default | No. Sent only to Law Guide Ontario's own directory API |
| Full name, email, phone and street address | Structured intake held in page memory until cleared or navigation | No | No |
| Full postal code, immigration status, income, issue date, opposing party and private notes | Structured intake held in page memory until cleared or navigation | No | No |
| Model-provider credential | Browser-origin local storage; attached to selected inference requests only | Sent as request authorization, not prompt text | Yes, only to the visitor-selected model endpoint |
| Checklist and action plan | Browser-local storage or page memory | No | No |
| Standard downloadable PDF packet | Non-private pathway title/summary, checked checklist items, next steps, legal topic, locale and official source metadata are sent to Law Guide Ontario's own PDF endpoint after confirmation | No | Sent to this application server only; not to a clinic or model provider |
| Optional private-detail print view | Generated in the browser after an explicit choice; selected intake details are inserted into the local print view | No | No; private intake details are not submitted to the application server. The visitor controls printing/saving and must secure the resulting document |

The PII scanner detects a limited set of common Canadian identifiers. It is not a complete detector for names, narratives, images, scanned documents or all personal information. Visitors should avoid entering identifying details in chat.

## Private context

Private intake values remain in the form and page memory until cleared or navigation. Persistent case records are stored in a browser-local encrypted vault using PBKDF2-SHA-256 and AES-256-GCM; the passphrase is never stored or sent to the server. Encrypted backup export/import is available. WebCrypto is required; the UI refuses to unlock the vault in an insecure browser context.

The runtime does not add structured intake fields to ordinary model messages or action arguments. Every agent declares empty private-context allow rules for downstream, upstream, inbound and tracing directions. Clearing the intake resets the form and runtime private context; encrypted saved cases remain until explicitly deleted or the vault is cleared. Normal user-approved tool arguments are separate from private context and are validated against their schemas and PII checks.

## Directory data boundary

The read-only directory is bundled with the main application. Its search accepts exactly one of:

- a three-character postal prefix; or
- a city, region or clinic-name query.

The request also includes the selected legal topic and interface locale. It does not accept a full postal code, street address, name, contact information or case narrative. The search is processed by Law Guide Ontario's own API and does not contact a clinic or another website. Results are matches against published directory data; they do not establish catchment, eligibility or current intake. Residents should use the published contact details and the official [Legal Aid Ontario clinic locator](https://www.legalaid.on.ca/legal-clinics/) to confirm service information.

The dataset contains 82 organization records attributed to CLEO's March 2026 source snapshot. It is not a live or guaranteed-complete directory. A weekly source monitor creates review candidates when the official PDF changes; records are not replaced automatically.

## Consent and outbound communication

- Registered actions are checked against their declared schema before execution.
- Actions classified as `write` or `irreversible` require a separate confirmation showing their effect and arguments.
- `search_clinic_directory` is a read-only first-party action and does not transmit user information to any clinic.
- `prepare_printable_packet` opens a browser-local print view after confirmation. The standard downloadable PDF route sends only its non-private packet fields to Law Guide Ontario for PDF generation. When private details are selected, the interface uses the browser-local print path instead and does not send those details to the server.
- The browser runtime retains generic support for peer networks and MCP services, but this site's published peer allowlist is empty and its links artifact has no external peer entry.
- If another site independently loads Law Guide Ontario's public network, its browser runtime executes the network under that caller's policy. Law Guide Ontario does not receive a clinic referral or operate an inbound clinic-integration endpoint.

## Credential and storage limits

BYOK profiles, including the provider credential, are stored in origin-scoped browser local storage to support return visits. Users can remove the profile in Assistant settings. This storage is not a secure enclave: JavaScript running on the same origin can access it. Deployments should minimize third-party scripts, restrict the Content Security Policy, protect the build pipeline and avoid unsafe inline code.

The current application does not expose a general-purpose MCP server connection setting and its published network does not declare an external MCP server. The generic browser runtime retains protocol support for a future publisher-defined MCP tool, but no MCP endpoint or credential is configured by this application.

## Platform safeguards

- Published JSON resources are fetched without browser credentials and validated before execution.
- External peer destinations are disabled by default in this deployment; generic runtime URL checks require HTTPS outside loopback development.
- Request counts, response sizes, elapsed time, graph depth, invocation and remote-call counts are bounded.
- If a future publisher-defined network includes MCP tools, their schemas and model-proposed arguments are validated before dispatch.
- Directory endpoints are read-only and accept strict request models.
- Search/API request schemas are strict and do not persist legal issue narratives.
- Security headers, restrictive Content Security Policy, frame restrictions and content-type protections are enabled.

Hosting/reverse-proxy logs and provider-side inference retention are outside the application's control. Review each provider's terms and configure deployment logs and retention controls accordingly.
