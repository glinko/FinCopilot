# P0-03 — Backend Foundation Report

Status: `completed`. Maintainer accepted P0-03/P0-04 in chat on2026-12-02 UTC:
«Принял. Продолжай». Reviewed aggregate167-file source manifest digest:
`17d1dc698d0426435dc63aea149433c3b31c6c87a1e67114a452c17679847e06`.
The original125-file P0-03 review snapshot and unchanged API code/lock were also
verified. Private immutable review/acceptance manifests are retained outside Git.
The historical submission evidence below is preserved; no commit is invented.
Base HEAD:`13853e0fe993e641083920753cc0eac24c24d9b6`.
Branch:`phase-00/p0-03`; source `C:/Users/user/FinCopilot`, VM checkout
`/srv/fincopilot/source`. Implementation commit pending (author identity unset).

## Audit, selection and continuation checkpoint

Maintainer continuation after the P0-02 review handoff accepts its recorded
90-file source manifest and authorizes the next task. P0-01/P0-02 dependency
reports and real VM configuration/status were checked. On06:22 UTC all five
containers were healthy, MemAvailable2755MiB, root free about14GiB. Existing
P0-02 source/archive and index/worktree patches were preserved privately before
starting this branch. No other task/agent owns these changes.

Reuse root uv/pnpm workspaces, pinned toolchain, Docker stack, runtime/migration
roles, protected environment and source-sync guards. API/client packages and
application migration history did not exist. Existing39 tests and live protocol/
persistence evidence are the dependency baseline. No existing financial schema
is migrated or replaced. Phase0 specifications, protocols, ADRs, documentation
lifecycle, roadmap and downstream task boundaries were inspected.

## Plan and scope

Implement a Python3.12 FastAPI package, validated synthetic-only settings,
asynchronous SQLAlchemy/psycopg sessions with explicit commit/rollback boundaries,
Alembic metadata baseline, safe request/error/CORS handling, independent liveness
and bounded readiness. Use Redis as the other current API dependency; broker and
OIDC are unused until their owning tasks. Add only explicit unavailable stubs,
serialization/pagination/UTC contracts and offline OpenAPI/TypeScript generation.
Build a non-root API image and integrate it through the existing private gateway.

Pin compatible verified dependencies in root locks. Test real clean migrations,
rollback and DB loss on isolated disposable PostgreSQL/Redis containers, not the
shared identity/development database. Verify runtime role, no credential/error
leakage, deterministic client/drift detection and compact resource headroom.
No financial tables, authentication workflow, provider or second task is included.

## Documentation impact assessment

| Trigger | Required action | State / owner |
|---|---|---|
| API/config/session contracts | API README, docs/api conventions and development backend runbook | Done; actual interfaces and unavailable flows documented |
| Architecture/persistence | Proposed ADR-002 and ADR-004 | Done; independent decision review required |
| Build/migrate/client commands | Root README, Makefile, workspace/client/infrastructure docs | Done; demo/reset targets remain explicitly unavailable |
| Dependency acceptance / progress | P0-02 report, manifest, ROADMAP | Acceptance recorded; P0-03 in review |
| Compact resources | This report and existing P0DOC-002 | Measured below; formal register remains P0-11 |
| Product/security/domain requirements | Vision, AGENTS, original phase and protocols | Preserve unchanged; no financial semantics added |

## Rolling-wave planning

Phase0:2/16 accepted;3/16 projected only if P0-03 is independently accepted.
No50%/75%/closure milestone. Phase1 detailed baseline and Phase2 draft remain
future planning under PLAN-01-001/PLAN-02-001; no new pack or phase is authorized.
P0DOC-001 remains before UI/product choices, P0DOC-002 receives measured evidence
before P0-11. No new optional document proposal or scope change is needed.

Required documentation is complete for this task. Root setup, package/workspace,
infrastructure, tests and API conventions now match actual behavior. No original
vision/financial/security requirement or execution protocol was rewritten. No new
optional document proposal; P0DOC-001/002 remain with their existing owners.

## Implemented components and versions

- `apps/api`: real typed FastAPI factory and separate guarded migration CLI,
  asynchronous SQLAlchemy session lifecycle and packaged Alembic baseline.
  Runtime exposes liveness/readiness/meta/schema plus explicit501 stubs only;
  there is no authenticated user, workspace, financial record or bank workflow.
- Validated synthetic-only settings with masked secret URLs, fixed development
  hosts/roles/database, explicit CORS, independent transaction boundaries and
  bounded readiness. Sanitized application errors and fresh server UUIDs never
  reflect caller credentials, validation inputs, raw exceptions or SQL URLs.
- Non-root read-only runtime Docker image, API on the private bridge, a separate
  tools-profile migration job and gateway loopback18000. PostgreSQL/Redis/OIDC
  retain their existing isolation; no Portal/public route or shared service changed.
- `packages/api-client`: openapi-fetch wrapper, actual generated OpenAPI/types,
  offline deterministic generation, two-level drift checks and TypeScript
  positive/negative compile assertions. No speculative financial API types.
