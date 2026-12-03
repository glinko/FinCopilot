# P0-03 — Backend Foundation

| Field | Value |
|---|---|
| Phase | 0 — Product & Technical Foundation |
| Status | Proposed; implementation not verified |
| Criticality | High |
| Source | [PHASE_00_FOUNDATION.md](../../phases/PHASE_00_FOUNDATION.md), sections 0.5–0.7, 0.13–0.14 |
| Hard dependencies for acceptance | P0-01, P0-02 |
| Start dependencies | P0-01, P0-02 |
| Review required | Yes |

Follow the shared [Execution Protocol](../EXECUTION_PROTOCOL.md) and [Report Template](../IMPLEMENTATION_REPORT_TEMPLATE.md). The existing repository may differ from this specification; reconcile before implementing and do not silently weaken invariants.

## 1. Objective

Build a typed FastAPI application with stable configuration, persistence, health and API conventions.

## 2. Context and dependency readiness

Read PROJECT_VISION, Phase 0, AGENTS.md (where present), relevant ADRs and accepted dependency reports. Hard dependencies must be verified before acceptance. Start dependencies permit preliminary work only; cross-cutting tasks must return for final integration review. P0-09 sandbox exceptions require explicit approval, not a fictional pass.

## 3. Pre-implementation audit

Inspect Python package boundaries, infrastructure config, migrations and existing API. Determine supported runtime and compatible FastAPI/Pydantic/SQLAlchemy/Alembic versions; document choices.

Record base revision, baseline checks, existing implementation, gaps, reuse and proposed deviations before editing code.

## 4. Functional requirements

- Create app factory, typed environment settings with fail-fast validation, dependency injection, DB session lifecycle and transaction boundaries, migration tooling and versioned routers under /api/v1.
- Implement /health (liveness without DB dependency) and /ready (bounded dependency checks, sanitized response). Define standard errors, request IDs, pagination limits, UTC/timezone policy, exact monetary serialization and OpenAPI conventions.
- Create initial migration mechanism and runtime/migration role separation. Financial schemas belong to P0-06/07/11; do not duplicate their tables.
- Provide generated TypeScript API client workflow with deterministic generation and contract drift check. Stub unavailable endpoints explicitly, never return fabricated successful data. Set restrictive CORS and safe error handling.

## 5. Technical requirements and architecture constraints

Use the Phase 0 modular monolith and accepted ADRs; prefer existing interfaces and pinned dependencies. All changes must satisfy the task-specific requirements above, shared execution protocol, and existing security and financial invariants. Use explicit types, bounded inputs and deterministic tests. Where names or paths differ, document the mapping rather than duplicating components. Do not introduce production integrations or future-phase features.

## 6. Implementation steps

1. Scaffold package and dependencies, app factory and typed config.
2. Wire SQLAlchemy and Alembic to dev database and define session commit/rollback behavior.
3. Implement health/readiness, error envelope, request ID and versioned API router.
4. Generate OpenAPI/client, add unit and integration tests, verify clean migration and startup.

## 7. Deliverables

API package, pinned dependencies and lockfile, DB/migration configuration, API conventions and generated client or reproducible generator, tests.

## 8. Security requirements

Do not expose stack traces, connection strings or config in API responses. Parameterized SQL, bounded pagination, explicit CORS allowlist, least-privilege runtime DB access. No unauthenticated financial routes.

## 9. Test scenarios

| Test ID | Scenario | Expected result | Evidence status |
|---|---|---|---|
| P0-03-TEST-001 | Start with valid config | Health and readiness return expected success | Pending |
| P0-03-TEST-002 | Stop test database | Liveness remains healthy; readiness reports sanitized failure | Pending |
| P0-03-TEST-003 | Start with missing required secret/URL | Startup fails without printing secret | Pending |
| P0-03-TEST-004 | Force exception in DB transaction | Changes rolled back | Pending |
| P0-03-TEST-005 | Generate client twice from same schema | Identical output; schema drift detectable | Pending |

Execute relevant existing regression checks in addition to these cases. Record exact commands and outcomes in the task report. Pending evidence is not a passing test.

## 10. Acceptance criteria

- [ ] FastAPI starts and connects to infrastructure.
- [ ] Liveness/readiness semantics tested.
- [ ] API conventions and typed client workflow documented and reproducible.
- [ ] Migrations run on clean database using appropriate role.
- [ ] Errors and logs expose no sensitive configuration.
- [ ] Task report documents actual implementation, evidence, deviations, known limitations and handoff.
- [ ] Reviewer accepts the change against the current repository revision.

## 11. Out of scope

OIDC workflows (P0-05), financial schema (P0-07), bank adapters, analytics.

## 12. Documentation and ADR updates

ADR-002, ADR-004, docs/api API conventions; README commands.

## 13. Completion report and handoff

Create `reports/P0-03_REPORT.md` using the shared template. Record implemented and deferred work, actual test results, migration considerations, security review and unresolved blockers. Do not mark completed until reviewed.

P0-04/05/06/07/12/13 receive app factory, DB session contracts, error model, routing and OpenAPI generation.

Do not automatically start another task.

## CR-0001 approved amendment — 2026-12-02

Authority: [approved scope](CR-0001_APPROVAL.md) and [ADR-014](../../decisions/ADR-014-tenancy.md). Original requirements/test IDs remain mandatory.

Add explicit tenant/membership/safe-settings roots, verified tenant+actor transaction context and narrow bootstrap/config reads, active lifecycle/version checks, fail-closed missing context, non-bypass RLS and pool/lifetime tests. Publish additive primitives/metadata beside preserved legacy workspace helpers; do not claim full financial isolation before P0-06/07. Only operator-managed synthetic enrollment/config writes; no admin financial access. WL-01/10 foundation tests; full integrated financial assertions remain P0-07 gates.
