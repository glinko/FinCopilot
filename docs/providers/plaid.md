# Plaid — preliminary sandbox evidence

Evidence date:2026-12-04. P0-09 preliminary Plaid-only scope, not provider
selection, full adapter, commercial/white-label approval or production evidence.
See the [task report](../implementation/phase-00/reports/P0-09_REPORT.md).

## Observed development access

The maintainer-specified developer MCP endpoint is https://mcp.plaid.com/mcp.
Its protected-resource metadata advertises mcp:developer and Dashboard OAuth.
After a timed-out callback, a fresh managed Codex login succeeded. Transport-only
inventory returned build_workflow, build_guidance, build_check_acceptance,
build_feedback, dashboard_list_clients and dashboard_get_state. Only metadata
was inspected; no workflow verdict, product entitlement or private Dashboard
state was fetched. The current chat has not hot-loaded those callable tools.

This endpoint differs from the
[documented Dashboard diagnostics MCP](https://plaid.com/docs/resources/mcp/),
which is production-oriented, and the local sandbox MCP in Plaid's coding
toolkit. Do not substitute a production diagnostics endpoint or secret. Developer
OAuth is not a Sandbox API key or evidence that an integration is complete.

## Actual synthetic API probe

HTTPS calls were restricted to sandbox.plaid.com; no production fallback,
redirect, proxy, bank login, account/routing-number endpoint or public webhook.
Version header2020-09-14 was explicitly pinned per the
[API versioning contract](https://plaid.com/docs/api/versioning/).
The probe used First Platypus Bank ins_109508, an explicitly
[sandbox-only institution](https://plaid.com/docs/sandbox/institutions/).
This synthetic institution ID is public test configuration, not a customer ID.

Successful run at14:17:56 UTC:

| Observation | Actual evidence | Limit |
|---|---|---|
| Authenticated sandbox access | Institution lookup, public-token create/exchange succeeded | Does not establish production rights |
| Multiple accounts and balances |14 accounts; balances parsed with Decimal/integer,18 missing balance fields retained as unknown | No available-balance substitution or cross-currency aggregation; no live balance refresh demonstrated |
| Incremental API | /transactions/sync returned16 additions in one complete current page set,0 modifications/removals | has_more:false is not proof of complete historical coverage; sign/revision/pending behavior still needs mapping |
| Disposal | Own Item removed; subsequent accounts read returned ITEM_NOT_FOUND | Not a general retention/derived-data/backup deletion guarantee |

An earlier run read14 accounts and48 additions, then successfully removed its
Item, but the verifier expected only INVALID_ACCESS_TOKEN and reported failure
for the post-removal response. The corrected run explicitly observed
[ITEM_NOT_FOUND](https://plaid.com/docs/errors/item/#item_not_found), a documented
removed-Item outcome. No response assertion was skipped. The differing observed
transaction counts demonstrate why an initial response cannot establish coverage.

The [sandbox API](https://plaid.com/docs/api/sandbox/) supports synthetic token
creation; [Item lifecycle](https://plaid.com/docs/api/items/) defines removal.
[Transaction sync](https://plaid.com/docs/api/products/transactions/) requires
restart of the whole pagination update from its original cursor after a mutation;
the probe bounds pages/retries and tests discard of partial updates. It does not
persist cursors, normalize source facts, implement ingestion or demonstrate
real-provider exactly-once behavior. No real financial data was accessed.

## Unverified capabilities and obligations

| Topic | Current state / next evidence |
|---|---|
| Business accounts / multiple businesses | Unknown; default synthetic account types do not prove business coverage or legal ownership |
| Account/workspace/customer mapping | Must use reviewed tenant/config/provider namespaces and independent source consent; upstream Item identity grants no local access |
| Amount sign, dates, pending→posted, corrections/removals, duplicate sources | Not validated against P0-08 contracts; preserve original source facts and exact currency/exponent/rounding |
| Freshness/history/refresh/reconnect | Initial page set observed only; no real coverage/refresh/reconnect claim |
| Webhook signatures and revocation races | Not run; requires an isolated receiver and documented key/replay lifecycle, not a public callback added during this probe |
| Enrichment/merchant confidence/tax | Unknown; no separate Enrich call, confidence score or deductibility inference |
| Pricing/retention/deletion/derived data/AI sharing | No commercial quote or legal rights validated; sandbox behavior cannot approve them |
| White-label/embedded/customer separation | Unknown; requires contractual confirmation and separate reviewed integration design (WL-22) |
| Quiltt / FinGoal comparison | Outside this bounded Plaid run; no credentials or provider observations inferred |

Full P0-09 readiness still requires accepted P0-08 and its interface verification,
comparison/cost evidence and all mandatory lifecycle/security checks. ADR-013 is
reserved; no new provider-selection decision is created or accepted here.

## Phase02 follow-up — 2026-12-08

The maintainer assigned [P2-25 Plaid Sandbox integration](../implementation/phase-02/P2-25_PLAID_SANDBOX_INTEGRATION.md).
The earlier narrow probe remains historical; it does not establish current key
validity, full application integration or a working Quiltt route. New execution
must cover direct and Quiltt paths independently, test supplied-key compatibility
through Quiltt rather than assume it, and apply QMF-01–18 lifecycle/data checks.
No new API calls or credential validation occurred in this planning amendment.

## Current P2-25 capability checkpoint — 2026-12-12 America/New_York

Current frozen aa22f47 uses the existing CurrentUser DPAPI supplied Sandbox pair
in memory. Its direct disposable run passes:14 synthetic accounts,48 additions, exact numeric
parsing,18 unknown balance fields, owned removal and subsequent ITEM_NOT_FOUND.
No token or payload is persisted; actual UTC timestamp and source-file hashes
are in [the minimized receipt](../implementation/phase-02/reports/P2-25_CAPABILITY_EVIDENCE.json).
The27 focused tests and changed-file format gate pass. Earlier6f7a93e/R1 observed
16 additions and its own confirmed removal; that receipt is retained. Different
observed counts do not establish complete history. Historical December04 observations
remain unchanged.

This verifies direct raw capability only. Canonical import, source selection,
ongoing encrypted Item custody, application UI/lifecycle and Quiltt-Plaid/same-key
proof remain incomplete or unverified. Existing Quiltt key authentication also
passes a401/404 absent-Profile check, but browser automation currently cannot
initialize, so no current Dashboard configuration, same-key unsupported finding
or hosted connection is claimed. See [current report](../implementation/phase-02/reports/P2-25_REPORT.md)
and [ADR-030 (subsequently accepted on December13)](../decisions/ADR-030-sandbox-plaid-item-custody.md).

## P2-25 new-client foundation evidence — 2026-12-13

ADR-030 is accepted for Sandbox. The new default-off client/staging, credential
kernel and pure normalizer have source-bound native unit/static evidence. That
does not supersede the actual provider verdict: new-client transaction sync still
fails/unverified, both normal verifier Items were removed, and an additional root
diagnostic retained no Item handle and has unresolved creation/cleanup. New
creation is held through a fixed CurrentUser marker until exact Dashboard outcome
and removal are confirmed. No new provider experiment is run around that hold.
Current browser tools cannot initialize. The old aa22f47 raw-probe14/48 capability
receipt remains valid only for its own source and scope; it is not a successful
new-client or canonical import result.
See [current report](../implementation/phase-02/reports/P2-25_REPORT.md),
[R1](../implementation/phase-02/reports/P2-25_FOUNDATION_R1_EVIDENCE.json) and
[R2](../implementation/phase-02/reports/P2-25_FOUNDATION_R2_EVIDENCE.json).


## Current mediated route — 2026-12-13

Supersedes the historical browser-unavailable statements above: authenticated
Quiltt Sandbox is readable, existing API key passed exact Environment/SANDBOX/
API2026-04-01 introspection, and metadata confirms PLAID origins. Dashboard Set up
and Enable requested managed-key activation; status remains Activating. A separate
Connector is created with session-only auth and balances/transactions only, but
Plaid is still disabled/unselected pending activation. No new financial Profile
or hosted/canonical import is claimed. Sandbox UI visibly offers key replacement;
actual supplied-key use is unverified (not verified_unsupported).

Current protected origin/config/receipt/source/readers/UI implementation and its
source-bound tests are recorded in the [report](../implementation/phase-02/reports/P2-25_REPORT.md).
The direct diagnostic cleanup marker remains present and unchanged. No new direct
creation, Production fallback, paid product, public ingress or shared deployment.
