# P0-02 — Development Infrastructure

| Field | Value |
|---|---|
| Phase | 0 — Product & Technical Foundation |
| Status | Proposed; implementation not verified |
| Criticality | High |
| Source | [PHASE_00_FOUNDATION.md](../../phases/PHASE_00_FOUNDATION.md), sections 0.5, 0.12, 0.14.3 |
| Hard dependencies for acceptance | P0-01 |
| Start dependencies | P0-01 |
| Review required | Yes |

Follow the shared [Execution Protocol](../EXECUTION_PROTOCOL.md) and [Report Template](../IMPLEMENTATION_REPORT_TEMPLATE.md). The existing repository may differ from this specification; reconcile before implementing and do not silently weaken invariants.

## 1. Objective

Provide reproducible synthetic-only development infrastructure with explicit network and secret boundaries.

## 2. Context and dependency readiness

Read PROJECT_VISION, Phase 0, AGENTS.md (where present), relevant ADRs and accepted dependency reports. Hard dependencies must be verified before acceptance. Start dependencies permit preliminary work only; cross-cutting tasks must return for final integration review. P0-09 sandbox exceptions require explicit approval, not a fictional pass.

## 3. Pre-implementation audit

Inspect host/container architecture, Compose version, occupied ports, existing volumes, dependency versions and available resources. Check existing Makefile and environment conventions; never reset an existing database.

Record base revision, baseline checks, existing implementation, gaps, reuse and proposed deviations before editing code.

## 4. Functional requirements

- Compose services for PostgreSQL, Redis, RabbitMQ and development OIDC (Keycloak or compatible provider); integrate web/API/worker as implemented, using profiles or clearly documented stubs until available.
- Use pinned images, persistent named DB volumes, private network, health checks, readiness-based startup, non-default local secrets, least-privilege DB roles and distinct migration credentials. Only intended developer-facing ports bind to loopback or an explicitly approved development interface.
- Provide bootstrap/up/down/logs/migrate/seed/reset-demo interfaces as available, with clear failure if prerequisites are missing. Reset must verify environment and target before deleting synthetic data; down must not remove volumes by default.
- Document dev/staging/production separation, proposed AWS architecture and 4 vCPU/8 GB minimum versus 8 vCPU/16 GB comfortable sizing as planning assumptions. No real financial data or production credentials.

## 5. Technical requirements and architecture constraints

Use the Phase 0 modular monolith and accepted ADRs; prefer existing interfaces and pinned dependencies. All changes must satisfy the task-specific requirements above, shared execution protocol, and existing security and financial invariants. Use explicit types, bounded inputs and deterministic tests. Where names or paths differ, document the mapping rather than duplicating components. Do not introduce production integrations or future-phase features.

## 6. Implementation steps

1. Validate config and image compatibility; choose named networks, roles and volumes.
2. Create DB bootstrap and test OIDC realm/config with fictional users or registration, no committed admin secrets.
3. Add health checks and dependency ordering; test services separately before app integration.
4. Implement guarded Makefile targets and setup/troubleshooting instructions; verify restart persistence and network exposure.

## 7. Deliverables

Compose file, Docker configs, example env, bootstrap scripts, development and environment isolation docs, health and persistence evidence.

## 8. Security requirements

Private database/cache/broker networks; local-only admin endpoints; secrets generated locally and excluded from Git. Separate migration and app identities. Never use a production database URI in development commands.

## 9. Test scenarios

| Test ID | Scenario | Expected result | Evidence status |
|---|---|---|---|
| P0-02-TEST-001 | Validate compose configuration | No missing required values or malformed services | Pending |
| P0-02-TEST-002 | Start infrastructure from clean synthetic environment | DB, broker, cache and OIDC reach healthy state | Pending |
| P0-02-TEST-003 | Insert synthetic marker then restart services (T-014) | Marker persists without destructive reset | Pending |
| P0-02-TEST-004 | Inspect listener bindings and roles | Internal ports are not publicly bound; runtime role is not superuser | Pending |
| P0-02-TEST-005 | Invoke demo reset with non-demo environment | Fails before any destructive operation | Pending |

Execute relevant existing regression checks in addition to these cases. Record exact commands and outcomes in the task report. Pending evidence is not a passing test.

## 10. Acceptance criteria

- [ ] Infrastructure launches via documented commands.
- [ ] Health checks and persistent database storage verified.
- [ ] Secrets are not tracked and internal services are not publicly exposed.
- [ ] Destructive commands fail closed outside verified synthetic scope.
- [ ] Environment separation and production proposal documented.
- [ ] Task report documents actual implementation, evidence, deviations, known limitations and handoff.
- [ ] Reviewer accepts the change against the current repository revision.

## 11. Out of scope

Provisioning AWS resources, live bank access, Kubernetes, production hardening certification.

## 12. Documentation and ADR updates

Infrastructure README, ADR-010, ADR-012 proposal, root README and .env.example.

## 13. Completion report and handoff

Create `reports/P0-02_REPORT.md` using the shared template. Record implemented and deferred work, actual test results, migration considerations, security review and unresolved blockers. Do not mark completed until reviewed.

P0-03/05/12 receive service URLs, DB roles, OIDC issuer configuration, health conventions and startup commands.

Do not automatically start another task.

## CR-0001 approved amendment — 2026-12-02

Authority: [approved scope](CR-0001_APPROVAL.md) and [ADR-014](../../decisions/ADR-014-tenancy.md). Original requirements/test IDs remain mandatory.

Reuse compact4GiB/20GiB/private stack and separate non-bypass runtime/migrator identities. Revalidate grants/isolation/recovery capacity without new hosts or resize. No partial tenant deployment; shared migration needs approved snapshot/restore and final cutover gates.
