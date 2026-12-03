# Phase0 initial reconciliation

Date:2026-12-02. Phase execution authorized by the maintainer's request to begin
Phase0 on the deployed VM. Initial source HEAD:
`13853e0fe993e641083920753cc0eac24c24d9b6`, plus the already implemented local
infrastructure change set. No predecessor phase exists. No task acceptance or
accepted application ADR is inferred from this execution authorization.

## Evidence and retained baseline

The original product vision, AGENTS, execution/planning/lifecycle protocols,
Phase0 specification and16-task manifest were present. There was no application,
database schema, language lockfile, root setup guide, accepted task report or
application ADR. The independent compact VM bootstrap was already operational;
its code/docs are preserved as an existing local change set, with a private
snapshot of its staged patch before P0-01. A local commit could not be created
because Git author identity is unset; no identity was invented or global config changed.

| Phase0 requirement | Actual baseline | Reconciliation / owner |
|---|---|---|
| 0.1–0.4 scope, workspaces and financial model | Product/specification only | Retained; no financial semantics changed |
| 0.5–0.6 architecture/repository | Proposed stack; no application packages | P0-01 creates documented boundaries/tool conventions; later tasks implement real packages |
| 0.7–0.11 provider, synthetic data, identity/security | No integrations or customer data | Retained; production/provider/AI gates unchanged; no credentials requested |
| 0.12 infrastructure | Real private Ubuntu/Docker VM | Reuse; owner selected4GiB RAM/20GiB disk and deferred backup |
| 0.13 observability | Existing host/guest monitoring only | Reuse for VM; application instrumentation remains P0-13 |
| 0.14 development standards | Git and bootstrap tests; missing app tooling | P0-01 adds verified tools/locks/checks; CI remains P0-14 |
| 0.15 ADRs | No accepted application ADR | Add template and Proposed ADR-001; no self-acceptance |
| 0.16 task graph | All16 tasks pending; no accepted dependency reports | Select P0-01 with no hard dependencies; preserve IDs/order/edges |
| 0.17–0.18 tests/acceptance | Application scenarios not implemented | Retained and deferred to owning tasks; repository/VM tests do not count as financial tests |
| 0.19 handoff | No Phase0 closure | Retained; no Phase1/production promotion |

The compact VM replaces an illustrative resource assumption, not functional
acceptance requirements. P0-02 must measure the actual service budget before
claiming all dependencies work. An unavailable/OOM service must remain explicit;
no unapproved resize or other guest/resource change is authorized by P0-01.

## Current scope and downstream readiness

P0-01 is the first eligible task. P0-02/P0-04 and all other full tasks retain
their acceptance dependencies. Repository setup does not implement service
Compose, API, frontend, OIDC, money logic, live banking, an orchestrator or
production deployment. Local tooling install/source staging on the existing
VM is within the maintainer's development request and creates no new listener.

Phase1 detailed specification and Phase2 draft exist. Their implementation
packs/acceptance remain future work under existing PLAN-01-001/PLAN-02-001.
Zero of16 tasks are independently accepted, so no50%/75%/closure trigger applies.
No material product/security/financial change or missing predecessor gate was
found that requires repeating the maintainer's Phase0 execution authorization.
