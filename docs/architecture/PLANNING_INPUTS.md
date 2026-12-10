# Explicit planning inputs and commitments — P2-11

P2-15 now provides the [browser API and typed delivery contract](ANALYTICS_API.md)
for these established internal services. The producer scope below remains
transport-independent; no numeric policy default or new provider entitlement is implied.

Internal planning_inputs services consume the existing current OwnerSelection and
verified tenant transaction. One Personal/Household/Business workspace per plan,
at most25 explicitly eligible canonical checking/savings accounts in one currency.
Owner/consent/current source and same-context checks run on every read/write/replay.
This creates no financial access grant, household sharing, HTTP/UI, provider call,
worker, numeric freshness default or financial estimate.

## Explicit decisions and qualified preparation

PlanInput has a half-open one-to-thirty-day date-only horizon, selected accounts,
currency/exponent, raw reserves and tri-state accounts/obligations/essential-spending
coverage. Unknown input is null, distinct from an explicitly confirmed empty tuple
or zero reserve. Current account identity is required; balance/history availability
is not a prerequisite to saving source-independent manual planning decisions.

Reserve carries a stable ID, exact amount, explicit minimum_floor/incremental/
already_excluded mode, neutral emergency/operating/tax/goal/other purpose and named
covered occurrence IDs. There is at most one minimum floor per context. Incremental
reserve is adjusted only by identified confirmed required outflows; the full bill
remains an outflow and its covered amount is not subtracted twice as reserve.
An obligation larger than its reserve leaves incremental0 and retains the whole
obligation. Overlapping reserve coverage or missing/changed covered input withholds
the reserve result instead of guessing a union. Other contexts never combine.
Tax reserve is user-designated, not a computed tax liability or deductible amount.

Raw already_excluded inputs remain visible to P2-12: this user decision does not
prove a bank hold, current available-cash timing or whether starting cash has
already excluded the amount. P2-12 must align these inputs with real B0 evidence.

Confirmed/manual occurrences have stable UUIDs, an eligible account, kind,
positive exact amount range or unknown, date range or unknown, origin and current
revision. Recurring origin additionally requires an actual currently confirmed,
compatible P2-10 series and explicit Owner amount/date confirmation. A detection
candidate is never automatically a bill, due date or guaranteed expected income.

Pure prepare returns observed confirmed/overdue/needs_review/matched/settled
calendar items, future required outflows, separate conditional income, raw-input
qualification and reserve preparation. Future income is always excluded from primary
outflows; unknown income affects only conditional_missing. Its latest possible
date must lie inside the selected horizon to be an eligible conditional inflow.
An overdue unreceived income remains in the calendar with conditional date review;
it cannot be credited again as a future inflow until its date is explicitly revised.
Unknown critical outflow/reserve/coverage withholds input readiness. Input readiness
is not cash/freshness readiness. estimate is always null: P2-12 owns the separately
authorized short-horizon calculation and its additional evidence requirements.

The planning_scope cash-account check establishes current financial Owner access,
selected context, canonical account kind and currency. It does not certify legal
or economic ownership, unrestricted availability, reliable bank available-balance
semantics or whether those funds are usable by this planning entity. P2-12 must
separately verify actual available-observation provenance/age, legal/economic
context, excluded/restricted funds and pending/reserve reflection before computing
any cash result. Unknown account ownership or business funds in a Personal context
cannot be promoted into spendable personal cash by prepared.readiness=ready.

## Persistence, CAS and settlement

Additive0039 creates forced-RLS planning_plans/occurrences/revisions/requests.
Direct app DML is denied. Fixed definer functions use closed data shapes, bounded
queries, current Owner+consent, current account currency/type and canonical selection.
Plans bind the current actor and scope revision; scope/source/consent changes request
review or deny access. Immutable local-decision revisions and request digests preserve
manual history; request UUID replay reauthorizes current data, never returns an old
privileged response. Concurrent CAS serializes under the existing reconciliation
lock; one source posting family cannot settle two occurrences across plans.

Settlement accepts only a bank reference and actual source revision, read again
under the same transaction. It follows only explicit existing pending_posted or
same_transaction canonical links, never merchant/date/amount guesses. Current
account/currency/direction, amount/date bounds and immutable source revisions are
checked. Duplicate callbacks preserve one stable occurrence; a compatible explicit
pending-to-posted handoff updates the effective state. Amount/date corrections,
removal, source incompatibility or changed series request review while preserving
the original gross obligation and Owner decisions. A deliberate new settlement
review or explicit unmatch uses a fresh CAS/request and records history.

Matched pending/posted payments are not scheduled a second time. Matching alone
does not prove reflection in current available cash: cash_reflection_unverified
withholds the later liquidity estimate. There is no caller reflected=true escape.
Current source mismatch never silently makes a known bill zero or estimates ready.

API functions: scope_revision, put_plan/get_plan, put_occurrence/get_occurrence,
settle, calendar and plan history. Calendar reads all bounded pages (max100
occurrences), keeps null amount/date visible and withholds if truncated. No endpoint
or generated client change occurs before P2-15; accessible product UI is P2-19.

## Privacy, reset and recovery

First-consumer section8 privacy export merges paged planning decision revisions
with existing base-section rows and stable cursor ordering. Erasure drains request
digests, revisions, occurrences and plans in bounded child-first batches. Protected
restore suppression uses that same erasure path before access is restored.
No new retention duration, external destination or erasure completion guarantee.

Demo-only plans drain in the existing guarded atomic reset. Manual-only plans
remain. A plan mixing this demo namespace and unrelated accounts fails reset
before mutation with an explicit revise-planning-context conflict, preserving
unrelated decisions rather than silently deleting/rewriting them. A later outer
consumer must repeat this guard before its own early-return cleanup. All38 prior
migrations remain immutable. Historical decisions require forward repair or a
verified protected restore, not an unsupported destructive downgrade.

Current delivery also rechecks canonical posting-family uniqueness. If two formerly
distinct matched postings are later explicitly reconciled into one family, both
occurrences become needs_review/settlement_family_conflict without an arbitrary
winner or duplicate settled claim. An explicitly dismissed occurrence cannot be
matched until restored by a new Owner decision; automatic matching never undismisses it.
