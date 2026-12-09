# Scoped transfer and card settlement matching — P2-05

## Scope and source boundary

Internal Owner-only services in fincopilot_api.transfer_matching build on current
P2-02 selections and the existing P2-04 lifecycle. No HTTP/UI, source-bank writer,
identity merger, new role, provider issuer, active cache or worker is introduced.
The pure financial-domain module verifies bounded inputs and per-leg effects;
it is not the general income/spending/refund/financing engine of later tasks.

Every call revalidates actual current Owner/tenant/financial consent before data
access. Selected workspace, canonical account, currency, half-open period and
pending policy apply to each returned source. Recipients and administrators gain
no source access. Missing, private, unselected or out-of-period counterparts never
supply IDs, counts, flags or fingerprints. All input facts remain immutable.

## Candidates and proposals

MatchPolicy(version,max_days) is required;0..31calendar days are an explicit
bounded search policy, not an implicit three-business-day rule or provider SLA.
Candidate search reads indexed current canonical posted records with exact
opposite amounts/currency/exponent and compatible distinct accounts. Cash-to-cash
is an internal-transfer suggestion; cash-negative to credit-card-positive is a
card-payment suggestion. Fee/partial, cross-currency, other types and unresolved
one-sided data never become invented complete pairs. SourceMIN stays exact and
cannot overflow BIGINT negation or create a new unsigned Money contract.

`candidates(context, OwnerSelection, anchor_id, MatchPolicy, cursor=None, limit=25)`
returns an anchor, review-only offers and an opaque scope-bound revision. The
partial index fixes tenant/currency/exponent/amount/date before bounded UUID
pagination; no quadratic all-history scan is used. At most25authorized raw matches
plus one sentinel are scanned. Current rejected/confirmed pairs are omitted;
next_cursor is the last SCANNED authorized UUID, so a filtered empty page may
still continue. Local exhaustion does not prove complete history or a globally
unique counterpart. Stable UUID order and explicit reasons are not probabilities.

Pairs normalize negative-to-positive regardless of anchor direction. Legacy P204
headers may use the reverse order: look up both orientations, preserve current
rejections, reuse the same header/order/evidence and never create a second pair
to evade that decision. A material source/decision change can require review;
changes in authority alone do not silently rewrite a protected rejection.

`propose(context, selection, anchor_id, counterpart_id, policy, request_id,
expected_evidence_revision)` revalidates the actual pair/current evidence and
reuses P204 proposals/idempotency. It never confirms. Existing reverse rejection
is returned unchanged; deliberate P204.review remains the separate explicit
Owner action. Stale evidence fails atomically. No provider currently supplies an
explicit verified economic-link issuer, so automatic confirmation remains false;
a heuristic match, client flag or canonical identity link cannot open that gate.

## Exact per-leg contribution primitives

`effects(context, selection, ids)` accepts1..25unique visible transaction IDs and
returns only their qualified TransferEffects plus a scope/source/decision revision.
The selected/requested set controls paired evidence: both leg IDs must be present
and within the actual selection. An unselected/private leg never cancels selected
cash or supplies hidden financial metadata.

A posted checking/savings leg retains its exact signed cash_movement. Card/loan
legs have no checking cash contribution; other-account semantics and unposted
activity remain qualified. None is not fabricated zero. Effects are per currency
and per source entity; cross-context transfer is not inferred ownership, owner
draw, loan, reimbursement or tax treatment.

A current confirmed P204 relationship must still match exact source revisions,
current evidence, full amount/currency, both posted snapshots and compatible
account semantics. Valid internal-transfer or card-settlement legs are excluded
from economic income/spending; the separate genuine card purchase remains
unexcluded and its cash settlement remains visible. Unsupported/partial/conflicting
or stale relationship evidence is unresolved, never silently suppresses a purchase.
No general economic type or total is inferred for an unmatched posting:
not_transfer means unaffected by this policy, not proven income/expense.

Reliable CURRENT manually confirmed P1 transfer/card-repayment classification can
supply local one-sided settlement when its account/sign semantics support it;
there is no redundant second confirmation and no fabricated counterpart. Suggested
provider categories are not such proof. A candidate/stale/unrelated relationship
cannot erase an independent valid manual decision. A true current confirmed pair
that conflicts with protected manual expense/income remains unresolved; broader
financial precedence is assigned to P206 rather than silently invented here.

## Authorization, lifecycle and recovery

New0036 adds one partial index and fixed SECURITY DEFINER functions with explicit
pg_catalog,pg_temp paths. The guard is private; app can execute only the protected
public functions, worker gets no new grant. The existing tenant reconciliation
mutex is taken before reads, followed by actual Owner/consent/source locks; no
pre-lock header is returned after a concurrent write. Source/canonical/decision
changes revalidate current evidence, and reports never become reusable grants.

No new persistent derivative exists. Explicit proposals use existing private
P204headers/history/receipts with their export, bounded128-child erase/reset and
independent restore-suppression controls. No retention duration, external service,
consent purpose or recipient field is changed. Ephemeral page/effect data is scoped
financial information and must not enter logs, metric labels or a shared cache.

All35 existing migrations remain sealed.0036 downgrade removes only its own
index/functions, preserving P204history and source facts; forward repair/protected
restore remains the route for durable history. Required source-bound real PG,
ACL/index/concurrency/migration and financial checks are recorded in the
[P2-05 report](../implementation/phase-02/reports/P2-05_REPORT.md). The document
specifies the contract and does not substitute for actual passing evidence.
