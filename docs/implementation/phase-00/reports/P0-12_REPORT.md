# P0-12 — Background worker foundation

## Maintainer acceptance amendment — 2026-12-03

Accepted source: `7f7dd24`, branch `phase-00/p0-12`. Maintainer response to the
source-bound review handoff: «ок. продолжай». The affirmative «ок» accepts that
last P0-12 submission; continuation authorizes the next eligible task. This is a
record of the maintainer decision, not implementing-agent self-acceptance. The
known non-reproduced disposable broker boot failure remains documented below.
No P0-08 acceptance, branch integration, publication, deployment or financial-job
enablement is implied. P0-12 is `completed`; accepted mandatory progress is8/16
(50%). The original review submission below is preserved as historical evidence.

Status: `review`; independent acceptance pending.
Base: `f1e96af6f97692a0acdb9b4d6fda709f90fce9cf`; branch `phase-00/p0-12`.
Implementation revision: commit containing this report; resolve from Git metadata,
not a self-referential hash. No hosted CI, PR, push or deployment is claimed.
P0-08 is preserved separately as local commit `da9e59c`, still review, not accepted
or a dependency of this task. No push/deployment authorized by this continuation.

## Selection and audit
Continuation selects P0-12, first fully eligible pending task after P0-08 moved to
review. P0-09/10 need accepted P0-08. P0-02/03/07 acceptance and CR closure verified
against reports, actual RabbitMQ configuration, guarded transactions, namespace
and financial writers. No worker exists; portal upload scanner is a distinct
operator-only review component, not the task runner. No concurrent task claim.
Existing source/metadata preserved; local Git identity matches verified GitHub
glinko noreply identity. GitHub access was already authenticated; supplied token
was unnecessary and is not persisted in source/configuration.

Reuse API modular-monolith packaging, guarded migration chain, existing RabbitMQ
image/private network and exact canonical domain. Add no financial job or user
impersonation. Worker uses a separate non-bypass PostgreSQL login, operator-issued
tenant/source/purpose scope and narrow SECURITY DEFINER synthetic-only functions.
No end-user identity/GUC or client-selected profile grants service authority.

## Plan before implementation
1. Append migration after review_0008: dedicated private worker schema, reviewed
   service principals/scopes, atomic durable synthetic effect/completion and fixed
   scoped function. No financial-table privileges granted to worker.
2. Typed JSON-only envelope and safe configuration; Celery/RabbitMQ routing,
   persistent messages, publisher confirms, late ACK, bounded retries/timeouts,
   quorum poison-message cap and failed queue. No result backend/Redis queue.
3. Opt-in Compose worker and guarded operator setup; no shared deployment.
4. Unit/real PostgreSQL/RabbitMQ duplicate, crash-after-commit-before-ACK,
   restart, retry/terminal and scope/revocation tests on disposable resources.
5. Update ADR-012, worker runbook, security seam, README/roadmap/manifest/report.

## Baseline / environment
Same accepted base as prior run: frozen Python dependencies install; historical
Linux base had 177 backend units and existing real-DB/role/migration regressions.
Windows portal tests require fcntl/O_NOFOLLOW; do not weaken them. Current remote
VM is authorized for isolated tests via existing SSH key, not shared deployment.
Pin Celery after checking official current documentation/package metadata.

## Documentation impact and planning
Required: worker scope/retry/recovery runbook, proposed ADR-012 amendment, setup and
manifest/report updates. Existing accepted tenant/Money/source policies preserved.
P0-11 must finalize consent before any financial job; this runner permits only
synthetic_demo. Phase 1 needs durable tenant/service scopes, revocation checks and
transactional cursor handoff; P0-13 receives correlation/failure lifecycle seam.
Accepted progress remains 7/16 (43.75%); independent P0-12 acceptance alone would
project 8/16 (50%). P0-08 review does not count as accepted. PLAN-01-001 / PLAN-02-001
remain proposed. Phase 1 specified/unreconciled without approved pack; Phase 2/3
provisional, 4–8 conceptual. No phase transition or next-task execution.

## Checkpoint
P0-12 is implemented and validated for independent review. No following task
started. Code/test snapshot and installed worker hashes were checked on
`/srv/fincopilot/p012-validation-20261203-a1`; final sanitized logs are retained
there and under local ignored `artifacts/p012-*-verification.log`. Disposable
containers/network were removed; existing review services remain healthy. Shared
source/data/environment/images/migration state are unchanged.