- Backend unit/integration tests and an operator-invoked disposable-stack
  verifier; existing repository/VM/bootstrap/stack safety checks retained.

Official package metadata was checked for compatibility before pinning. Python
dependencies: FastAPI0.165.0, Pydantic2.14.4, pydantic-settings2.16.3,
SQLAlchemy2.1.9, Alembic1.20.1, psycopg/binary3.3.9, Uvicorn0.55.0, Redis client8.2.0.
Test/tools: httpx0.29.0, pytest9.2.0, pytest-asyncio1.5.0, Ruff0.17.6, mypy2.4.1.
Client: openapi-typescript7.13.0, openapi-fetch0.17.0, compatible TypeScript5.9.3.
Root uv.lock resolves43 packages with integrity hashes; pnpm uses its shared
frozen lock. Build backend uv_build0.13.12. Runtime base Python3.12.16 slim-bookworm
and uv0.13.12 images were inspected from official registries and pinned by digest.
Native operator Python3.12.3 and Node/pnpm/uv pins are preserved.

## Persistence, migrations and recovery

The first revision is `p003_0001`, containing only migration metadata protection.
It creates no financial/identity domain table. The migration role upgrades under
an advisory transaction lock after verifying environment/instance/role, with
bounded connection/statement/lock waits. Runtime DML on `app.alembic_version` is
revoked; SELECT remains available for readiness. Packaged migration head is
discovered from the shipped history, so readiness checks the actual installed
head rather than assuming the initial revision forever.

Runtime `get_session`/`session_scope` roll back uncommitted work and close the
session. Explicit `async with session.begin()` must finish before returning
successful responses. Actual PostgreSQL tests prove rollback on an exception,
successful commit and rollback when teardown sees uncommitted work. No ORM
`create_all`, SQLite substitute, live database reset or generic schema deletion
is introduced. Future schemas require reviewed migrations with their data and
recovery evidence. The standalone Alembic environment refuses unguarded execution.

`make down` preserves named volumes. Runtime rollback may deploy a reviewed prior
image only when compatible with the current schema; do not downgrade/delete data
to make health green. The metadata-only baseline is idempotently applied to the
live synthetic development DB using the migration job. Future domain rollback
or forward-fix strategy must be reviewed with each migration.

## Actual test evidence

Final successful commands returned exit0 unless the negative result is explicitly
specified. Tests use synthetic identities/markers only; no credentials or tokens
are stored in source/test fixtures/logs.

| ID / check | Actual command or method | Result |
|---|---|---|
| P0-03-TEST-001 | `make build`, `make up`, `make migrate`; real gateway HTTP requests and isolated PostgreSQL/Redis tests |API healthy; `/health`, `/ready`, `/api/v1/meta`200 with request IDs; runtime connects using app role |
| P0-03-TEST-002 | `make test-integration` stops only its randomly named test PostgreSQL, then runs `check_database_down.py` |Readiness bounded503 with static sanitized envelope; liveness remains200; live development/identity DB never stopped |
| P0-03-TEST-003 | Unit subprocess executes real CLI with missing settings and unsafe URL containing synthetic canary |Exit2, no listener, URL/secret/traceback absent from stdout/stderr |
| P0-03-TEST-004 | Isolated actual PostgreSQL transaction tests through session_scope |Exception rolls back; explicit successful transaction commits; uncommitted teardown rolls back; owned probe removed |
| P0-03-TEST-005 | Actual offline schema+client generation repeated twice and compared SHA256; independent private drift fixtures |Both outputs byte-identical; changed backend schema and added TypeScript schema route each rejected by check CLI/exit1; real source remained unchanged |
| Clean migration and role boundary | Disposable test fixture with zero app tables, guarded migration repeated; runtime UPDATE of version table attempted |Actual baseline/idempotence pass; app identity cannot forge version; wrong instance guard rejects migration |
| Full local checks | `make verify` on VM |71 tests passed:39 existing safety/foundation +32 backend units; Ruff, strict mypy11 files, both frozen offline locks, TypeScript compile and contract drift checks passed |
| Real DB integration | `make test-integration` |4 pytest integration tests passed in3.84s plus separate stopped-DB check; owned test containers/network/private env cleaned |
| Infrastructure regression | `make verify-infra` after API deployment |Actual roles/auth/OIDC/PKCE/signature, six active-container health/bindings, default-vs-tools profile and credential separation, real restart/marker persistence, guarded unavailable reset passed |
| Network/access | Known VM LAN ports5432/6379/5672/8000/8080/9000/18080/18000 tested from control host; temporary owner-key dual SSH tunnel |No direct LAN port accepted a connection; API health/ready/meta and canonical OIDC discovery succeed through tunnel; temporary tunnel closed |
| Redaction/request/CORS/transport | Backend unit tests, real CLI and HTTP |Unknown exceptions/validation values do not leak; request UUIDs match body/header; untrusted origin denied; exact decimal-string and aware UTC serialization/limits verified |

