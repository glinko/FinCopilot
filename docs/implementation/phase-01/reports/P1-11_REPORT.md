# P1-11 — Initial and historical synchronization

Status: completed; closure mode implementer_verified under STEP_ACCEPTANCE_POLICY.
Verified implementation/tests:1518d2edb2ba9a754a5358615710fb88e447222d.
Explicit maintainer assignment after P1-10 acceptance/main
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

Eleven Phase1 steps now closed; approved numerical mandatory denominator remains
absent. No percentage/50%/75% or phase acceptance is inferred. Phase2/3 provisional
contracts remain; PLAN-02-001
and PLAN-03-001 continue. Sync provenance/uncertainty must feed later deterministic
analytics and classifications without treating traversal as complete history.
No next-phase coding or material plan/architecture departure is required.

## Current checkpoint

Implementation and mandatory local verification complete at1518d2e; source-bound
results and criterion mapping follow. No question or approved-plan departure
remains. Delegated step completion is recorded, not independent/human acceptance.
P1-11 stays local on codex/p1-11-initial-sync, not pushed/merged/deployed. Stop
after this one step; P1-12 is a candidate only on a fresh continuation.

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

272611a worker run7 stopped before P1-11 at the same existing eight-concurrent-
imports pool3/0.50s timeout (74 passed). It is a failed run, not integration
evidence for this step. A serialized source1518d2e run follows with original
pool/SQL/task/test deadlines and assertions. The272611a new-commit Gitleaks delta
exited0 with zero findings and the unchanged detector's canary passed; this does
not resolve the four prior full-history alerts. Actual OpenAPI export check and
Windows repository hygiene also passed; no HTTP/client schema changed.

1518d2edb2ba9a754a5358615710fb88e447222d worker run8 exited0:
`python3 scripts/verify-workers.py` on the existing isolated native Linux
verification checkout, actual restricted PostgreSQL/RabbitMQ/prefork workers;
296 passed in539.48s, strict workers JUnit profile296/zero omissions. Installed
worker/telemetry/new provider module hashes match the checkout. All new22 cases
and prior274 cases pass, including the unchanged eight-concurrent-import test.
Only nonce-owned test containers/network were removed; live review remains healthy.
Private diagnostics: deployment-records/p111-workers8.log. Clean/current/protected
recovery verification at this same source is now running, not yet claimed passed.

## Delivered files and verified criterion mapping

New0019 migration, initial_sync.py and worker/initial_sync.py implement durable
source-bound scheduling, fenced pages, atomic canonical persistence and explicit
recovery. providers/quiltt.py, sync_pages.py and sync_runtime.py provide the closed
bank projection, current inventory check and protected opt-in registry. No runtime
service, URL, provider key or subscription is added to deployed configuration.

test_initial_sync.py unit/integration suites and initial_sync_probe.py cover the
new boundaries. ci-pytest-evidence.py enumerates every new actual worker case;
verify-workers.py audits installed modules against the checkout. The repository
fixture reflects43 enumerated broker-only omissions in the ordinary backend
profile; the dedicated worker profile must execute all of them with zero skips.
No failed/omitted integration case can become success through this redistribution.

| Obligation | Actual source1518d2e evidence; worker/current/clean/recovery profiles passed |
|---|---|
| F1-006/007, P1-11-TEST-001 | All available pages, exact USD/EUR source facts, partial/unknown coverage, honest stage/count, unchanged facts and prior user decisions |
| F1-012 | Interrupted acquisition, durable cooldown, lease fencing, sealed cursor chain, actual prefork crash after commit/before ACK, duplicate broker delivery |
| P1-11-TEST-002 | Schedule/start/commit/regrant consent cases; concurrent scheduling and delivery serialized per canonical connection |
| P1-11-TEST-003, F1-029/035/038 | Actual restricted roles/RLS, wrong actor/tenant/principal/direct DML and private-helper denial; nine current source/identity mutations |
| Financial/source integrity | No float/rescaling/currency merge, no fuzzy aliases or snapshot deletion, explicit continuity and banking route, conflicting revisions quarantined |
| Atomicity | Late metadata failure rolls back canonical facts, observations, issues, page receipt, ciphertext checkpoint and joined outbox together |
| Compatibility/recovery | All18 predecessor bytes, clean0019, protected nonempty recovery and re-entry, original RLS/login/DB-loss checks |

Documentation lifecycle: created INITIAL_HISTORY_SYNC.md and INITIAL_SYNC_RUNBOOK.md;
updated financial/provider storage/normalization/inbox contracts, README and the
placeholder-only environment example, access/consent/data/retention/threat notes.
Phase coordination, acceptance and public projection receive final source-bound
results only after verification. Existing vision, phase scope, accepted ADRs,
HTTP/client schemas, dependency locks and infrastructure need no material change.
Security/incident/commercial terms are unchanged; customer-data activation is not
in scope. No optional speculative module or future-phase pack is created.

Downstream: P1-12 handles incremental triggers/offsets, P1-13 authoritative
corrections/removals and source continuity reconciliation, P1-18 durable outbox
delivery, P1-19 readiness, P1-20 UI, P1-21 ordered export/erasure/restore suppression,
P1-22 shared provider budgets and operating limits. Existing PLAN-02-001/03-001
planning proposals remain; history/coverage uncertainty is part of those contracts.
Vendor-hosted Basic Auth bank-page/large-history behavior and current rights must
be checked before enabling an external source; synthetic HTTP/PG evidence does
not claim that experiment. No new vendor-hosted import or real data was acquired.

## Final verification and delegated completion, 2026-12-06

