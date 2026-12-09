# Balance observations and freshness

P1-14 implements a bounded trusted-service operation, `balance_sync.synchronize`.
It prepares a verified Owner/tenant/binding scope, releases the transaction before
the reader runs, then reopens an authenticated transaction and rechecks the full
source proof before an atomic commit. `SyncRuntime.balance_reader` composes the
protected Sandbox source registry with server Basic authentication. No new public
write endpoint, provider refresh, background timer or consumer is activated.
This service is ready for explicit composition by later connection/sync workflows;
it does not claim those workflows are already wired or deployed.

## Exact values and meanings

Only USD/2 and EUR/2 are supported by the accepted Money registry. Finite Decimal
major units become signed int64 minor units without rounding or context-dependent
arithmetic. Floats, fractional minor units, overflow, unknown/mismatched currency,
conflicting verified kinds and duplicate/unmapped inventory fail closed. There is
no foreign exchange conversion. Empty/incomplete results never imply deletion.

Mock observations already contain minor-unit Money: do not scale them again.
Quiltt values follow its documented normalized sign convention, not an upstream
Plaid/MX convention. Current checking/savings is signed asset cash; current credit
card/loan becomes signed debt-positive (a negative debt denotes an overpayment).
Quiltt card `available` is exposed as available credit, never cash. Its
limit becomes a nonnegative capacity magnitude, retaining the original
sign (the guide shows a negative limit; the schema also permits positive values).
Loan availability/limit remains original-only: the generic loan kind does not
prove a revolving facility or available borrowing capacity. No capacity is
derived by subtracting a debt from a limit. Asset overdraft limits remain original-only
and are not presented
as spendable cash. For canonical `other` accounts, retain exact original values
and timestamps but leave all canonical monetary slots unknown. Generic Quiltt
DEPOSITORY does not prove checking versus savings; P1-06 deliberately keeps such
types unknown. No cash/debt inference or aggregation follows from that record.
Verified canonical account semantics are needed before selecting it as a known
checking/savings/credit/loan alias. This is retained uncertainty, not a stop to
persisting authorized original observations.

| Provider/account | Source current | Source available | Source limit | Canonical current / available cash / available credit / credit limit |
|---|---:|---:|---:|---|
| Quiltt checking USD | 123.45 | null | null | 12345 / null / null / null |
| Quiltt card USD | -2134.34 | 12665.66 | -15000 | 213434 / null / 1266566 / 1500000 |
| Quiltt loan EUR | 15.05 | null | null | -1505 / null / null / null |
| Quiltt checking EUR | 90071992547409.93 | 0 | null | 9007199254740993 / 0 / null / null |
| Mock checking USD | already 9007199254740993 minor | null | null | unchanged / null / null / null |
| Missing balance | null | null | null | null / null / null / null |

Original selected values are retained as exact minor-unit strings in `raw_values`,
with binding/configuration/namespace lineage, source generation proof, provider
record ID/source and `balance-v1` rule. No account numbers, bank credentials,
remoteData/enrichment or unselected provider payload is retained. SQL independently
validates exact representation and the original-to-canonical relationship.

Official contracts inspected on 2026-12-07:
[Quiltt balances](https://www.quiltt.dev/api/balances),
[GraphQL Balance](https://www.quiltt.dev/api-reference/graphql#definition-Balance).
Offline wire contract tests are synthetic and are not a new live Sandbox experiment.

## Time, replay and current selection

`observed_at` is the provider Balance record's `at`, with
`timestamp_source=provider_record`, `timestamp_precision=instant`. It is not an
assertion of a bank's own settlement/refresh timestamp. Missing `at` stays null and
both flags are unknown. `retrieved_at` is the caller's completed fetch time;
`recorded_at` is database insertion time. No elapsed interval is invented from
ingestion, connectivity, latest transaction date or history coverage. Later
analytics must qualify freshness against an explicit evaluation time and policy.

Identity is binding/account scoped, using the provider record ID, or a deterministic
selected-fact fingerprint when absent. Replays return the same UUID without
refreshing timestamps. Changed facts under the same record ID conflict; prior
facts remain unchanged. Different records are append-only observations. The
current read projection uses the selected source's greatest known record time,
then recording time/UUID as deterministic ties. Untimed observations remain in
history and are current only when that source has no timed observation. No
per-field backfill: a newer null current remains null. Latest selected-source
values are never reconstructed from transaction history.

## Source composition and rights

The acquisition guard uses `balances_binding_id`, independent of the transaction
route. It retains the accepted full single-Owner Profile mapping, namespace,
configuration, acquisition lifecycle, consent revision and generation checks and
adds locked account-semantics proof. The reader verifies the exact Profile
inventory before fetching facts, and rejects an expanded inventory afterwards.
The final SQL guard fences revoked/stale/changed work before any write.

`balance_choose_source` is an explicit revision/request-bound Owner decision for
a canonical account. A different provider account requires the existing P1-13
confirmed identity link; currency, exponent, account type and source workspace
must agree. Conflicting known economic ownership is rejected. Unknown ownership
does not establish a new owner; canonical financial attribution remains separate
from source access. Both scopes must currently authorize acquisition when choosing.
Choices have their own history and do not change transaction or enrichment routes.

`balance_history` is a security-invoker view over the existing forced-RLS balance
table plus forced-RLS choice metadata. It preserves authorized prior and alternate
observations and marks the selected source; the canonical cash projection takes
at most one observation, never sums alternative copies. Source labels/IDs and
record/retrieval timestamps are additive read-API fields. Original observations
are not moved or rewritten. Current Owner and financial-data consent remain
necessary for every read, including history. No tenant-admin bypass is added.

Choosing a source changes selection, not vendor authorization or running fetch
callers. Stop old explicit callers before a cost-sensitive cutover. No automatic
fallback, paid refresh, provider purchase or new rights are inferred. Old records
remain history under the existing retention purpose; full scoped privacy deletion,
metadata cleanup and restore suppression remain P1-21. The new metadata must be
removed before referenced external mappings during an authorized physical purge.

## Migration and recovery

Append `p114_0022` to `p113_0021`; preserve all 21 predecessor bytes. Existing
snapshots keep exact amounts, IDs, nulls and timestamps; new provenance columns
are nullable for legacy rows, whose provenance stays unknown. Existing RLS/ACLs
are retained, choices allow SELECT only and writers remain fixed definers with
private acquisition guards. No backfill invents historical provenance. Rollback
requires a protected restore or reviewed forward repair, never dropping history.
App deployment must apply this additive migration before the new read projection.

Consumer handoff: P1-17/P1-19 can invoke the bounded service explicitly and render
source/time metadata; P1-21 handles scoped erasure; Phase2 must separate cash,
liabilities, available credit, currencies and ownership and apply an explicit
freshness policy. No Phase2 calculation or UI workflow is implemented here.

P1-19 now implements that bounded internal quality consumer. See
[DATA_QUALITY](DATA_QUALITY.md): selected observation only, no backfill of unknown
values, explicit trustworthy source clock and caller-supplied age policy.
Current-balance presence and available-cash presence remain independent; an
available zero is known, missing availability is unknown, and credit capacity is
never cash. Quality returns qualifications, not amounts or a Safe-to-Spend result.


## P2-08 consumer handoff

P208 now adds the internal selected-source balance analytics consumer; see BALANCE_ANALYTICS.md. Current selection order/source normalization and no-backfill semantics remain unchanged; history is not reconstructed and calendar/source-incomparable cash comparisons withhold.