The test-image build initially selected only the member's dependencies and omitted
root dev tools, producing `No module named pytest`. It was corrected to frozen
`--all-packages` for the **test** image; runtime still excludes dev dependencies.
Cleanup removed that failed run's owned resources, preserving live services.
The infrastructure verifier initially expected tools-profile services in the
default Compose catalogue; it now verifies the two views explicitly. The final
full real verifier passed. These failed attempts are not counted as passes.

Initial TypeScript7 conflicted with openapi-typescript's declared5.x peer range;
it was replaced with verified5.9.3 and the final lock/compile are compatible.
Tests report one upstream Starlette deprecation warning for its supported httpx
adapter (httpx2 is the proposed successor). It is not hidden or labelled a test
failure; the pinned adapter and real current ASGI tests pass. Future test-client
upgrades need compatibility evidence, not warning suppression.

No CI/PR, frontend browser, production bank/provider, full authentication,
workspace/RLS or financial correctness result is claimed. P0-05/06/07/11 retain
their own mandatory security/domain evidence. Broader `test-security`, demo seed
and reset remain unavailable; foundation tests do not waive those requirements.

## Security and privacy review

Only the API app/cache secrets reach the runtime; only migration configuration
reaches its short-lived job. Both reject non-synthetic targets/roles. Admin and
identity credentials are not injected into API. The test harness generates new
independent secrets and a separate internal network/project, binds no host port,
uses tmpfs DB/cache data and checks per-run ownership before stop/cleanup. It
does not reset or stop live PostgreSQL, reuse its data volumes or connect to a
production endpoint. It never prints secret-bearing expanded Compose output.

Settings read environment only (no implicit dotenv). CLI catches configuration
and operation failures without raw values/tracebacks. Runtime access/SQL/driver
diagnostic logging is disabled; the error boundary logs only a static event and
generated request ID. The actual request/CORS/error/serializer contracts and
limits are in `docs/api/CONVENTIONS.md`; no authentication or rate-limit policy
is fabricated. OIDC stays in its owning task; unavailable routes return no data.

No live financial record, production credential, money movement, external AI
processing, paid resource, GPU manager or unrelated project test was involved.
The4GiB/20GiB allocation, owner-deferred backups, SSH/UFW and shared Portal/host
policies remain unchanged.

## Resource evidence and limitations

After the verified full-stack restart, observed Docker memory:
API71.63MiB, gateway9.309MiB, Keycloak418.8MiB, RabbitMQ113.5MiB,
Redis7.039MiB, PostgreSQL28.06MiB. API cap256MiB; six-service total caps2496MiB
and4vCPU aggregate quota. Guest MemAvailable2631MiB, no swap; root filesystem
available12,678,651,904 bytes (about11.81GiB). Docker showed8 images/6 active,
2.206GB image storage,1.134GB build cache and3 retained named volumes/79.7MB.
The point CPU sample caught RabbitMQ's periodic diagnostic burst; it is not a
throughput/latency benchmark or a promise of concurrent capacity.

During the isolated test run another sample still had2548MiB available. This
demonstrates sequential API/dependency/build/test feasibility at the chosen size,
not frontend/worker/concurrent-load capacity. P0-04/12 must measure their actual
workloads; P0-11 consolidates P0DOC-002. No OOM event was observed. No global
image/cache prune, resize, backup or shared-service change was performed.

## Acceptance mapping and handoff

| Criterion | Evidence / state |
|---|---|
| FastAPI runs and connects |Actual private runtime, healthy HTTP/ready and real app-role/cache checks |
| Independent liveness/bounded readiness |Unit timeout and actual stopped isolated PostgreSQL scenario |
| Typed conventions and reproducible client |Contracts document, exact-value/UTC tests, both generation/drift checks and TypeScript compilation |
| Clean migrations / correct identity |Actual empty isolated DB, repeated upgrade, guarded live job, role/version-table write denial |
| Sensitive error/log/config boundary |Real CLI negative cases and request/exception/validation tests; no secret-bearing output |
| Required documentation/report |Root/package/API/infrastructure/development docs, Proposed ADR-002/004, manifest and roadmap synchronized |
| Independent review |Pending; implementing agent does not accept its own work |

P0-04/05/06/07/12/13 receive the factory, explicit session contract, safe errors,
versioned routing, actual OpenAPI/client, separate migration/runtime settings and
readiness semantics. Frontend can consume foundation metadata and explicit
unavailable states; it must not present successful user/workspace/financial flows.
Future HTTP methods/CORS/session modes require their owning implementation/review.

Commit metadata is still pending legitimate Git author configuration; no identity
was invented and no push/PR/remote settings change occurred. Final source is
checkpointed by a per-file manifest outside Git; review must identify that actual
snapshot. P0-03 remains in review, not completed. Under the maintainer's ongoing
phase-completion goal, P0-04 is independently eligible through accepted P0-01;
tasks requiring accepted P0-03 must wait for independent acceptance. Phase1 has
not been started or authorized by this report.
