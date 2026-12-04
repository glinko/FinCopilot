# P0-13 — Private, sanitized observability

## Maintainer acceptance amendment — 2026-12-04

Maintainer explicitly accepted the submitted source with «принято. раскатай в
прод.» Accepted revision: `422ed73d87dbe3c37b455966dd2263bb6b9903d1`, branch
`phase-00/p0-13`. P0-13 is `completed`; accepted Phase0 progress is9/16 (56.25%).
This records the maintainer decision, not agent self-acceptance. P0-08 remains
review. Maintainer clarified the rollout target: «Обновить fincopilot.rootnode.cv,
сохранив review/synthetic». This authorizes that existing review rollout and its
necessary maintenance/recovery/verification steps; no real production profile,
bank access or customer-data enablement. Deployment evidence is recorded separately.
Original source submission and its evidence follow.

Rollout completed on2026-12-04: release review-20261204-p013-ccf448c on the
existing review/synthetic hostname, with fresh proven recovery, actual private
and normal-HTTPS authentication/metrics checks. See the
[source/image-bound publication receipt](../../review-environment/P0-13_PUBLICATION_RECEIPT.md).
This operational record does not authorize production data or a next phase.

Status: `review`; independent acceptance pending.
Base: `df231f1` (P0-12 acceptance metadata), accepted worker source `7f7dd24`.
Branch: `phase-00/p0-13`. No push, shared deployment or new phase execution.
Implementation revision: commit containing this report, resolved in Git/review
metadata rather than a self-referential hash. Continuation task fully implemented;
no active run/lease is transferred to another task. Next action: independent
source-bound review, not automatic continuation or deployment.

## Selection, baseline and pre-implementation plan
Maintainer «ок. продолжай» after the concrete P0-12 handoff is recorded in its
acceptance amendment. P0-13 is the next eligible full task: P0-03 and P0-12 accepted.
P0-08 remains review on sibling source da9e59c; no provider dependency or acceptance
is inferred. Working tree contains only preserved archive metadata; no live claim.
Reused accepted request UUID/error boundary, private dependency health, typed JSON
worker envelope, narrow scoped SQL writer and actual worker/broker test harness.
Current API uses safe strings, worker discards message/exception content. No
metrics listener, structured trace context or monitoring dashboard exists.

Plan before code:
1. Closed telemetry field/operation/error allowlist, fresh server request/span IDs,
   opaque correlation keys, context reset and JSON formatter ignoring raw third-
   party messages/args/exceptions. Preserve public error/API contracts.
2. Prometheus-compatible custom registry: bounded operation/outcome/dependency
   labels, request/task durations, explicit unknown/stale health and worker queue
   observations. No identity/tenant/path/merchant labels or external exporter.
3. Separate opt-in private metrics listener, never a public API route. Support
   actual prefork child aggregation, protected ephemeral metric files and parent
   lifecycle/queue health; preserve worker authority and idempotency semantics.
4. Local collector/dashboard definitions, safe local view and telemetry runbook.
5. Unit privacy/cardinality/correlation tests and actual PG/RabbitMQ API→worker,
   dependency/worker loss, metrics network/privacy regressions. No fake exporter.

Baseline evidence on accepted012:196 Linux units,78 PG/RabbitMQ cases,65 baseline
DB cases plus clean/recovery/stopped-DB,51 safety checks; those are historical
accepted evidence, not new013 runs. New checks must be recorded against this source.
No applied migration/financial DTO/permission or public OpenAPI change planned.

## Documentation impact
Required: telemetry allowlist/privacy contract, observability runbook, local
monitoring config/dashboard, README/worker/scripts docs and manifest/report/roadmap.
Record the P0-11 threat-model seam in its existing security conventions; do not
invent a completed threat model or change consent/source permissions.

## 50% rolling-wave assessment
Verified progress:8/16 accepted (50%), excluding P0-08 review. Review013 would project
9/16, not accepted. Assessed Phase1 sections1.1,1.5–1.9 and approved CR amendment:
scope is substantial but still Proposed/specified, unreconciled, without a task pack.
Existing PLAN-01-001 needs a separately authorized reconciliation/planning run:
replace provisional identity examples with accepted tenant/config/source contracts,
map real provider rights/capabilities (P0-09 pending), durable cursor+event ordering,
consent/revocation/deletion and worker service scope. Synthetic012 is not permission
for bank jobs. Prepare traceable pack by75%; no Phase1 execution now.
N+2 Phase2 financial analytics remains provisional: preserve currency separation,
coverage/freshness/removed-source rules and deterministic calculations; PLAN-02-001
remains the review owner. Phase3 draft and4–8 concepts stay unchanged.013's telemetry
fields are technical, not provider coverage or financial-health facts.

