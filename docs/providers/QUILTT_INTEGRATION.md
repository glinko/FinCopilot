# Quiltt typed client and provider composition

Current planning placement, 2026-12-08: [Phase02 MX/Finicity plan](../implementation/phase-02/QUILTT_MX_FINICITY_SANDBOX_PLAN.md),
P2-28–30, preserves the existing configuration/evidence below. Enabled Dashboard
integrations do not prove hosted bank-link/canonical import. Accepted P1 scopes
are not reopened; no provider, MX Enrichment, paid product or worker is activated.

P1-03 accepted at f480e5f. Client: `fincopilot_api.providers.quiltt`; pure route
contracts: `providers.routing`. Design: [accepted ADR-016](../decisions/ADR-016-provider-composition.md).
No public connection endpoint, runtime gateway registration, schema migration,
paid/live switch or automatic vendor selection is introduced by importing them.

P1-08 separately adds the [persistent storage substrate](../architecture/PROVIDER_STORAGE.md):
profile/config/source mappings, compound external refs and historical operation
routes. Enrichment-only routes can select a processor configuration without a
fabricated Profile or bank connection. This is storage, not a registered runtime
Quiltt adapter or an enabled dispatcher. Actual lifecycle/normalization/sync/
processing writers remain their consumer tasks; see [current evidence](../implementation/phase-01/reports/P1-08_REPORT.md).

P1-08 is accepted at f7dd34e. P1-04 adds a separate metadata transport
`QuilttProfileClient` plus durable contexts and mediated leases under the
[Profile contract](../architecture/PROVIDER_PROFILES.md). It does not turn the
P1-03 read-only financial client into a mutation client. New transport uses only
minimal Profile UUID creation/get and fixed session issuance/introspection/revoke
routes, with environment/key verification and no automatic write retries.
HTTP fixtures and real local PostgreSQL verify this task; no fresh live Quiltt
Profile/token creation or provider financial-data read is claimed as tested.

## Client boundary

`QuilttConfig` accepts only Sandbox, fixed `2026-04-01` version, protected API key
and configuration reference. No caller-selected host/TLS/proxy option. Requests go
only to fixed `api.quiltt.io` REST Profile reads and allowlisted GraphQL **queries**;
no arbitrary queries/mutations, redirects or ambient proxy settings. API management
key and Profile Session token are used separately. They and data-model reprs are
suppressed; errors never include response bodies, URLs, IDs or upstream messages.

The client uses the existing locked httpx2 transport directly, avoiding AsyncClient
INFO logs that include Profile UUID URLs. Response streams are always closed,
decoded bytes bounded at 2 MiB, JSON uses Decimal and rejects nonfinite constants
and duplicate keys. Each HTTP read has a 12-second total deadline and socket/pool
timeouts, at most three read attempts and bounded backoff. 429 Retry-After seconds
or HTTP-date is respected; long/unknown delays return a sanitized unavailable error
without immediate retry. No ambiguous writes are retried because writes are absent.

`verify_schema` verifies selected FinGoal type metadata. Successful data responses
must echo the pinned version. `accounts` includes nullable exact balance observations;
`transaction_page` and bounded `transactions` include source fields and selected
FinGoal category/recurring/tags/timestamp. No confidence or vendor monetary fields
are fabricated. Models ignore additive unknown fields; incompatible selected
types/enums, count drift, duplicate IDs, cursor cycles, missing pages and partial
GraphQL errors fail explicitly. A failed enumeration never returns a complete result.
An opaque list cursor is not an incremental synchronization checkpoint.
The convenience full enumeration is capped at 80 pages / 2,000 records to bound
memory. Larger imports use typed pages and the resumable, budgeted orchestration
owned by P1-11/12; reaching the cap is not reported as complete history.

This is a provider DTO/transport, not canonical normalization. P1-09 owns currency
exponents/rounding, provider-to-domain status/identity mapping and normalization;
P1-11/12/13 own persistence/checkpoints/removal semantics. Completeness of a listing
does not prove full history coverage, freshness or deletion from absence.

`ProfileSession` must come from trusted server mapping. Client checks configuration
and returned Profile ID; it does not infer FinCopilot tenant membership/source
authorization from an upstream token. P1-04 must establish that mapping before any
product integration. Existing gateway verifies current tenant/source/consent and
remains unchanged/Mock-only until the appropriate reviewed migration/adapter work.

## Operation capability matrix

| Operation | Client availability | Meaning |
|---|---|---|
| schema_read/profile_read | Supported | Allowlisted metadata/REST reads, not an authorization grant |
| accounts/balances/transactions | Supported | Selected typed read operations; actual Session/source scope still checked |
| enrichment_read | Unknown until selected schema verified, then supported | Actual record may still be null/pending; capability is not result completeness |
| transactions_refresh | Unsupported | P1-02 Environment feature disabled; no request method provided |
| mutations/incremental_checkpoint | Unsupported | No creation/enrichment write/checkpoint semantics silently added |
| Other operation | Unknown | No fallback or guessed implementation |

## Example configurations and limits

