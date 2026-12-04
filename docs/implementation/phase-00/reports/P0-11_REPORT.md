# P0-11 — Security Foundation

## Status and review

Status: `completed`; independent maintainer acceptance recorded below. No
automatic next task or application deployment follows from acceptance.

## Git and environment / continuation checkpoint

Base: f04ee87ad35015b52c01a23e8b69998206ec3c55, verified equal to origin/main
after authorized atomic publication of accepted P0-08/10/12/13 and bounded
P0-09 research history. P0-10 accepted by explicit maintainer instruction at
handoff835894f / implementation53932d7; acceptance metadata15c1c58. Mergef04ee87
has the identical tree to15c1c58; P0-08 historical documentation conflicts were
resolved using current accepted evidence, not by restoring stale review flags.
GitHub private repository glinko/FinCopilot main independently read back at base.
No force push, branch deletion, repository setting change or deployment.

Working branch:codex/p0-11-security; existing checkout, two unrelated archive
metadata files remain untracked/preserved. Subagents explicitly requested:
contracts/migration/security docs; independent test lane; independent read-only
final review. Root owns service/API/UI/shared fixtures/harness and coordination.

Validated application/migration/test source:e22ea1591fb7fd3668d920dadbab273969c10d63.
Worker harness/overlay successor:ad5ee4207a9af2dd2dde48c7459459bc0e8bbadb; only
WORKERS.md, workers-test.yaml and verify-workers.py differ frome22ea15. Application,
migration, test and frontend/client trees are identical. Final coordination
metadata is separate from these recorded source pins.

## Pre-implementation audit and dependency evidence

Current approved Phase0; foundational CR-0001 gate closed. Hard dependencies
P0-01/02/05/06/07/08/12/13 accepted, with source-bound reports and actual modules
present. Existing BFF/tenant session transaction, Owner/source RLS, immutable
financial writers, namespace gateway, worker locks and sanitized telemetry reused.
P0-09 still blocked; no live provider/LLM/customer processing required or allowed.

Missing: purpose-specific consent, scoped consent list/grant/revoke, independent
security audit, privacy UI seam, mandatory seven security documents/risk register.
Existing financial SQL checks tenant+Owner, not consent. Fixed writers run as
definer and also need consent checks; route-only checks would be insufficient.
Workers have source-scoped synthetic markers, no financial query capability.

Baseline command (local Python3.12 existing venv), exit0,96 passed:
`.venv/Scripts/python.exe -m pytest -q tests/backend/unit/test_api.py tests/backend/unit/test_identity.py tests/backend/unit/test_tenancy.py tests/backend/unit/test_workspaces.py tests/backend/unit/test_finance_api.py tests/backend/unit/test_worker.py`.

## Plan and contract reconciliation

Add p011_0011 after p010_0010, without editing predecessor migrations. Explicit
consent has tenant, grantor, source workspace, fixed Phase0 synthetic policy
version, purpose financial_data or synthetic_demo, revision, timestamps and
revocation. No inferred/backfilled active grants from membership or ownership.
Grant requires current verified tenant plus Owner; grants never create either.
Revocation/list expose minimal own metadata, not source names/facts. Regrant uses
a new identity; old queued jobs never regain authority.

Financial SELECT RLS and fixed source writers require financial_data consent;
allocation target authority remains independent Owner permission. Provider calls
check before access/persistence. Writes hold consent SHARE locks through commit;
revoke locks/updates consent only, avoiding scope/consent lock inversion. A
transaction that wins authorization may commit before revoke succeeds; after
successful revocation no newly unauthorized commit is permitted. Existing SQL
timeouts remain bounded; no privilege/RLS bypass or claim of instant remote purge.

worker.scopes bind exact consent identity+revision; existing unbound scopes fail
closed until explicitly granted/bound. Preserve existing principal/tenant/Owner/
membership/scoped operation locks and broker idempotence. Revocation's consent
status/revision is atomic invalidation; do not update worker scope while holding
consent. Demo activation must carry an explicit versioned consent choice; it must
not silently grant through new workspace membership. Existing synthetic fixtures
must make explicit grant actions, retaining separate no-consent negative cases.