## Implemented scope and reconciliation

Compatible adaptation: task permits an approved local-compatible setup instead
of OpenTelemetry. Use pinned prometheus-client0.26.0 with an explicitly scoped
registry and internal trace context; no exporter/backend or SaaS deployment.
Existing JSON envelope, server request UUID, readiness deadlines, public API and
worker authorization/durable execution are reused. No financial logic, schema,
migration, consent/tenant grant, original source fact or frontend UI changed.

New telemetry/events.py owns closed event enums, server-generated context and a
formatter/filter that never reads arbitrary library messages, names, args,
extras or exceptions. JSON has9 documented fields. API CLI configures it before
serving; Celery logging setup uses the same allowlist. Authentication errors use
fixed codes. RequestContextMiddleware records outcomes/durations and resets
context; ErrorBoundary preserves sanitized error responses. Worker publish
propagates the active server correlation UUID in the existing envelope. Logs
link API/worker by opaque namespaced hash; no wire UUID in worker logs, no scope
or customer labels. This is technical correlation, not a tracing SaaS or access
right. It does not claim that hashing anonymizes customer identifiers.

New metrics.py/server.py expose operation/outcome attempt counters, fixed-bucket
durations, unknown/down/ready dependencies with actual observation timestamps,
parent heartbeat, ready queue counts and consumers. No default process collectors.
Telemetry collection failures do not change committed effects/request outcomes.
WorkerMonitor performs bounded actual broker queue observations, records unknown
counts on failure and hosts its own private listener after prefork startup.
Counters aggregate child mmap files; mostrecent gauges avoid PID labels. Owned
0700 ephemeral directory, exclusive lease, link/file validation and selective
known-file cleanup fence concurrent parents without recursive deletion. No
financial files or database are cleaned. Metrics reset at parent restart.

Separate listener is opt-in/default loopback; root Compose uses private9001
without a published port or gateway route. /metrics on main API stays404 and
OpenAPI is unchanged. Local view CLI rejects credentials/non-loopback/query/
fragment URLs, proxies, redirects and oversized responses; emits null/false on
failure. Prometheus/alert YAML and6-panel Grafana JSON are definitions only; no
collector/Grafana service provisioned or deployed. Development alert targets are
documented, not production SLAs.

Changed groups: API app/CLI/error/auth/readiness hooks; worker transport/runtime;
new telemetry package; dependency+lock; Compose private configuration; monitoring
definitions/local view; unit and actual-worker tests; harness source audit;
README/API/scripts/worker/phase docs, telemetry security/runbook and roadmap.
Acceptance metadata correction: progress-public.json now records the already
accepted P0-12 source, matching manifest/report. Progress tests expect8/16 and
reopen the latest accepted leaf so an accepted dependent is never retained on
an invalidated prerequisite. The exporter/consistency checks were not relaxed.

## Validation environment and failure record

Windows Python3.12 workspace: targeted telemetry/worker tests; all typed API+
financial-domain source included in mypy (54 files). Invoking mypy with only
apps/api/src omitted the workspace domain package and produced9 import-untyped
errors; the configured full-workspace invocation passes. `uv` is not on this
PowerShell PATH; use the installed module or .venv executables. Windows cannot
run existing Linux-only fcntl/O_NOFOLLOW portal/infrastructure checks; those run
on Linux. No skips are used as passing Linux integration evidence.

Existing authorized VM accessed by SSH key; no credential copied into source.
Validation checkout /srv/fincopilot/p013-validation-20261203-a1 is separate from
dirty /srv/fincopilot/source and live review stack. A real base Git bundle is
loaded for source-snapshot regressions. Test source is SHA256-audited; text is
LF-normalized in transfer. Python3.12.3/uv0.13.12 on host; Docker test target uses
pinned Python3.12.16. Existing PG17.12/RabbitMQ4.4.1 image digests are unchanged.
Fresh synthetic credentials, nonce-owned tmpfs containers/private network,
existing compact-VM verification lock and scoped cleanup; no shared .env read.

Preserved failures, not counted as passes:

- Initial Linux units:4 failed/201 passed because P0-12 acceptance had not reached
  the separate public progress metadata. Corrected the factual metadata and
  expected percentage. Intermediate test then correctly rejected reopening
  P0-07 with completed P0-12 depending on it; fixture now reopens P0-12 instead.
- First isolated worker integration attempt:1 failed/14 passed, existing
  concurrent-import case reached the fixed3-connection pool's0.50s wait limit.
  No production pool/timeout/financial assertion was changed. Next run passed
  this test; the load-sensitive failure remains documented for P0-02/P0-14.
