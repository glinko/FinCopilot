# P1-11 — Initial and historical synchronization

Status: in_progress. Explicit maintainer assignment after P1-10 acceptance/main
integration and successful existing review/synthetic deployment. Base
946d257d8a15f56d1ffe959ae58c096749b0e80a; branch codex/p1-11-initial-sync.
No second implementation task, infrastructure provisioning or P1-11 deployment.
Two unrelated untracked root transfer files and historical worktrees preserved.

## Audit and baseline

P1-06 account mappings, P1-09 exact normalizer and P1-10 verified wakeup are
implemented and verified; P1-10 is now explicitly maintainer-accepted. CR-0001 is
closed. Actual eighteen-migration source, provider storage, lifecycle, consent,
fixed financial writers, normalized temporal metadata, worker role/queues and
current accepted ADR-014/016/017/018/019 inspected. Existing sync_runs/checkpoints/
outbox are restricted substrate, not an importer. Existing Mock import is useful
but does not atomically retain extended normalization metadata/issues/checkpoints.
Quiltt's current financial-page DTO couples bank fields to enrichment validation;
source acquisition must use a bank-only projection so enrichment cannot stop it.

Baseline Windows: `.venv/Scripts/python.exe -m pytest -q
tests/backend/unit/test_normalization.py tests/backend/unit/test_webhook_verification.py
tests/backend/unit/test_connection_lifecycle.py`: exit0,115 passed.
Native full Python gate at0d2851c:483 units,120 repository checks (one platform
skip),25 infrastructure cases and frozen lint/type/format checks pass. This gate
has unchanged product source relative to P1-10. Actual18-migration review rollout,
recovery and private/normal-TLS authenticated smoke pass; see publication receipt.
Main CI retains historical secret-scan and tenant-preview failures, not claimed
passing. No vendor-hosted transaction import is claimed by this baseline.

## Implementation plan and reconciliation

Reuse canonical facts/history/classification/allocation semantics. Append0019,
preserving every predecessor: narrowly scoped fixed schedule/claim/page writers,
durable bounded leased work on existing sync_runs, normalized provenance/minimal
issues/page receipts, sealed checkpoint and metadata-only outbox in one commit.
Pin actual Owner/source/tenant/member/consent/configuration/Profile/lifecycle proof
at scheduling; recheck before acquisition and at persistence. Serialize source
work, fence stale leases and make retries idempotent. A verified webhook is only
a wakeup; never convert notification timestamps into financial ordering/removal.

Add a provider-neutral page executor and explicit source adapters; bank-only
Quiltt projection excludes FinGoal fields. Partition only through independently
verified account references; unknown mappings become gaps, never guessed facts.
Keep record/page bounds, exact Money, original source values/temporal metadata and
known/unknown distinctions. Show actual stage/counts; total/percentage/history
completeness remain unknown unless supported evidence exists. Exhausting available
pages is traversal completion, not proof of full history or deletion. Do not
implement incremental reconciliation/removal/event delivery/enrichment here.

Extend opt-in Celery transport with isolated initial/history routing and bounded
retries; durable DB state, not broker results, controls recovery. Default-off;
no provider credentials, subscription, worker enrollment or public activation in
the deployed environment. Verify synthetic HTTP/PG/broker tests including current
and stale rights, interruptions, duplicate/concurrent deliveries, page corruption,
metadata/gap/checkpoint/outbox atomicity, recovery and all financial invariants.

Rollback: stop opt-in consumers, retain canonical/durable history; additive
forward repair or protected isolated restore, never destructive downgrade/reset.

## Documentation impact

Create focused sync/coverage contract and worker recovery runbook. Update provider
storage/normalization/inbox handoffs, privacy/data inventory/threat model, setup
and task evidence. Update OpenAPI/client only if actual HTTP contracts change.
No new consent purpose, retention duration, vendor/pricing/right or banking
capability is invented. P1-12/13 own change-feed/order/removal; P1-18 delivery;
P1-19 readiness; P1-20 UI; P1-21 erasure/export; P1-22 operating budgets.

## Rolling-wave planning

Ten Phase1 steps closed; approved numerical mandatory denominator still absent.
No percentage/50%/75% or phase acceptance is inferred. Projected count eleven
only after actual verification. Phase2/3 provisional contracts remain; PLAN-02-001
and PLAN-03-001 continue. Sync provenance/uncertainty must feed later deterministic
analytics and classifications without treating traversal as complete history.
No next-phase coding or material plan/architecture departure is required.