## Implementation and compatibility
Added private worker schema/migration, six-field typed envelope, guarded worker-only
configuration/store, JSON-only Celery adapter and opt-in Compose process. Worker
can invoke only synthetic effect/completion/failure functions and cannot access
financial tables. Fixed writers hold source/tenant/service authorization locks
through atomic commit; scope roots/owner are immutable and generation changes are
explicit. No end-user GUC or inherited app identity. Configuration role setup is
operator-only, guarded, and not executed on the shared environment.

Reused the isolated-only mode of verify-backend.py and shell LF attributes from
P0-08's tested local commit as independent test/portability helpers, not its
unaccepted provider implementation. Copied the unchanged P0-08 report to retain
manifest review evidence; its actual source remains on the sibling branch. The
P0-12 task does not depend on that implementation or accept its review. Merge-time
coordination of shared roadmap/manifest/docs is still required.

Pinned Celery 5.7.0/Kombu 5.7.0 in uv.lock. Strict typing stays on for contracts and
storage. Local ignores identify only missing upstream Celery stubs/decorators in
the thin transport boundary; no financial/security checks are disabled.

## Validation checkpoint and observed failures
Initial unit tests exposed wrong envelope field count and standard logging's
appended exception traceback; fixed implementation, retained assertions. Upstream
Celery shared-task registration caused duplicate closure warnings in multi-app
tests; explicit non-shared registration isolates each app/configuration.
Windows 14 worker units pass; Linux full 191 units pass; full Ruff/mypy pass.
Initial actual PG/RabbitMQ run: 76 integration cases passed, including crash after
real commit before ACK, duplicate delivery, queued restart, lock retry, retry
exhaustion, source/tenant/principal revocation and runtime role denial.
Second actual worker run passed 77 integration cases, including scope root/owner/
generation and commit-lock checks. Final source adds bounded soft-timeout handling
and the ordinary runtime CLI scenario; 15 worker unit cases / 192 full Linux units
pass, as do full Ruff and strict mypy (49 source files).

Baseline actual DB run passed 65 cases (12 dedicated worker cases intentionally
not selected without worker credentials), clean install and0006 recovery checkpoint.
Restore then exposed an older harness fidelity bug: createdb defaulted to admin
ownership rather than original fincopilot_migrator, denying CREATE SCHEMA worker.
Fixed only disposable restore setup: preserve original DB owner and private ACL;
added explicit source/restored owner/ACL equality assertions. No shared DB privilege
or product migration relaxation. Protected restore rerun passed to exact head
`p012_0009`, including owner/ACL fidelity, source IDs/history/nulls/currency totals
and runtime RLS. Original source DB stayed at 0006; stopped-DB readiness/liveness
probes passed.

Final task registry excludes Celery workflow/cleanup built-ins; only the demo task
executes. Retry metadata must be an exact bounded integer, so negative/bool/large
headers cannot expand attempts. Final Linux units: 196 passed (19 worker cases).
Actual PG/RabbitMQ suite: 78 passed, including all 13 worker scenarios. Every worker
process log was checked for generated credentials and rejected payload canary;
no match. Installed worker source hashes match the validation checkout.

One disposable RabbitMQ boot exited 1 before task execution. Its original startup
log was not retained by the earlier harness; cause is unknown. Added bounded,
redacted broker diagnostics before owned cleanup. Diagnostic rerun passed all 78;
limits/checks were unchanged. This is not claimed fixed or attributed to OOM.

## Final test evidence

| Command / environment | Exit | Actual result |
|---|---|---|
| Windows `python -m uv run --frozen --no-sync pytest -q tests/backend/unit/test_worker.py` | 0 | 19 passed |
| Linux `uv run --frozen --no-sync pytest -q tests/backend/unit` | 0 | 196 passed, 9.77s |
| Linux `uv run --frozen --no-sync python scripts/verify-workers.py` | 0 | 78 passed, 121.60s; installed source audit, actual CLI/PG/RabbitMQ, log privacy and owned cleanup passed |
| Linux `uv run --frozen --no-sync python scripts/verify-backend.py --isolated-only` | 0 | 65 passed / 13 worker-only skips; clean 1, recovery 1, restored p012_0009 + owner/ACL/history/RLS and stopped-DB checks passed |
| Linux `uv run --frozen --no-sync ruff check apps/api/src packages/financial-domain/src tests/backend` | 0 | All checks passed |
| Linux `uv run --frozen --no-sync mypy` | 0 | 49 source files, no issues |
| Linux repository / infrastructure / Proxmox unittest discovery | 0 / 0 / 0 | 7 + 22 + 22 passed |
| `uv lock --check --offline`; frozen workspace sync | 0 / 0 | 68 pinned packages; only Celery dependency tree added |
| `python scripts/export-openapi.py --check` | 0 | Actual API schema unchanged |
| `python scripts/check_repository.py --syntax`; `git diff --check` | 0 / 0 | Hygiene, links, syntax, heuristic secrets and whitespace passed |

