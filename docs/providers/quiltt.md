# Quiltt — Core Concepts and synthetic Sandbox evidence

## P1-02 current Sandbox revalidation — 2026-12-05

Authenticated owned Sandbox, Mock-only Transactions Connector and FinGoal managed
configuration verified; live auth 401/404, version 2026-04-01. Fresh A/B experiment
observed actual FinGoal enrichment on 168 Mock transactions and preserved Profile
isolation/source facts. Refresh remains disabled (403 environment_feature_disabled);
webhook subscriptions are absent. Both owned Profiles/Sessions were cleaned up
and eventual 404/journal removal verified. Current [capability/rights matrix](QUILTT_SANDBOX_MATRIX.md)
and [task report](../implementation/phase-01/reports/P1-02_REPORT.md) supersede
historical configuration-only statements below; rights and real-business coverage
are still unknown. No real/default-profile financial data was used.


Evidence date:2026-12-04. P0-09 bounded synthetic experiment, API2026-04-01.
Authenticated Dashboard SANDBOX, API access and isolated Mock Bank data verified.
Two owned synthetic Profiles were created and purged; existing Profiles untouched.
Provider selection/embedded rights remain unapproved.

## Transactions Refresh403 — resolved diagnosis,2026-12-04

On a fresh owned MOCK Connection, requested API2026-04-01, the endpoint returned
403 with an instruction identifying disabled Environment feature access. The
helper reduced that instruction to the closed reason `environment_feature_disabled`;
no raw message, request ID or credential was logged. The same Connection was
SYNCED before and after; ownership lookup200 and GraphQL read succeeded. An
invalid-token control on that very endpoint/Connection returned401. A second
valid-key request reproduced403 without a preceding balance refresh.

