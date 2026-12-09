# Economic relationship lifecycle — P2-04

This internal synthetic-only service records economic intent separately from
canonical bank identity, source amounts, classifications and allocations.
`economic_relationships` does not discover matches, recalculate spending, move
money or expose HTTP/UI. P2-05/06 own subsequent matching and contribution policy;
P2-21 owns any necessary typed outbox/consumer integration. No relationship event
or consumer is activated by this step.

## Authority and evidence

Every operation uses a live verified tenant transaction and a selected
`WorkspaceScope`. That object and a saved evidence digest never grant access.
Fixed database functions recheck the actual actor's Owner rights and current
financial-data consent for every referenced source. Both endpoint workspaces
must be selected. Tenant administration, attribution and recipient projection
grants do not open this service. No Owner impersonation or table grant is used.

Snapshot evidence binds canonical source facts/revisions, interpretation and
allocation revisions, current canonical exclusion state and independently locked
Owner/consent authority. Its SHA-256 digest is private metadata, not a capability.
Existing canonical pending-to-posted reconciliation remains authoritative:
P2-04 neither creates a second identity link nor counts the replaced pending copy.
Canonical exclusion and relevant source-head changes synchronously invalidate
affected relationships in the same transaction.

## Model and operations

Kinds are `internal_transfer`, `credit_card_payment`, `refund`, `reversal`,
`financing`, `owner_transfer_candidate` and `reimbursement_candidate`. States are
`candidate`, `confirmed`, `rejected`, `invalidated` and `needs_review`. Stable
relationship IDs have monotonically increasing revisions, append-only decision
history and actor-bound idempotency receipts. Current reads cannot return a stale
confirmation after an authority/evidence change.

The internal Python interface provides `snapshot`, `propose`, `review`, `get`,
`list_relationships`, `history` and `auto_confirm`. Proposal carries kind, exact
source/optional target IDs, positive string-encoded matched minor units,
USD/EUR with exponent2, a current evidence digest and request UUID. Review adds
expected revision, explicit confirmation/rejection and an optional deliberate
matched-amount adjustment. Stale evidence/revisions or conflicting request reuse
fail atomically. A repeated proposal does not silently overwrite an existing
rejection. An explicit Owner decision may deliberately change that decision.

Matched intent uses the existing positive `Money.MAX_MINOR` bound. The minimum
signed source amount stays untouched; an unrepresentable positive full magnitude
is rejected rather than introducing a new unsigned Money contract. Partial
refunds require an observed negative purchase and positive refund. Confirmation
requires posted, current canonical records and compatible exact currencies.
Simple paired transfer/card/reversal confirmation requires complete opposite
amounts; unsupported partial/fee settlement stays for separate review. One-sided
transfer/card/financing confirmation requires the existing current manually
confirmed economic classification; no counterparty is fabricated.

Under the tenant reconciliation mutex, each confirmed relationship consumes its
matched amount against both observed endpoints. Other currently confirmed,
authority-valid relationships count against the same capacity. Multiple partial
refunds cannot overconsume the purchase or refund; competing confirmations cannot
both win. No allocation, source version, classification or tax assertion is
rewritten. Owner/reimbursement candidate kinds are not a reimbursement workflow
or automatic economic/tax treatment.

Lists and history use bounded continuation (at most25 entries); an empty page or
local exhaustion does not establish bank-history completeness. At most100
relationship headers may reference one source record, bounding synchronous source
invalidation. Receipts and history are drained separately in bounded lifecycle
steps rather than treating parent cascades as bounded work.

## Automatic confirmation boundary

The current provider transaction/page contracts contain no verified economic
relationship linkage. Consequently `auto_confirm` never confirms a relationship;
it reports `no_verified_source_link` and preserves explicit existing confirmations
or rejections. Equal amounts, dates, merchants, a client flag and an existing
canonical identity link are not sufficient economic proof. No private issuer or
provider capability is fabricated for a positive test. A future actual source
adapter must deliver and verify explicit typed linkage before this gate can open.

## Privacy and recovery

The three tables are private financial derivatives with FORCE RLS and no direct
application access. Existing privacy worker authority is checked before each
child-first deletion step, with at most128 rows removed from one new table per
step. Same-workspace erasure removes receipts, history and headers before source
parents. Erasing either endpoint removes the affected relationship derivatives
from both contexts while retaining the other endpoint's bank facts, accounts,
consent and unrelated relationships. Existing P1 cross-scope restrictions remain;
P2-04 adds no permanent economic-header veto. External/backup obligations stay
unchanged. The coordinated demo-reset adapter must drain the same derivatives
under its exact registered synthetic-dataset guard and original atomic finalizer.

Owner JSONL exports add `economic_relationship_revision` records within existing
section7. Stable `economic:<history UUID>` keys and existing bare UUID purpose
keys share one lexical keyspace; neither type is assumed to sort entirely before
the other. Both branches and their global merge are bounded to25, and each
continuation applies the same lexical cursor. Recipient exports retain precisely
their existing eight fields.

For a workspace export, current authority also binds any other endpoint workspace
and its current Owner/consent proof. The tenant reconciliation mutex is acquired
before constructing that proof and retained through extraction, preventing a new
cross-workspace proposal from escaping the proof. Current authorization is checked
again during artifact construction and delivery. Existing independent suppression
journal/restore admission remains mandatory before serving restored derivatives.
No new retention duration, storage service or activation is introduced.

Migration0034 is additive; all33 predecessors remain unchanged. Because decision
history is durable, rollback uses reviewed forward repair or protected restore,
not destructive downgrade. Source-bound native schema/privacy/recovery evidence
belongs in the [P2-04 report](../implementation/phase-02/reports/P2-04_REPORT.md).


P2-05 now implements indexed scoped matching and qualified per-leg settlement
effects in [TRANSFER_MATCHING](TRANSFER_MATCHING.md), reusing this lifecycle and
privacy controls. General contribution policy remains P2-06 and later engines;
heuristics still cannot auto-confirm.

## Current economic consumer

[P2-06 contributions](ECONOMIC_CONTRIBUTIONS.md) now consume current confirmed
source-bound relationships and protected manual meanings without duplicating
source facts. Refund originals may be verified outside the reporting period only
inside the same currently selected account/workspace/consent boundary. Other
paired proof requires both requested reporting IDs. P204 capacity/CAS/history,
privacy and lack of a verified auto-confirm issuer remain unchanged.
