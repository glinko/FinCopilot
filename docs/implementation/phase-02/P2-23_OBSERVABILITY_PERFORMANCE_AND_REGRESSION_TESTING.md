# P2-23 — Observability, performance and regression testing

Status: [accepted with load tests deferred](reports/P2-23_REPORT.md). Phase: 2. Criticality: high.
Source of status: [manifest](implementation.yaml); this static specification is not completion evidence.

## Objective and functional requirements

- Add bounded metrics, instrument latency and readiness, inspect query plans, run synthetic load and fault scenarios. Document measured results.
- Acceptance: benchmarks are reproducible, limitations are documented and no financial data leaks into telemetry.

- Exercise added provider/MODERN/tenant/system tracks at the same intended source. Pin dataset/hardware/concurrency and approved performance targets; generic green unit results do not substitute for scoped security, browser, broker and real database evidence.

- Include the P2-51 registration/management integration and explicit L0/L1 versus future L2/L3 evidence in the same source-bound regression/performance report.

## Context and prerequisites

Read [pack scope/gates](README.md), [provisional reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[phase specification](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[root instructions](../../../AGENTS.md), [execution protocol](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md) and accepted relevant ADRs.
Use the [accepted overview](../../design/mockups/README.md),
[MODERN plan](../../design/modern/IMPLEMENTATION_PLAN.md) and
[provider plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md) where relevant; illustrations/source stories do not grant scope.

Recommended dependencies: P2-15, P2-16, P2-17, P2-18, P2-19, P2-20, P2-21, P2-22, P2-27, P2-30, P2-34, P2-37, P2-25, P2-51.
Start dependencies: none. Apply the advisory-dependency policy to actual interfaces;
this draft does not authorize preliminary execution or bypass phase acceptance.
Phase 1 acceptance, current reconciliation, reviewed Phase 2 pack and explicit
execution authorization remain separate. Complete one assigned task per run.

## Pre-implementation audit and implementation steps

1. Pin source/worktree and dependency reports; preserve unrelated changes. Inspect
   actual APIs, permissions, migrations, worker/event and UI seams before editing.
2. Record reuse/adapt/missing/conflict, exact baseline checks, affected decisions,
   migration/data preservation and rollback/forward-fix in the task report.
3. Implement the smallest coherent authorized slice using existing modules; resolve
   real scope/security/financial questions before affected code. Do not copy mock logic.
4. Run relevant real checks and financial/security/negative/concurrency regressions;
   record commands, environment, exit codes and missing evidence truthfully.
5. Update documentation and report/manifest together; stop at verified closure,
   a real blocker/decision or the mandatory phase-acceptance gate.

## Technical, financial and security invariants

Reuse one canonical financial store/engine and generated clients. Exact Money,
currency, revisions and source facts remain authoritative. Context, attribution,
management metadata, operations roles and presentation mode do not grant financial access.
The explicit ADR-027 tenant-staff read capability is separately authorized by current
role, customer agreement and source/purpose rights; it is not an Owner/RLS bypass. Preserve
current source/consent and actual-recipient ADR-021/022/023 boundaries, protected
manual decisions, atomic allocation conservation, idempotency and revocation races.
Unknown/stale/partial is not zero or complete. No cross-tenant totals, automatic
FX, private payload logs, credentials, money movement, live customer data or
unapproved provider/worker/paid/external-service activation. Preserve applied
migrations; test actual constraints on isolated real PostgreSQL where relevant.

## Test scenarios and acceptance criteria

[Authoritative assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-23). All listed IDs are mandatory within their defined scope; this is a test plan, not passing evidence.

| Case | Scenario | Required result / evidence |
|---|---|---|
| F2-045 | Duplicate/out-of-order event | Same final metrics as full recomputation |
| F2-052 | Large exact monetary values | No float or frontend precision loss |
| F2-053 | Duplicate job delivery and worker restart | Rebuild safely converges |
| F2-054 | Sensitive values in logs/traces | Absent from unapproved telemetry |
| PERF-01 | Reproducible performance | Pin approved hardware/concurrency/cache conditions; test25k transactions/profile and1m isolated total. Evaluate provisional warm overview p95<500ms and breakdown<1s; missing target evidence stays explicit, not a correctness trade-off. |
| UI-01 | Responsive accessible real states | Authenticated screens at320/390/768px and desktop/200% zoom provide keyboard/focus/table alternatives; loading/empty/partial/stale/denied/conflict/error do not fabricate zero or restore a previous scope. |
| MOD-02 | Financial parity | Identical authorized scope/basis/currency/period/revisions give identical amounts, canonical IDs and category/allocation decisions in both presentations; no second financial engine or bank API. |
| PROV-01 | Per-origin capability and outcome matrix | Keep actual owned Sandbox origin/config/products/rights/budgets and supported operations separate for direct Plaid, Quiltt-Plaid, MX and Finicity; unknown/PROD/paid-unapproved fails closed. |
| R2-LEVEL-01 | Evidence level integrity | Phase02 closes required L0/L1 slice only. TR-04/05/06/07/21 actual L2 and TR-24 L3 remain named future obligations, not passed, waived or whole-proposal completion. Assigned scope: L1 |
| R2-GUARD-01 | Safe simulated release checks | Production-mode config refuses mock sender/inbox/test issuer; real-provider error cannot enable capture. Check without deploying or trusting test claims in public runtime. Assigned scope: L0/L1 |

Acceptance requires source-bound actual results, existing financial/access/consent invariants, appropriate real PostgreSQL/broker/identity/browser evidence, migration/recovery when state changes, and updated API/client/report/manifest. Test fixtures never establish hosted provider support. Missing evidence remains not_run/blocked; exceptions require their actual authorized disposition.

## Deliverables, exclusions and documentation

Deliver reviewed source/tests and required contracts/runbooks in existing paths,
plus `reports/P2-23_REPORT.md` when work starts. The report may be
absent before execution. No new orchestration framework, duplicated domain store,
speculative provider entitlement or unrelated future-phase feature belongs here.
Update relevant API/OpenAPI/client, metric/scope, privacy/retention, migration/
recovery, UI and readiness documents with implementation. Assess downstream impact;
Phase 3 documentation is deferred until Phase 2 development under the maintainer's
current sequencing instruction. Preserve its existing provisional draft.

## Acceptance route and handoff

review_required: false.
Normal step completion follows STEP_ACCEPTANCE_POLICY: implementer_verified only with authorized-plan conformance, current required checks and no unresolved question/deviation.
No self-approval of the pack, phase transition, deployment or next task is implied.
Record actual implemented/tested source and hand off verified interfaces; future
tasks must revalidate authority rather than trusting a manifest flag alone.

## User-story handoff — 2026-12-09

[Current criterion-level map](USER_STORY_TASK_MAP.md) / [machine-readable assignments](USER_STORY_TASK_MAP.json). Accepted USR/OPD criteria retain their approved text; draft details keep their recorded approval status. The task owns only its listed interface and integration scope; partial coverage must stay visible.

Traceability: cross-cutting consumer obligations.

Check the story/criterion traceability ledger and source-bound integrated coverage, including TAA/STAT/workflow/NAV scenarios where applicable. Do not turn a complete map into passed functional evidence; preserve exact Money, privacy, accessibility and performance baselines.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