Cause established for this Sandbox: Transactions Refresh is not enabled for the
Environment. This is separate from a bad key or a Connection needing repair.
The [official endpoint documentation](https://www.quiltt.dev/api/transactions#trigger-a-transactions-refresh)
and its linked OpenAPI specify beta enablement through Quiltt Support. Its403
example covers Connection errors but does not exhaust the observed feature gate.
The earlier403 is consistent with this cause; its discarded original body cannot
be recovered, so its exact text is not claimed verified retroactively.

Result: no successful transaction refresh or new-data/freshness proof; local
request/authentication match the documented endpoint. An operator can
request beta enablement for the intended Sandbox, then rerun the diagnostic on a
fresh owned SYNCED Mock Connection. No settings were changed or support message
sent in this diagnosis. Balance-refresh202 does not establish this entitlement;
neither generic403 nor retrying/reconnecting is a substitute for enablement.
Cleanup/purge results and exact commands are in the P0-09 report.

## Demonstrated synthetic results

Source baselinef65408d; exact commands/failures in the
[P0-09 report](../implementation/phase-00/reports/P0-09_REPORT.md). Only synthetic
Quiltt Mock Data, no real institution/customer records, PII or account numbers.
The reserved `.invalid` email used for Connector enrollment is not a real inbox;
preauthenticated flow required no email OTP or bank login credentials.

| P0-09 case | Demonstrated | Limit / remaining evidence |
|---|---|---|
| TEST-001 versions/schema | Response version2026-04-01 checked; official OpenAPI and runtime GraphQL type introspection inspected | Not a provider-selection/commercial approval |
| TEST-002 profile/session/connect | Two synthetic Profiles + two Sessions; only A linked through existing Mock Data Transactions Connector; success callback matched A | B stayed empty; no existing Profile used |
| TEST-002 accounts/balances | One MOCK Connection,2 accounts (DEPOSITORY/INVESTMENT),2 balances;4 unavailable numeric balance fields preserved as null;USD | No business/credit/loan or multi-currency capability inferred |
| TEST-005 transactions |168 POSTED records in7 pages of at most25;24 positive CREDIT,144 negative DEBIT; exact Decimal parsing; stable unique IDs before/after repair | No monetary values logged/summed;706 days between observed dates is sample span, not guaranteed history coverage |
| TEST-005 authorization | B cannot look up A's Account: HTTP200 + account:null + NOT_FOUND at account path; A still reads it | Provider Profile isolation only; not FinCopilot tenant/source-grant enforcement |
| TEST-004 refresh | Balance refresh202 accepted; transactions refresh403. Follow-up on a fresh SYNCED owned Connection identified environment_feature_disabled, invalid token401 | Transactions Refresh beta enablement needed from Quiltt; completion/freshness/new data not demonstrated |
| TEST-004 repair | Simulated ERROR_REPAIRABLE; Connector reconnect success matched A; subsequent SYNCED; same168 transaction identities | No real-provider reconnect guarantee |
| TEST-004 session | B session revoke204, old token401, A unaffected | Tokens not exposed to source/tool output; frontend tenant-scoped token policy still required |
| TEST-004 disconnect | Async disconnect observed DISCONNECTED; provider discriminator also became DISCONNECTED;2 accounts/168 records still readable | Disconnect is not data deletion; importer must not guess removals |
| TEST-004 deletion | Both DELETE204; both GET410 and old Sessions401; later both GET404 at15:21Z | Purge of these Profiles observed, not a guarantee about backups/derived-data retention |
| TEST-003 business/enrichment | Not demonstrated; observed TransactionRemoteData type exposes mock only | No FinGoal result, legal ownership/business account or tax-treatment inference |
| TEST-004 webhook | Signature/replay contract documented below | Actual delivery/signature test not run; no authorized isolated public receiver/subscription secret |
| TEST-006 costs/rights | Unvalidated | No paid signup, production access, contract or embedded/retention/AI rights approval |

### Mapping to accepted P0-08 source da9e59c

| Contract | Evidence / required adaptation |
|---|---|
| ProviderContext/Profile | Environment/configuration, Profile, local tenant/workspace, actor and source grant remain distinct; no email-based matching |
| SourceFacts/Money | Observed sign is debit_negative; preserve pending/posted separately; parse JSON Float tokens as Decimal and validate currency exponent before minor-unit conversion; no sign-driven income/expense classification |
| ProviderBalance | Preserve missing values and source at; observed accounts do not validate liability/limit semantics. Documented negative liability balances/limits require explicit review against nonnegative canonical credit_limit |
| SyncBatch/Page | Relay endCursor continues a bounded listing; it is not an incremental checkpoint. Reported count/sample date span cannot assert complete bank history; absent rows are not tombstones |
| Connection/ErrorCode | ERROR_REPAIRABLE needs reconnect; disconnected provider enum changes to DISCONNECTED;200 GraphQL errors require explicit classification, not transport-success acceptance |
| EnrichmentResult | Do not create category/confidence/insights from Mock names or missing FinGoal configuration |

No accepted contract or adapter runtime was changed. Financial Data Foundation
reconciliation must settle these items under PLAN-01-001 before integration.

## Sources actually read

Requested [Core Concepts](https://www.quiltt.dev/get-started/core-concepts.md)
defines six building blocks: Environment isolates provider data/configuration;
Connector is the embedded onboarding UI; Profile represents an individual;
Connection is an upstream financial-data source; Integration configures a provider;
API Key is backend access to its Environment. SANDBOX uses mock data and permits
50 Profiles; TEST is intended for CI. Their inactivity cleanup differs. These
are provider settings, not local tenant/workspace/access-grant semantics.

Initial access work needed Authentication and Profiles:

- [Authentication](https://www.quiltt.dev/authentication): backend API secret
  authorizes Environment operations; Profile Session tokens scope GraphQL and
  Connector access. Secrets must stay server-side. Profile-scoped does not mean
  restricted to one of FinCopilot's financial sources/workspaces.
- [Profiles](https://www.quiltt.dev/api/profiles): profile CRUD and asynchronous
  deletion semantics; deletion and completed purge are distinct. Initially
  documentation-only; the synthetic lifecycle observations are now listed above.

Synthetic experiment additionally read [API/versioning](https://www.quiltt.dev/api),
its linked [OpenAPI schema](https://api.quiltt.io/latest/rest.yaml),
[Session issuance](https://www.quiltt.dev/authentication/issuing-session-tokens),
[Connections](https://www.quiltt.dev/api/connections),
[Accounts](https://www.quiltt.dev/api/accounts),
[Balances](https://www.quiltt.dev/api/balances),
[Transactions](https://www.quiltt.dev/api/transactions),
[pagination](https://www.quiltt.dev/api/graphql/pagination),
[GraphQL reference](https://www.quiltt.dev/api-reference/graphql),
[Connector overview](https://www.quiltt.dev/connector),
[Connector tutorial](https://www.quiltt.dev/get-started/tutorials/connectors),
[Connector JavaScript API](https://www.quiltt.dev/connector/javascript) and
[Webhooks](https://www.quiltt.dev/webhooks). The latter specifies HMAC-SHA256 over
version1 + timestamp + raw body, Base64 signature and a five-minute UTC window.
These documented requirements were not mistaken for tested delivery or replay
protection. No new webhook subscription or public endpoint was provisioned.

The supplied https://www.quiltt.dev/llms.txt index could not be fetched: ordinary
HTTP reads failed and the browser reported a blocked resource. It was not
bypassed, mirrored or claimed read. Additional pages were selected through actual
Core Concepts/Profile navigation links; no full-doc crawl or speculative fetch.

## Earlier access-only checkpoint (history)

https://sandbox.quiltthub.com/ opened /login and an embedded Quiltt Hub Connector
displaying a welcome to its demo. No Get Started/terms action, user data entry or
profile creation was submitted. This public demo has not provided a developer
Environment or API key for FinCopilot.

The official Dashboard from Core Concepts initially redirected to /login.
After the maintainer signed in in the in-app browser, its Environment showed
Sandbox mode, Profiles1/50, Quiltt Mock Data enabled and Request Production Access.
An existing concealed server API key has API version2026-04-01. No key was
created/rotated, production access requested or Account Numbers Connector enabled.
The brief existing-key reveal was followed by hiding it; plaintext was never
emitted to tool output, chat or disk. An initial page-scope WebCrypto attempt was
unavailable. On the maintainer's explicit autonomous-import request, standard
WebCrypto in the automation runtime encrypted the visible DOM text using a local
one-use public key; only ciphertext crossed tool output. Local decryption,
successful authentication and current-user Windows DPAPI storage followed.
No ready Quiltt plugin was found in the available directory. A narrow vault
lookup did not complete in the bounded window; no credential was obtained and
an empty vault is not inferred.

The read-only auth probe returned401 for an invalid token, then404 for the actual
Sandbox key on the same fresh random absent Profile. Reloading the DPAPI secret
with `--use-local` independently repeated that pair at2026-12-04T15:04Z. No existing
Profiles were listed, resources created or financial data read. An initial run
using urllib's default client identity got403 on the negative control and did not
send the key; an explicit truthful FinCopilot User-Agent resolved that response.
This demonstrates authentication, not mock connectivity, permissions isolation,
financial fields or lifecycle behavior. Connector
ID is additionally needed only if the requested experiment includes its UI.
Do not supply production Plaid/Quiltt secrets or bank logins. See the
[access runbook](../development/QUILTT_SANDBOX.md).

## Financial/security contracts to reconcile later

Environment/provider configuration, Profile, local tenant, financial workspace,
source permission, legal ownership and consent are separate identities. A key
or upstream connection cannot establish FinCopilot membership or authorization.
Never provide a Profile-wide token to a client entitled only to a subset of its
sources. No default tenant, admin bypass, profile-email matching or financial
attribution-to-access shortcut follows from these docs.

Quiltt sandbox scope is determined by the selected Environment/key; a familiar
API hostname alone is insufficient proof of sandbox. Verify the actual mode
before any profile/data request. The demonstrated Mock experiment above does not
validate real-provider business coverage, local source grants, FinGoal enrichment,
webhook delivery, prices or contractual rights. These remain open for P0-09 review.