Security audit stores closed action/outcome, actor/target opaque references and
timestamp only, with tenant/actor-scoped reads and no runtime edit/delete grant.
It is separate from identifier-free technical telemetry. No financial payload,
session/provider token, source description, raw request or invented legal basis.

## Validation and migration plan

Unit/type/lint/OpenAPI generated client + privacy web tests/build. Actual isolated
PostgreSQL current/clean/upgrade/protected restore, runtime privilege/RLS/pool and
both consent race orderings. Dedicated existing worker harness required; backend
skips cannot substitute for broker/worker evidence. Capture exact commands/exit
codes and failures. No shared database migration; rollback is reviewed forward
repair/protected restore, never shared reset or auto-grant old data.

## Documentation lifecycle assessment

Create THREAT_MODEL, DATA_CLASSIFICATION, ACCESS_CONTROL, DATA_RETENTION,
CONSENT_MODEL, INCIDENT_RESPONSE, COMPLIANCE_CHECKLIST and risk register; map actual
synthetic trust/lifecycle/support boundaries, backup/operator access and future
provider/AI/encryption/legal gates. Unknown retention periods/SLAs remain explicit
pending decisions. Add proposed ADR-009/011 implementation records; preserve
ADR-008/010 history/status and update compatible links. Update README, privacy
guide, API schema/client, worker/demo commands, security test guide, phase state
and roadmap with actual evidence. No certification or provider deletion claim.

## Rolling-wave planning assessment

Accepted11/16 (68.75%); P0-11 acceptance would project12/16 (75%), not reached by
implementation/review. PLAN-01-001: propose bounded Phase1 reconciliation+pack
preparation now for that projected milestone, covering namespace/consent/version/
cursor/deletion/event ordering, accepted financial/worker contracts and provider
rights gaps. Maintainer owns separate planning approval; no Phase1 execution.
PLAN-02-001 retains provisional analytics currency/coverage/freshness boundaries
and N+2 reconciliation. Phase1 specified/unreconciled with no approved pack;
Phase2 draft and no pack, later phases unchanged. Mandatory security completion
is in scope; optional future planning does not block this task.

## Outstanding evidence and handoff

Implementation and mandatory checks are ready for independent maintainer review;
actual evidence follows. No task acceptance, hosted CI, deployment or security
certification is implied. The implementing agents cannot mark completed.

## Validation recovery checkpoint

Initial snapshotabcc92c: actual isolated PostgreSQL current profile63 passed,
5 skipped,1 failed (exit1) at the accepted provider multi-workspace test: its
second source lacked the now-required explicit business grant. Added that exact
test action, preserving all discovery/enrichment isolation assertions; did not
auto-grant business fixtures generally. All owned test resources were cleaned.

Independent review resolved two P2s before final validation: audit now covers
provider namespace/worker authority lifecycle as well as tenant/Owner/consent;
raw finance_account must check processing consent on both the supplied source
workspace and the Connection's workspace. The latter has a negative42501/no-row
and identical positive-after-explicit-regrant regression. Allocation target
permission stays independent; no wider source-read cascade is invented.

Initial Linux unit run atabcc92c:291 passed,4 failed. These were the progress
exporter's P0-10 acceptance projection, omitted when recording the newly accepted
task. Separate main commit22923a2ada5180411dce46db3aaec1953c0166ca adds only its
public acceptance receipt and exact11/16 progress assertions. All4 Linux progress
tests then passed; GitHub main read back at22923a2, with no P0-11 implementation.
Final Linux full regression will be repeated on the final source pin.

