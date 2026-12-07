# Future financial contracts — documented, not implemented

P0-07 creates none of these tables, endpoints or workers. These constraints guide
P0-08/10/15 and approved Phase1–3 reconciliation; they are not production readiness.

| Future concept | Minimum contract for its owning implementation |
|---|---|
| sync_state | Verified connection/account namespace and consent generation; bounded opaque provider cursor, successful checkpoint and coverage/freshness. Atomically commit source versions and cursor, serialize per source, reject stale/revoked work and distinguish incomplete snapshots from explicit removal. Never log cursor/token data. |
| webhook_events | Verified provider/connection scope, signature/replay verification before processing, scoped unique event identity, receipt/status/retry evidence. Minimize payload retention; no arbitrary raw payload/logging. Duplicate delivery must not duplicate facts, and delayed events must not overwrite newer source revisions. |
| transfer_links | Authorized canonical source transaction IDs and pinned revisions, explicit evidence/confidence/review state, currency/amount/date rules and reversal history. Do not infer ownership/tax treatment or grant source access through a link. Prevent double counting purchase/repayment, debt/income and owner transfers in future analytics. |
| expense_reviews | Source-authorized transaction/allocation and pinned source/classification revisions, business purpose, scoped evidence references, actor/review state and tax-year context. Material corrections reopen affected decisions. Attribution cannot reveal the rest of a personal account. Candidate is not deductible. |
| tax_rule_versions | Immutable jurisdiction/year/effective-date version, professional validation, authoritative references and applicability/limitation evidence. Derived review must pin exact rules/inputs and support recalculation after corrections. No automatic deductibility from merchant/category/account type. |

All future repositories must use the established principal, explicit transaction,
fresh source authorization, non-bypass runtime and negative RLS tests. Workers cannot
reuse a browser's stale AuthorizedScope; they must recheck consent/access before
write and handle revocation races. A destination or aggregate cannot enlarge source
permissions. Money remains exact and nullable facts remain unknown.

The internal mock import seam currently requires an explicit current source revision
for corrections; it does not solve remote event ordering. No source ingestion HTTP
route or generic role-changing writer is available. Additional providers/currencies,
shared account access, retention/deletion, account metadata revision and observation
quality need reviewed migration and API contracts before implementation.


## CR-0001 current07 handoff

P0-08 must consume the verified tenant/workspace transaction and explicit immutable
provider namespace (tenant, mock provider, synthetic environment, configuration
reference); no global-user default or client-supplied permission. Preserved actor
UUID is not an upstream profile identifier. Provider-specific subject/profile/
connection authorization and purpose/consent remain independently verified future
work; no universal one-profile-per-user/workspace/tenant relationship is assumed.

Future sync_state, webhook_events, transfer_links, expense_reviews, tax_rule_versions,
jobs, caches, exports and AI inputs must carry tenant-consistent authoritative
parents and purpose/authorization generation. Recheck active membership or approved
service identity, connector availability and applicable consent before each write.
Do not enqueue browser tokens or impersonate users. Same-tenant allocation remains
attribution, not a financial disclosure grant; cross-tenant links/Unified stay denied.

Namespace revocation stops ingestion without erasing financial history or granting
ownership. Disconnect/revoke/delete/retention are distinct future reviewed contracts.
Safe exact money/sign/currency/null/provenance/revision/conservation semantics are
reused rather than recalculated by connectors, jobs, UI or automation. Current07
implements no live provider, webhook processing, consent workflow or worker.

## P1-17 bounded implementation checkpoint

Purpose/transfer review and limited business disclosure now have an internal source
contract in [ATTRIBUTION_DISCLOSURE](ATTRIBUTION_DISCLOSURE.md). This does not claim
full Phase2 matching or Phase3 expense/tax intelligence. Broad source sharing,
accountant mutation/enrollment, public transport, real-data rights and complete
privacy/export lifecycle remain separately assigned. Preserve qualified inputs.

## P1-19 bounded quality handoff

[DATA_QUALITY](DATA_QUALITY.md) defines the internal database-first readiness
contract. Consumers must bind capability, source Owner/consent scope, purpose,
currency, period, explicit age policy and evaluation time. Stored-history reads
make no provider calls; local ingestion or successful background work does not
prove bank freshness or complete history. Current coverage/alignment proof remains
unknown where unavailable. P1-20 owns transport and visible qualifications;
P1-21 owns retention/export/erase, P1-22 paid usage, and Phase2 owns analytics.
An ephemeral quality result never grants access or replaces current authorization.