Baseline deliberately has no broker credentials; its 13 skips all pass in the
separate worker harness, not waived. Latest allowlist/retry/log changes were covered
by full units and the 78-case suite; unchanged migration/restore files retain the
passing clean/recovery evidence. No frontend/browser behavior changed; no frontend
build or hosted CI claim. Dedicated `make test-security` remains P0-11-owned and
unavailable; actual DB role/RLS/authority/financial regressions above were executed.

## Acceptance traceability

| Requirement | Evidence |
|---|---|
| P0-12-TEST-001 | Ordinary runtime CLI completes authorized durable demo |
| P0-12-TEST-002 / T-015 | Real duplicate delivery/direct retry preserve one effect/completion |
| P0-12-TEST-003 | Test-only SIGKILL after real commit before ACK; redelivery returns duplicate |
| P0-12-TEST-004 | Actual lock retry, exhaustion/failed queue, terminal revocation and bounded timeout/header units |
| P0-12-TEST-005 | Queued persistent message survives worker process restart |
| P0-12-TEST-006 | Malformed envelope discarded without effect/completion/failed payload; logs checked |
| WL-24 | Wrong tenant/scope/generation denied; source/owner/principal/tenant revocation, role denial, immutable roots and commit-lock serialization |
| Worker/broker Compose | Actual worker inside confined Compose runner + RabbitMQ; ordinary CLI tested, opt-in root profile config validated |
| Independent acceptance | Pending; manifest review; accepted progress remains 7/16 |

## Limitations and ownership

| Item | Impact / owner / next action |
|---|---|
| Financial purpose/consent | Unsupported; P0-11/Phase1 must approve scoped financial tasks before enablement |
| Non-reproduced broker boot failure | No task executed on failed start; P0-12/P0-02 inspect retained safe diagnostics if it recurs |
| Shared dev topology | No broker/DB HA, production readiness or external-effect exactly-once guarantee; later release gates remain |
| Role enrollment/deployment | Operator-only, not run on shared target; maintainer reviews exact source/migration/recovery before cutover |
| Independent review branches | P0-08 source remains da9e59c; maintainer reconciles common manifest/roadmap/docs at authorized integration |

## Migrations, recovery and security
Append p012_0009 after review_0008; no predecessor edits. No worker row, role or
scope is automatically enrolled. Migration grants narrow functions only if the
operator-created role already exists; guarded setup handles the reverse order.
Existing API role/source permissions remain unchanged. Downgrade refuses loss of
worker history; rollback uses reviewed forward repair/protected restore and an
approved matching source. Shared cutover remains separately gated.

## Documentation impact
| Trigger | Document / action | Status / owner |
|---|---|---|
| New service boundary and recovery | docs/development/WORKERS.md, workers/README.md | Created/updated; P0-12 review |
| Task-required decision record | ADR-012 implementation proposal | Updated; Proposed status retained |
| Actual capabilities/setup and task state | README, ROADMAP, phase README/manifest/report | Updated factual state; no acceptance |
| P0-11/13/15/Phase 1 seams | Worker runbook and this report | Financial jobs remain disabled; owners reconcile consent/telemetry/demo |
| Existing tenant/Money invariants | ADR-014 / financial contracts | No semantic change; private synthetic-only service authority |
| Commands/harness contracts | scripts/README.md | Updated; deployment distinguished from isolated tests |

Required documentation checks passed. ADR-012 remains Proposed; no architecture
self-approval. PLAN-01-001 / PLAN-02-001 remain proposed for the actual 50% milestone;
no next-phase pack, policy or development scheduler created.

## Handoff and access
P0-13 receives operation/correlation IDs, durable execution/failure states and
operator-only failed queue. P0-11 must finalize consent/retention before financial
jobs; P0-14 must run both baseline and actual worker harnesses; P0-15 receives the
synthetic demo. Phase 1 must extend reviewed service/source scope before sync jobs.
GitHub access and SSH key are verified. No new external credential is required;
worker DB password is generated only on an explicitly approved owned setup/test.

## Later P0-11 validation handoff — 2026-12-04

The earlier unclassified disposable broker boot issue was reproduced during
P0-11 as a root health CLI creating an Erlang cookie unreadable by the non-root
server. The P0-11 test overlay/harness successorad5ee42 fixes that test startup
path; its actual128-case worker suite passed. This does not rewrite the original
P0-12 source/evidence or claim a shared rollout. Shared opt-in readiness retains
the inherited pattern and must be reviewed/fixed by its infrastructure owner
before enablement; see P0-11 report and RISK-13.