Local checks so far: privacy24 units, total70 web cases and51 repository cases
(1 pre-existing skip) passed. Strict Linux-platform mypy passed69 source files;
OpenAPI/generated client consistency and client typing passed. Initial web
typecheck rejected a named page export; made it internal. Initial ESLint rejected
synchronous loading-state updates from the effect; initialization now uses its
existing loading state and asynchronous results, with event-driven transitions.
No lint rule/assertion was disabled. Final receipts remain required below.

Candidate409d56b9058054eda6fc72d03f68fd3586c37af7 additionally fixes the instance
negative's omitted consent choice (dea2f117 reached73 passed/7 skipped before
that stale input failed). Expected access denial remains unchanged. Maintenance
consent INSERT/revoke UPDATE is now audited by row triggers, not just API helpers;
idempotent operations produce no duplicate events. Added explicit operator audit
and missing-choice/no-generation/no-write HTTP+unit regressions. No SQL timeouts,
permission assertions or RLS checks were relaxed.

## Implemented components and changed contracts

### Actual bounded-read regression and recovery

409d56b current profile reached81 passed/7 skipped, then actual100-row transaction
pagination on24-month salaried data hit SQLSTATE57014 at the unchanged1500ms
limit. Isolated diagnostics deliberately failed closed and were removed from
final validation source; no passing assertion masked the API-path failure.