- Second attempt:1 failed/58 passed, normal runtime-stop assertion observed a
  requeued message after commit. Test helper sent TERM to the entire process
  group, killing the child before ACK. Changed only the helper to terminate the
  Celery parent for warm shutdown; bounded group SIGKILL remains the fallback.
  Runtime late-ACK/crash semantics and dedicated crash-redelivery test remain.

## Final test evidence

Commands below ran in the validation checkout unless marked Windows. Each final
row exited0; failures above are retained separately. Artifacts are retained in
that checkout and local ignored artifacts/p013-*.log; no hosted CI/PR claimed.

| Command / artifact | Exit | Actual result |
|---|---|---|
| `.venv/bin/python -m pytest -q tests/backend/unit tests/infrastructure tests/repository infrastructure/proxmox` / all-unit-final.log |0|259 passed,23 subtests,12.37s; includes208 backend units and all12 telemetry cases on Linux; no skipped Linux prefork check |
| `.venv/bin/python scripts/verify-workers.py` / worker-validation-warm-shutdown.log |0|80 passed,196.56s; actual ordinary CLI/prefork/PG/RabbitMQ,2 observability cases, log checks, installed worker+telemetry source audit and nonce cleanup |
| `.venv/bin/python scripts/verify-backend.py --isolated-only` / backend-validation.log |0|65 passed,15 worker-only skips in baseline; clean1/recovery1 passed; protected0006 dump/restore→p012_0009 owner/ACL/history/amount/null/RLS/idempotence passed; stopped PG ready503/health200; cleanup passed |
| `.venv/bin/mypy --platform linux` |0|54 typed API/domain source files, no issues |
| `.venv/Scripts/ruff.exe check apps/api/src packages/financial-domain/src tests/backend scripts/telemetry-view.py` (Windows) |0|All checks passed; same source used by Linux validation |
| `/home/fincopilot/.local/bin/uv lock --check --offline`; frozen workspace sync |0/0|69 pinned packages resolved; only prometheus-client added, no unrelated upgrades |
| `.venv/Scripts/python.exe -m pytest tests/backend/unit/test_telemetry.py tests/backend/unit/test_worker.py tests/backend/unit/test_api.py tests/backend/unit/test_identity.py -q` (Windows) |0|53 passed,1 Linux-only multiprocess skip; that case passes on Linux above |
| `.venv/Scripts/python.exe scripts/export-openapi.py --check` (Windows) |0|Actual backend schema unchanged |
| `.venv/Scripts/python.exe scripts/check_repository.py --syntax`; `git diff --check` (Windows) |0/0|Repository hygiene/syntax/secret heuristics and whitespace passed; not security certification |
| Local normalized runtime/test SHA256 manifest vs remote checkout |0|78 source/config/integration/harness files match; no drift |
| YAML safe-load manifest unique IDs/paths/statuses/dependency DFS; new documentation link check |0/0|16-task graph valid,8 accepted; both new runbooks' local links resolve |

The baseline's15 skips require the dedicated worker credentials and are all
exercised in the80-case worker run; none is waived. No frontend behavior/schema
changed, so no new frontend build/browser or hosted identity deployment test is
claimed. Existing auth semantics retain unit and real tenant/financial API DB
regressions. Dedicated make test-security remains P0-11-owned/unavailable; actual
negative authorization, financial integrity and telemetry privacy checks above
were executed. Grafana/Prometheus definitions parse and private target/public-port
constraints are tested; no running hosted dashboard/promtool validation is claimed.

## Contracts, rollback and security review

No migration; current head p012_0009 and protected recovery remain applicable.
Rollback uses the matching reviewed prior application image/config; no financial
data migration or reset. Metrics may be disabled via FINCOPILOT_METRICS_ENABLED=0;
ephemeral observations reset on restart. Keep the worker directory/port unique.
No automatic source acceptance, branch integration, publication or deployment.

Money, allocations, RLS, tenant/source consent and non-bypass worker service scope
are unchanged and covered by real DB regression cases. No customer records, bank
credential, LLM/API key or external telemetry account is needed. Structured
technical trace IDs are operator-only and confer no tenant access. No raw body,
header, query, exception or scope identity is retained by telemetry; metric
labels have closed vocabularies and no identifiers, including hashed identifiers.
Health and attempt counts are explicitly distinct from financial correctness,
durable effects, coverage, consent and financial-data freshness.

## Documentation lifecycle and handoff