## Current checkpoint

Pre-implementation inspection and baseline complete. Implementation, real task
checks, acceptance matrix and documentation verification pending. No closure or
independent acceptance is claimed. Stop after this one verified step or a real
unresolved decision; do not dispatch P1-12.

## Intermediate verification checkpoints

Main946d257 Actions later completed: Python/web quality and actual PostgreSQL/
worker job passed; hosted identity scenarios passed but tenant preview still
failed before its scenarios, and full-history secret scanning failed on the
recorded baseline. Full CI is not green; thresholds/detectors unchanged.

P1-11 ade7209 worker run:98 earlier cases passed, first new page failed; cleanup
also used a nonexistent transaction_allocations.transaction_id. Qualified the
PL/pgSQL page revision reference and fixed cleanup through allocation set IDs.
75bd6c7 rerun:98 earlier cases passed, first new page then exposed the deliberately
retained Mock-only canonical transaction provider constraint. Append0019 now
permits canonical Quiltt lineage only while retaining the public Mock-only import
wrapper; the authorized page writer calls the existing private canonical core
under current source/lifecycle locks. This completes the missing P1-06 metadata-
to-bank-writer prerequisite within P1-11, without a generic Sandbox bypass.

Native Python75bd6c7 failed the repository evidence fixture's obsolete expected
21 broker omissions after adding explicit new cases. The fixture and exact list
are synchronized with the expanded tests; full worker evidence still requires
all actual cases with zero omissions. No integration test is relabeled passed.
One launch used the wrong remote working directory and exited before checks;
corrected cwd and preserved its separate launch-error log.

Current Windows checks:13 new unit cases pass; all backend lint and Linux-target
mypy100 sources pass. The first bank-query unit exposed its missing literal
transport allowlist entry; fixed and the41 then-current relevant tests passed.
Windows-target mypy had13 pre-existing Linux-only API attribute errors; the
actual Linux target passes. Task-specific native worker/migration/recovery and
final documentation evidence remain pending. No P1-11 rollout/activation.

fd74646 full native Python gate passed:496 units (zero omissions),120 repository
cases (one Windows-only platform skip),25 infrastructure cases, frozen locks,
lint/types100 sources and formatting. Worker run3 stopped before P1-11 on an
existing concurrent-import test's pool3/0.50s acquisition timeout (74 passed);
no pool/SQL/task deadline changed. Serial retry032f632 passed104 cases including
actual page import, metadata/checkpoint/outbox, fenced recovery and consent timing,
then found an incorrect negative-test actor: second_tenant[1] is a workspace,
not the enrolled user. Corrected to the actual same actor in the other verified
tenant, retaining strict DB denial assertions. No failed test is accepted as pass.

Final identity audit adds binding-scoped new internal keys and explicit mappings
for existing canonical records; otherwise a minimal reconciliation issue prevents
uncertain cross-source coalescing/double counting. Raw external IDs remain in
scoped references and legacy IDs stay unchanged. Existing operation routing is
honored for banking only; unrelated enrichment routing does not change bank proof.
Synthetic Mock coverage exercises both missing and proved alias mappings.
Task/native PostgreSQL matrix and supported upgrade/recovery remain pending.

52f0c57 worker run6 passed108 cases, then the context mutation fixture attempted
an invalid generation-only transition. The existing immutable-context trigger
correctly rejected it; use its supported active-to-revoked transition instead.
No context guard was relaxed. The identity proposal above was superseded before
acceptance: retain the accepted original scoped bank key when exact original
connection/account location is verified, or require explicit transaction mapping
for a changed source. Binding-derived keys would have broken idempotence with the
legacy Mock gateway and were removed. Unrelated unmapped legacy rows do not block
new original-source facts. Synthetic coverage checks legacy-gateway idempotence,
unproved/proved changed-source aliases and actual banking route selection.
P1-06 uses a context UUID as the canonical connection external key; the original
upstream location is therefore resolved through its verified Connector receipt
and matching binding proof. Both accepted Mock and Sandbox metadata paths retain
their existing identity representation; no predecessor or legacy key is changed.