Fresh-fixture probe2e9790a returned100 rows in134ms. Exact checkpoint e18814e
showed original1503ms/57014 and JIT-off1503ms/57014, estimated cost21 and zero JIT
functions. Thus JIT was not established as the cause and no JIT setting, function
COST, SQL timeout or global database configuration was changed. The
[PostgreSQL17 JIT guidance](https://www.postgresql.org/docs/17/jit-decision.html)
was consulted for that hypothesis; measured evidence rejected it for this case.

Controlled checkpoint613a56b: original1503ms/57014; JIT-off1503ms/57014; the same
role/scope/data/1500ms policy with a materialized authorized header page and
indexed LATERAL current-version lookup returned100 rows in193ms. The canceled
JIT-off savepoint rolled back before the bounded counterfactual, retaining the
original JIT setting. Logp011-bounded-read-diagnostic.log records only closed
cost/count/timing/state metadata, no filters, row values, SQL parameters or IDs.

The fix bounds header selection before version lookup in one statement with
explicit UUID order on both page and final result. Both relations still apply
RLS. Existing current-version/source/tenant FKs and unique keys guarantee exactly
one equally visible current version per visible header, preserving page semantics.
Detail/get remain unchanged and single-statement. A new real-PG full-pagination
test checks all24-month multi-business pages, exact complete IDs/order/counts,
no duplicates, terminal empty page and revoked sources filtered before paging.
This proves the tested bounded request path, not general analytics-scale tuning
or a captured actual inner execution-plan root cause.

- `privacy.py` / `privacy_routes.py`: closed policy/purposes, minimal own-tenant
  metadata, bounded grant/list/revoke and existing BFF generation/Origin/CSRF.
  Schema/client generated from actual API; no alternative authentication path.
- `p011_0011_privacy.py`: additive immutable consent history, partial active
  uniqueness, FOR SHARE/FOR UPDATE linearization, RLS on all eight financial
  relations and fixed-writer source guards. Account binding checks both inputs;
  allocation target Owner permission remains independent. No legacy auto-grant.
- Same migration: exact immutable consent ID/revision in worker scopes, all old
  role/tenant/Owner/membership/generation/expiry checks retained. New scopes are
  required after regrant; changing a prior binding is rejected.
- Security audit row/lifecycle triggers: consent, tenant/membership, workspace
  Owner/membership, provider namespace and worker authority changes. Closed
  actions/outcome, actual user or maintenance operator, soft target references;
  no runtime direct mutation/private operator-history read or financial payload.
- Provider gateway checks and locks consent before adapter calls; DB guards
  independently recheck before persistence. Demo activation's required explicit
  policy acknowledgment is a deliberate request-contract transition, documented
  in CLI/Make/guide; cached activation does not regrant, reset is separate cleanup.
- Privacy settings use real typed list/revoke APIs, current tenant/generation,
  no-store/stale-response suppression, local/cross-tab invalidation. AI controls
  stay unavailable. No backend financial response cache is introduced.
- Existing synthetic ledger/worker/provider fixtures explicitly grant required
  purposes; unconsented business targets remain so unless a test explicitly
  requests source use. Existing negative assertions and exact financial facts
  remain; restore additionally asserts zero inferred consents.

## Test evidence

Windows local Python3.12.13; Linux host venv3.12.3; actual API/test Docker image
pins Python3.12.16/uv0.13.12. Pinned web toolchain verified on the same owned Linux
host: Node24.22.3, pnpm10.34.9. Windows Node22.22.2/pnpm11.25.0 checks are
supplemental. Frozen dependency locks unchanged; no unrelated package upgrade.

| Check | Command / receipt | Actual result |
|---|---|---|
| Selected baseline |96-test command above | exit0,96 passed |
| Full Linux units,e22ea15 | `.venv/bin/python -m pytest -q tests/backend/unit`; p011-linux-unit-final3.log | exit0,296 passed (13.35s) |
| Privacy/claim units | `.venv/Scripts/python.exe -m pytest -q tests/backend/unit/test_synthetic_claim.py tests/backend/unit/test_privacy.py` | exit0,33 passed; independently repeated |
| Python lint | `.venv/Scripts/python.exe -m ruff check apps/api/src packages/financial-domain/src tests/backend scripts/seed-demo.py` | exit0 |
| Strict typing | `.venv/Scripts/python.exe -m mypy --platform linux --no-incremental` | exit0,69 source files |
| OpenAPI consistency | `.venv/Scripts/python.exe scripts/export-openapi.py --check` | exit0 |
| Repository/CLI tests | `.venv/Scripts/python.exe -m unittest discover -s tests/repository -q` | exit0,51 run/1 pre-existing skip |
| Local web typing/regressions | `pnpm --filter @fincopilot/web run typecheck`; `pnpm --filter @fincopilot/web run test` | exit0 each;70 tests/10 files |
| Local web lint | `pnpm --filter @fincopilot/web run lint` | exit0, no errors;1 pre-existing unused-variable warning |
| Repository hygiene | `.venv/Scripts/python.exe scripts/check_repository.py --syntax`; `git diff --check` | exit0;420 files, no findings before final metadata |
| Actual PG current/clean/recovery,e22ea15 | `sudo -n python3 scripts/verify-backend.py --isolated-only`; p011-backend-final3.log | exit0;108 current passed/20 worker-only skips (183.80s), clean1 passed, recovery1 passed; protected restore/upgrade/RLS and database-loss scripts passed |
| Actual broker/worker races,ad5ee42 | `sudo -n python3 scripts/verify-workers.py`; p011-workers-final4.log | exit0,128 passed/no skips (373.85s); actual broker, runtime entrypoint, consent races, crash/retry/redaction and owned cleanup |
| Pinned web/client/build,409d56b | frozen install, API client check/typecheck, web type/lint/test/build; p011-pinned-web.log | exit0 each;70 tests/10 files,17 static pages; frontend/client/OpenAPI identical throughad5ee42 |
| Linux infrastructure | `.venv/bin/python -m unittest discover -s tests/infrastructure -q`; p011-linux-infrastructure.log | exit0,22 passed |
| Proxmox bootstrap unit regressions | `.venv/Scripts/python.exe -m unittest discover -s infrastructure/proxmox -p test_bootstrap.py -q` | exit0,22 passed; no infrastructure provisioned |

The Windows infrastructure discovery had1 import error/12 platform skips because
fcntl is unavailable; the actual Linux22 passes above provide platform evidence.
The20 backend skips are the existing13 worker+2 worker-observability cases plus
5 new consent-worker cases, all selected by the dedicated real-worker harness.
All20 cases passed in the dedicated128-case worker run; no skip was waived.

Exact pinned web commands (all exit0; frontend/client/OpenAPI files unchanged
from409d56b through the final application/harness source):

```sh
pnpm install --frozen-lockfile --ignore-scripts
pnpm --filter @fincopilot/api-client run check:generated
pnpm --filter @fincopilot/api-client run typecheck
pnpm --filter @fincopilot/web run typecheck
pnpm --filter @fincopilot/web run lint
pnpm --filter @fincopilot/web run test
NEXT_TELEMETRY_DISABLED=1 NODE_OPTIONS=--max-old-space-size=768 pnpm --filter @fincopilot/web run build
```

`make -n test-security` confirmed the full unit→isolated backend→real worker
recipe. The actual underlying commands above ran successfully; this is not a
claim of a separately repeated Make/hosted-CI run. Test-harness total-budget
changes never waive runtime authorization, statement limits or test assertions.

Clean/recovery protects the nonce-owned synthetic checkpoint only: dump/restore
0006, upgrade/idempotence top011_0011, stable IDs/history/nulls/exact currency
totals/ACL/Owner/runtime RLS, plus zero inferred consents. Test DB loss returns
sanitized readiness503/liveness200. All owned resources cleaned; no live database,
source, realm, backup schedule or deployed financial behavior was changed.

### Broker prerequisite recovery

The first worker attempt ate22ea15 failed before tests: RabbitMQ cookie eacces;
owned resources were removed. P0-12 had recorded a prior non-reproduced boot
failure; this run captured its cause. Exact pinned image metadata shows root as
default user and entrypoint dropping server to rabbitmq UID100/GID101, whereas
CMD-SHELL health checks ran as root. Controlled isolated CLI probes printed only
metadata: root-created cookie UID0/mode400 unreadable by broker; rabbitmq-created
cookie UID100/mode400 readable. No cookie content or key was read/exported.

Test overlay now waits for a nonempty/readable server-created cookie and runs
both prior running/alarm checks as rabbitmq via its installed su-exec. Permissions,
health assertions, resource caps and internal network stay intact. Only the total
pytest worker profile budget changes240→600, justified by measured183.8s baseline
plus20 real worker cases; SQL1500/3000ms, locks and Celery20/25s limits do not change.

Shared opt-in Compose retains the inherited root-CLI startup pattern. This is an
availability risk on a fresh broker volume, not a consent/financial isolation
bypass. It was not verified/fixed on shared runtime here; the maintainer/P0-12
owner must review/fix it before shared RabbitMQ/worker enablement. No shared
worker deployment was authorized. See RISK-13; test success is not shared startup
or infrastructure acceptance.

## Acceptance evidence matrix (pre-submission; maintainer decision below)

| Criterion / task tests | Implementation and actual-path evidence | State |
|---|---|---|
| Seven security docs, threat/risk register | source inventory below; independent read-only review | ready for maintainer review |
| Scope/purpose/history/revocation; TEST-001/002 | independent tenant+Owner+purpose, new-ID regrant, direct RLS/list/object/aggregate, gateway-before-call and stale UI cases | passed |
| Worker/source revocation races; TEST-003 | exact consent binding, immutable roots, both commit orderings, real broker revoked/regrant scope | passed in actual broker/worker harness |
| Cross-user/tenant and attribution; TEST-004/005 | new privacy negatives plus accepted tenant/financial/allocation regressions; raw both-input account writer | passed |
| Sanitized errors/audit; TEST-006 | existing forced token/amount exceptions; closed receipts/errors and audit user/operator tests, append-only runtime | passed |
| Non-bypass roles/pool; TEST-007 | current SELECT policies/fixed writers, direct DML denial, verified transaction context, worker-role regressions | passed |
| No unresolved critical isolation defect | source findings resolved; independent read-only code review, actual negative/race receipts | none known in reviewed task changes; documented noncritical shared-startup risk remains |
| Required docs/evidence and source-bound acceptance | report/manifest/roadmap/handoff; maintainer decision separate | ready for review; acceptance pending |

## Security, financial integrity and limitations

No source-money/rounding/currency/classification semantics change; existing exact
facts, namespaces and single-statement detail snapshot retained. Consent never
creates tenant/source authority or admin privilege. All data/tests remain fictional;
no provider secrets/customer records/financial AI/external provider calls used.
Revocation serializes with committed effects; it does not cancel work already
authorized before its successful return or retract previously delivered data.
Uncertain client mutation responses discard views rather than assert success.

Runtime cannot directly rewrite audit history. Trusted maintenance/root operators
can administer the database; this is not tamperproof external audit storage.
Maintenance writes are truthfully attributed as operator events, not fabricated
user consent actions. Failed transactions roll back audit; durable denial events
are not claimed. General user/tenant erasure, upstream disconnect/deletion,
backup tombstone reconciliation, retention periods, production KMS/MFA/support
SLAs and external legal/commercial review remain explicit future gates. See risk
register; no customer onboarding, production migration or certification follows.

## Documentation lifecycle / downstream handoff

| Trigger | Artifact | Action / owner |
|---|---|---|
| New processing/access/audit lifecycle | seven docs/security documents + docs/management/RISK_REGISTER.md | created; P0-11 independent review |
| Privacy/retention and disabled AI decisions | proposed ADR-009/011 | created; no self-acceptance or production policy |
| Existing BFF/environment contract | ADR-008/010, SECURITY.md | compatible links/amendment; historical statuses preserved |
| Required activation acknowledgment and worker bindings | README, scripts/README, development PRIVACY/SYNTHETIC_DATA/WORKERS guides, Makefile | updated; reviewed rollout must obtain actual grants, no backfill |
| API/UI contract | actual OpenAPI, generated TS client, privacy page/gateway tests | updated together; source/API typed consistency |
| Coordination and phase planning | report, manifest, Phase0 README/ROADMAP | actual11/16 accepted;75% projected only after independent acceptance |

P0-15/16 receive source-bound consent/access/audit and race evidence. Phase1 receives
explicit whole-source-workspace scope limitations, provider/account-scope consent
and deletion/recovery reconciliation requirements. PLAN-01-001 proposes bounded
Phase1 reconciliation/task pack preparation at the projected75% milestone;
PLAN-02-001 retains N+2 currency/coverage/freshness review. These proposals require
separate planning approval; they do not authorize the next phase or another task.

## Independent pre-submission review

Read-only reviewer `/root/p011_review` reviewed application/test sourcee22ea15,
harness successorad5ee42 and the nine final metadata files. Independently checked
the remote source pins and actual Linux/PG/worker/infra/pinned-web receipts, source
equivalence and hygiene; independently repeated33 privacy/claim and5 privacy UI
cases. No unresolved P1/P2 findings remained in the task changes. RISK-13 is an
explicit non-blocking inherited shared-startup gate, not a hidden isolation waiver.

Supplemental Windows progress checks returned3 passes/1 known fcntl import
limitation; all4 passed on Linux as part of the296-unit run. Final post-commit
metadata projection verification is recorded separately in
`deployment-records/p011-final-metadata.log`, outside the repository. This review
establishes readiness for maintainer review, not independent maintainer acceptance,
deployment, security certification or permission to start another task.

## Maintainer acceptance — 2026-12-04

The maintainer explicitly stated «P0-11 принимаю» against submitted handoff
4ea4c48dd394abc6ddc9e4f96d34009a465431da, application/test sourcee22ea159 and
worker validation sourcead5ee420. This records a human decision, not agent
self-acceptance. Manifest review→completed makes Phase0 progress12/16 (75%).
Original review evidence, failed attempts and RISK-13 shared-startup gate remain.
PLAN-01-001 pack/reconciliation proposal is now due at the actual75% milestone;
Phase1 planning/implementation still requires its separate authorization.