| Trigger / action | Document | Status / owner |
|---|---|---|
| New diagnostic/privacy boundary: create contract | docs/security/TELEMETRY.md | Implemented; P0-11 integrates T-016/WL-25 into final threat model |
| Local metrics/configuration/troubleshooting: create runbook | docs/development/OBSERVABILITY.md | Implemented; no hosted monitoring claim |
| Actual capabilities and commands: update | README, apps/api/README, scripts/README, docs/development/WORKERS.md | Implemented within task |
| Acceptance/phase progress and lookahead: synchronize | progress-public.json, phase README/manifest/report, ROADMAP | Factual state; P0-13 acceptance pending |
| New local collector/dashboard/alerts | infrastructure/monitoring/* | Reproducible definitions; no new deployment |
| Mandatory final threat-model integration | Existing P0-11 specification / security handoff above | Deferred to its owning task, no invented completed threat model |
| Existing financial/tenant contracts | ADR-014, financial/workspace/source contracts | No semantic change required |

Required in-scope documentation is supplied. P0-11 receives event/metric
allowlists, private access/linkage/cardinality/staleness risks and redaction
evidence; P0-14 must run actual worker+baseline checks and validate monitoring
definitions before any rollout; P0-15/16 must validate approved integration and
endpoint visibility. New local Prometheus/Grafana deployment, log retention,
tenant-visible logs or external export require separate review/authorization.

| Proposal | Evidence / gap / next action | Status / owner / timing |
|---|---|---|
| PLAN-01-001 | Actual8/16 reaches50%; Phase1 proposed spec has no reconciled baseline/pack. Reconcile tenant/source/config/service scope, provider evidence, consent and durable cursor/events; propose traceable pack | Proposed bounded documentation run; maintainer authorization; pack by75%, no Phase1 coding |
| PLAN-02-001 | N+2 provisional analytics still depends on unverified Phase1 contracts. Preserve currency/coverage/freshness/removal boundaries and deterministic calculation scope | Lookahead recorded, proposal remains; reassess with canonical/event evidence or material change |

Current accepted count8/16 (50%). If P0-13 is independently accepted:9/16
(56.25%), not75%. No denominator or phase-approval policy changed. Planning gaps
are non-blocking future work, not permission to start another task.

## Acceptance traceability

| Requirement | Evidence / reviewer focus |
|---|---|
| P0-13-TEST-001 | Real API request through fixture-only scoped publish to ordinary prefork runtime; stored correlation matches fresh server request; opaque API/worker trace linkage and separate spans |
| P0-13-TEST-002 / T-016 | Message/name/args/extra/traceback secret canaries; API body/header/query/error regressions; worker runtime log credential/rejected-payload checks; fixed503 collector failure; no external exporter |
| P0-13-TEST-003 | Unknown/degraded dependency gauges and existing actual stopped-DB readiness/liveness scenario; actual stopped-worker listener unavailable, target loss is not fake zero |
| P0-13-TEST-004 |50 arbitrary request IDs/paths/query values leave metric series set constant; closed label rejection; actual prefork metrics exclude tenant/scope/op/trace/request/PID labels |
| P0-13-TEST-005 | Main API metrics404/absent OpenAPI; separate exact-path listener and fixed failure responses; Compose service/private-network/no-host-port assertions; real private runtime/local view |
| Local monitoring view | Actual CLI/API/worker summaries plus six-panel Grafana definition and local Prometheus/alert YAML; no hosted collector/Grafana acceptance asserted |
| WL-25 / financial boundaries | Operator-only technical events/metrics; no customer/tenant/source labels or dashboard filters; no authority bypass or financial/consent semantics changed; real RLS/service-scope regressions |
| Independent acceptance | Pending; reviewer must inspect actual source revision and retained failed/successful test evidence. Implementer does not mark completed |

## Remaining limitations and review handoff

| Item | Impact / owner / next action |
|---|---|
| Compact-VM concurrency pool timeout | One observed failure before telemetry/worker cases; subsequent run passed it. P0-02/P0-14 retain diagnostics and investigate if reproduced; no capacity/timeout change made |
| Private endpoint trust | No tenant authentication on metrics; operator keeps listener/network/dashboard private. P0-15/16 revalidate any actual approved deployment |
| Observation resets/staleness | Ephemeral counters restart, broker counts exclude in-flight messages and API health is last readiness observation; use target/check timestamps and durable ledger appropriately |
| Final threat model / retention | P0-11 owns consolidation; no customer-visible logs or external processing authorized |
| Review source separation | P0-08 remains review on sibling source da9e59c; no integration/acceptance or downstream provider readiness inferred |

No new credentials required. Existing GitHub authentication and computer SSH key
suffice for authorized local work/isolated validation. Do not request bank, LLM,
production or external APM credentials for this task. Stop after this one task;
no next task, phase, push, merge or deployment follows automatically.
