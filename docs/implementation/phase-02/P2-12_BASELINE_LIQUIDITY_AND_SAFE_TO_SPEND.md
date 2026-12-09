# P2-12 — Baseline liquidity and Safe to Spend

Status: proposed task; execution pending. Phase: 2. Criticality: high.
Source of status: [manifest](implementation.yaml); this static specification is not completion evidence.

## Objective and functional requirements

- Implement the time-ordered minimum-headroom algorithm and no-future-income sensitivity. Handle pending balance semantics and missing input abstention.
- Acceptance: all 2.13 examples and corresponding tests pass; no combined personal/business spending figure. Baseline delivery is required by ADR-024; no silent Phase04 deferral.

- Primary Safe to Spend excludes every future inflow, including user-confirmed expected income. Optional conditional result is separate, not a replacement. Require reliable known available cash; current-only balance withholds the estimate. LIQ-ADAPT-01 is future source-specific reviewed work.

## Context and prerequisites

Read [pack scope/gates](README.md), [provisional reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[phase specification](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[root instructions](../../../AGENTS.md), [execution protocol](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md) and accepted relevant ADRs.
Use the [accepted overview](../../design/mockups/README.md),
[MODERN plan](../../design/modern/IMPLEMENTATION_PLAN.md) and
[provider plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md) where relevant; illustrations/source stories do not grant scope.

Recommended dependencies: P2-08, P2-11.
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

[Authoritative assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-12). All listed IDs are mandatory within their defined scope; this is a test plan, not passing evidence.

| Case | Scenario | Required result / evidence |
|---|---|---|
| F2-036 | Planning example A | $742 estimate; $67.45 daily average |
| F2-037 | Early shortfall then paycheck | $0 estimate, $200 reserve shortfall |
| F2-038 | Business cash with low personal balance | Personal estimate excludes business cash |
| F2-039 | Pending hold already reflected | No duplicate adjustment |
| F2-040 | Overlapping reserve | No duplicate reserve subtraction |
| F2-041 | Unknown critical planning input | Estimate withheld, value null |
| F2-042 | Same-day uncertain income and bill | Conservative order used |
| F2-056 | Primary estimate versus optional confirmed-income calculation | Primary excludes every future inflow; conditional result is separate, dated and assumption-labeled, with no earlier shortfall covered by later income. |
| LIQ-01 | No-future-income primary | Cash500/reserve100, confirmed1000 inflow tomorrow and600 bill in three days: main excludes inflow and yields estimate0/reserve shortfall200; separate conditional yields estimate400/ending900 with dated assumptions. Never replace the main result. |
| LIQ-02 | Strict available-cash requirement | Current1000 with available=null yields estimate=null/not_ready, not1000 or0; reliable available0 is a real known zero. No current-only fallback or double pending adjustment. |
| LIQ-03 | Reserve, horizon and essential-spending inputs | Validate explicit reserve semantics, eligible accounts, user-selected <=30-day horizon and coverage/required-outflow inputs; missing critical inputs withhold the estimate, not historical analytics. |

Acceptance requires source-bound actual results, existing financial/access/consent invariants, appropriate real PostgreSQL/broker/identity/browser evidence, migration/recovery when state changes, and updated API/client/report/manifest. Test fixtures never establish hosted provider support. Missing evidence remains not_run/blocked; exceptions require their actual authorized disposition.

## Deliverables, exclusions and documentation

Deliver reviewed source/tests and required contracts/runbooks in existing paths,
plus `reports/P2-12_REPORT.md` when work starts. The report may be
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

Traceability: USR-08.

Keep baseline Safe to Spend within ADR-024: USR-08-AC2 consumes actual eligible cash/commitments/readiness and explains withholding. Reuse P2-11 when verified; no task/spec change to that active producer.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