| Desired chain | Route intent | Required work/verification |
|---|---|---|
| Quiltt (e.g. Plaid upstream) + FinGoal via Quiltt | Bank routes: Quiltt; enrichment: embedded FinGoal | Consume existing remoteData once; preserve origin and delivery provenance |
| Direct Plaid bank data + another enrichment service | Bank routes: Plaid; enrichment: external, independent reference | Actual adapter, approved data rights/minimal fields, scoped mapping and usage budget |
| Direct Plaid + Quiltt/FinGoal enrichment | Bank routes: Plaid; external enrichment/import via Quiltt | Verify external transaction import API/entitlements/profile scope; enrichment copy is not a second bank-fact import |
| Accounts from A, balances/transactions from B | Different bank-data references | Verified canonical account mapping and access/coverage; no matching by name/amount/date alone |
| Replace enrichment by price | New enrichment route revision; bank bindings unchanged | Actual price/quotas/rights; disable/avoid upstream automatic processing where appropriate |
| Replace bank-data source | New source namespace/binding and controlled cutover | Reauthorization if required, overlap reconciliation, no double counting and source-specific checkpoint/rollback |

`RoutePlan.validate` checks a trusted capability snapshot, tenant consistency,
current expected revision, required mapping reference and embedded/external processing
intent. A reference UUID must later be resolved/verified in DB; the pure contract
does not prove ownership or consent. No runtime route dispatcher exists yet.

Quiltt's enabled enrichment acts across its Environment. Local preference alone
cannot suppress vendor processing or charges; do not enable all integrations to
compare prices on customer data. Start with explicit server configuration and
bounded, approved use; implement usage budgets with P1-22. Actual credentials,
terms, price schedules and IDs are not stored in route plans or this document.


The current pure plan selects one primary enrichment route. Complementary services
(e.g. merchant information from one and categorization from another) can be added
as separately approved capability/field routes with independent versioned results,
provenance, precedence and budgets in P1-15/16/22. They must not silently merge
conflicting categories or overwrite user confirmation. Multi-enricher dispatch is
not implemented by the current primary-route contract. Unknown upstream processing
state is represented as unknown, never assumed disabled before external processing.
## P1-07 repair/status checkpoint

The selected Connection schema now includes nullable provider `at`; it is not
replaced by local time. Only the nine documented ConnectionStatus values map to
known lifecycle states; additive unknowns stay unknown. SDK reconnect targets the
existing remote connection, with full Profile inventory checked before every
launch and after callback. Replaced identities remain unconfirmed. See the
[lifecycle contract](../architecture/CONNECTION_LIFECYCLE.md) for official sources
and accepted ADR-019 limits. No refresh mutation is attempted: the recorded Sandbox
403/feature entitlement limit remains, and unsupported feedback cannot claim new
transactions. Offline synthetic port tests do not establish live repair success.
## P1-09 bank normalization boundary

The transaction query adds the documented description field; it is separate from
merchant/category interpretation. Date-only scalar validation rejects midnight
timestamps before transport coercion. Pure bank normalization consumes exact
selected values, preserves the current2026-04-01 source version and applies the
verified debit-negative convention once. Missing currency, unsupported exponent,
fractional minor units, overflow and malformed records return explicit gaps.
FinGoal remoteData is not a bank-fact source. Unselected authorization/posting/
provider-revision timestamps stay unknown; no undocumented GraphQL fields are added.
See [contract and official source](../architecture/TRANSACTION_NORMALIZATION.md).
This is no new live Sandbox experiment, runtime route or durable ingestion writer.

## P1-10 webhook boundary

The default-off receiver now verifies the documented version1 raw-body signature,
timestamp/rotation limits and exact configured SANDBOX Environment before parsing.
Selected verified connection/account/Profile-with-connection notices resolve through
existing owned source mappings; no incoming tenant/owner claim is trusted. Events
are minimized and committed before204, with recoverable at-least-once notification
handoff. See [security](../security/WEBHOOK_SECURITY.md) and
[inbox/consumer contract](../architecture/WEBHOOK_INBOX.md). No hosted subscription
was created and vendor delivery, rotation/retry and external enablement remain
unverified. Unsupported/unmapped/Profile-wide events are explicit failures; no
financial import, complete history, source removal or current connection state is
inferred from a notification. Direct Plaid webhooks remain disabled.


## Finicity/MX Sandbox proposal — 2026-12-06

[Email assessment](QUILTT_MULTI_AGGREGATOR_ASSESSMENT.md) distinguishes Connector
fallback during linking from replacement of an existing source and from automatic
Environment-wide enrichment. Current ConnectorConnection/ConnectorAccount DTOs
accept only MOCK; MX/Finicity app use requires an explicitly scoped Sandbox
extension and actual source/identity/isolation/history checks. Existing enrichment
query selects FinGoal only. No Dashboard toggle, provider enablement or live/billable
processing was performed; current Dashboard settings are unverified after session
expiry. FOLLOWUP-QUILTT-MULTI-01 records the proposed bounded verification.


## P2-25 Quiltt-to-Plaid boundary — 2026-12-13

Current implementation extends protected singleton expected origin from MOCK to
MOCK|PLAID; MX/Finicity remain unimplemented in this origin allowlist. Actual
Connection/Account/Transaction.provider metadata contains PLAID; origin must match
configured policy in every inventory/page, not merely parse. Adapter stays quiltt,
environment sandbox; normalize_quiltt preserves the correct sign. Additive0054
pins immutable configuration/attempt/receipt/binding origin and reuses consent,
source locks and privacy boundaries. See [contract](../architecture/PLAID_SANDBOX_INTEGRATION.md#quiltt-mediated-plaid-origin-boundary-p2-25-2026-12-13).

Authenticated Dashboard identifies Sandbox, managed Plaid activation requested but
still Activating. No existing Profile/Connector changed; separate Connector is
incomplete, Plaid unselected while unavailable. Empty BYOK fields are UI-observed,
actual supplied-key usage remains unverified. No hosted capability is inferred
from metadata/configuration. Current tests/evidence/cleanup limitations are in
[P2-25 report](../implementation/phase-02/reports/P2-25_REPORT.md).
