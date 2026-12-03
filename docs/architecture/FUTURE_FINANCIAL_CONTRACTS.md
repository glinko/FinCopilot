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
