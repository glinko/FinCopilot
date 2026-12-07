# P1-13 — Transaction reconciliation

Status: in_progress. Exactly one full Phase1 task selected on maintainer
continuation. Base099fecc (full revision in Git), branch
codex/p1-13-transaction-reconciliation. Two untracked transfer files preserved.
No concurrent implementation claim/nested agent instructions found.

## Audit, baseline and reconciliation

Read root AGENTS and effective advisory/step policies, execution/documentation/
planning/report protocols, vision and Phase1 §§1.11/1.17/1.22/test catalog, P1-13
specification/manifest, P1-09/12 source reports, CR closure and accepted ADR-014/
016/017/018/019. P1-09 verified582f818 and P1-12 verifiededfe27f are reusable.
The preceding roadmap correction is maintainer-accepted at099fecc; no phase gate
or numerical denominator is inferred. Baseline112 unit cases pass (exit0):
`.venv/Scripts/python.exe -m pytest tests/backend/unit/test_initial_sync.py
 tests/backend/unit/test_normalization.py tests/backend/unit/test_financial_domain.py -q`.

Reuse existing exact SourceFacts/versioned writer, user-classification precedence,
allocation invalidation/constraints, scoped external refs, work leases/consent,
page transaction and outbox. Currently changed records are issues only; no durable
bank facts are retained for explicit reconciliation. New external IDs stay distinct.
Quiltt selected wire fields do not establish source revision order, pending links
or removal semantics. No unsupported field/change-feed inference will be added.

## Implementation plan and scope

Append0021, preserving20 predecessors. Capture minimal normalized bank observations
atomically with the original page/checkpoint/outbox; never raw payload/enrichment.
A fixed Owner operation selects an observed version with optimistic revision,
current source proof/consent and immutable idempotent receipt. Same-source revisions,
explicit Mock removals, confirmed one-to-one pending/posting and source/account
identity links retain provenance/history and canonical IDs. No caller-supplied
money. Uncertain matches remain candidates; no merchant/date/amount merge.

Keep observed duplicate shadow records as historical facts, with explicit identity
links excluding them from current listings. Preserve canonical confirmed decisions;
reject merging a shadow with unresolved independent decisions. Source changes reuse
existing amount/removal allocation invalidation. Confirmed account identity plus
versioned selected-source cutover/rollback fence stale-source reconciliation, retain
old references and never reuse provider checkpoints. Both source scopes must be
independently accessible; identity does not grant access.

Actual PG tests: pending75→posted90 exactly once/history, revision/allocation
revalidation, explicit removal/no absent-record deletion, genuine identical
purchases, ambiguity, reconnect/cross-provider identity/cutover/rollback, CAS and
revoked/wrong tenant/Owner/private helper denials, atomic page failure. Reuse real
worker regression and clean/protected0006→0021 recovery harness. No live provider,
new service/paid calls, public API/client change, deployment or task batch.

## Documentation and planning impact

Create TRANSACTION_LIFECYCLE contract; extend source storage/sync runbook, access,
consent/data-classification/retention/threat model, README and task/progress evidence.
No new retention period/consent purpose/provider right or material ADR change.
P1-14 balances, P1-15 enrichment, P1-17 attribution, P1-18 events, P1-19 quality,
P1-20 UI and P1-21 privacy consume explicit identity/version history.
Phase1 currently12 closed steps, denominator unknown. Phase2/3 provisional specs
and PLAN-02-001/03-001 remain; do not infer50/75% or new phase authorization.

## Verification and handoff

Pending implementation/evidence. Stop after this task under delegated step policy;
P1-26 remains independent. No main push/merge, Actions or app rollout authorized.


## Intermediate verification and refinement

Initial implementation checkpoint e585228: native Linux full Python gate exited0,
503 units/zero omissions, all type/lint/frozen-lock/repository/infrastructure checks
pass. The Windows full-unit exploratory run had495 passed/2 skipped/6 failures:
POSIX O_NOFOLLOW/fcntl and a default-codepage document read, not financial failures.
The required native run passes those real POSIX cases. No skip/assertion weakening.
Windows targeted initial/normalization/domain baseline112 and CI-evidence10 pass.

During local review added a captured canonical revision for already confirmed
source aliases, not just the shadow's revision, so competing canonical changes
cannot be rebased through a stale second-provider observation. Scoped external
identity receipts also support a new reference that has not been imported as a
shadow record. This preserves original raw references and avoids a guessed merge.
Added explicit Mock-versus-Quiltt removal units plus partial/multiple capture and
page rollback integration scenarios. All eleven new worker case IDs are explicitly
enumerated; ordinary backend permits66 exact broker omissions, all required in the
strict actual-worker profile. Two new removal units/ten CI-evidence tests pass.
The complete PostgreSQL/broker, fresh migration and protected restore checks for
the final refined source remain pending; no earlier-source run substitutes for it.


Documentation housekeeping within the required roadmap update: restored proper
UTF-8 punctuation from the last known correct aec8f28 ROADMAP content while
retaining the accepted active-phase/publication notice. A previous Windows
codepage read had double-encoded its punctuation. New document reads/writes use
explicit UTF-8. Source progress regression now checks the curated accepted
checkpoint as it advances; its pending-checkpoint negative uses P1-26 and still
rejects uncompleted work. No runtime/exporter security check was relaxed.
The reconnect test additionally exercises a new proved source reference that
cannot be auto-imported from the original account location; explicit confirmation
preserves both canonical account and transaction IDs, then accepts a new observed
revision. Twelve new actual worker cases are enumerated, ordinary omissions67.