All commands below completed with exit0 at1518d2edb2ba9a754a5358615710fb88e447222d
on `/srv/fincopilot/p015-verification`, existing native Linux VM, isolated synthetic
resources. Actual installed-source audits match the validation checkout. No SQL,
task, aggregate test deadline, financial assertion or detector was weakened.

- `python3 scripts/verify-workers.py`:296 passed in539.48s; strict workers profile
  requires every listed case and zero skips. Native real RabbitMQ, least-privileged
  PostgreSQL roles and separate prefork failure processes. Private workers8 log.
- `python3 scripts/verify-backend.py --isolated-only`: current253 passed/43 exact
  broker omissions in301.27s, all covered in the dedicated worker run; clean1 and
  recovery1 passed with zero omissions. Protected pg_dump/restore at0006 then0019
  upgrade/re-entry preserves owners/ACLs, stable IDs/history/nulls/exact separate
  currency totals and runtime RLS. Original recovery source unchanged. Stopped
  isolated PostgreSQL gives bounded sanitized readiness503 and liveness200.
  Private backend8 log; nonce-owned resources cleaned, review services untouched.
- `.venv/bin/python scripts/ci-check.py python`:496 units/zero omissions,120
  repository cases (one Windows-only skip),22 infrastructure bootstrap and25
  infrastructure cases; frozen70-package lock, lint, Linux types100 source files,
  formatting89 checked/110 unchanged legacy-debt files all pass. Private python8
  log. The final0019 pin is documentary; all18 predecessor fingerprints/debt
  values remain identical. No applied migration source is edited.

Windows additionally passed76 normalization/new-sync units, all backend/domain
lint, Linux-target mypy100 sources, eight changed-source formatting checks and
actual `scripts/export-openapi.py --check`. The public schema is unchanged, so
no generated client/UI alteration or new browser behavior is claimed. Native
browser/quality/deployment receipts for accepted P1-10 remain separate evidence.

Main Actions47701835418 has passing quality/backend jobs and the recorded tenant
preview/history-scan failures. Existing FOLLOWUP-CI-PREVIEW-01 and
FOLLOWUP-SECRET-BASELINE-01 retain those limits; P0-14/Debian and thresholds remain
unchanged. Final committed P1-11 delta scan/projection documentation validation is
recorded in the receipt below, separate from historical full-CI results.

Closure: implementer_verified under the accepted step policy. The maintainer's
explicit acceptance applies to P1-10, not an invented human decision for P1-11.
Required source/security/financial/migration/docs obligations are satisfied within
the existing approved task; no new phase or material contract is accepted here.
Eleven closed Phase1 steps, no approved mandatory denominator/percentage, no
phase closure. P1-26 remains independently accepted. No second task, P1-11 GitHub
push/main merge/Actions, provider activation or runtime deployment performed.

Final Windows documentation checks exited0: repository syntax/link/hygiene600
text files, repository unittest120 (21 existing Windows tool/platform skips),
safe YAML schema/unique IDs/allowed states/spec/report paths/DAG validation.
Phase0 stays15 closed, Phase1 eleven; P1-12 stays pending and P1-26 independent.
All19 migration fingerprints match, original18 and formatter-debt values equal
main. Public pack inventory stays[0], no Phase1 denominator/percentage fabricated.
`git diff --check` and actual application/packages/tests/scripts/infrastructure/
workflow/lock parity against the verified1518d2e exited0 after closure metadata.

Committed documentation receipt877130e810f0d10274e020a23a628439a2f8f884:
clean native checkout passed `scripts/review-sync.py: generate` and
`ProgressSnapshot.validate_consistency()`, exit0; eleven-step Phase1 narrative,
public pack[0], no invented phase percentage. Native formatter checked88 files,
110 unchanged debt files and all19 immutable migration pins. Default Gitleaks
detector canary passed; the complete946d257..877130e P1-11 delta scan exited0 with
zero findings. This preserves the four historical full-scan alerts and does not
make main CI green. Actual application/test/tooling parity against1518d2e passed.
This subsequent receipt-only edit changes no product, test, migration or projection
contract. No runtime progress artifact or P1-11 application was published.


## Maintainer confirmation and documentation reconciliation — 2026-12-06

Maintainer explicitly accepts P1-11 at4a6e3119bb30fb165c14e76a09d59c747178bb42,
retaining verified implementation1518d2e and every recorded limit. Original
delegated closure evidence remains. The same instruction confirms intended P0-15
acceptance; its [new record](../../phase-00/P0-15_ACCEPTANCE.md) corrects manifest/
public metadata with F16-01/02 retained, not newly passing tests. Phase0 now16
scoped task acceptances, Phase1 eleven; no new denominator or readiness claim.

The [Quiltt proposal](../../../providers/QUILTT_MULTI_AGGREGATOR_ASSESSMENT.md)
records the requested email assessment. Finicity/MX connectivity/history and MX
enrichment have different effects. Existing Mock-only Connector DTOs/lineage
need a bounded Sandbox extension before app use; no accepted P1-11 capability
is relabeled broken or expanded. Dashboard shows login, so no current switches
were verified or changed. Follow-up FOLLOWUP-QUILTT-MULTI-01 is a proposal, not
P1-12 implementation, paid/live activation or deployment authorization.

Documentation-only impact: task acceptance/status/projection/roadmap/reconciliation
and provider notes updated. Product source, API/client, schema, dependencies, ADRs,
security/financial semantics and runtime settings unchanged. Existing progress
unit-test count fixtures now reflect16/16 and retain invalid-counter/reopening
checks; no financial/provider assertion was weakened. Only relevant document,
manifest and projection checks are rerun; previous unit/PG/broker results retain
their actual verified source. Hosted metadata awaits main publication.
