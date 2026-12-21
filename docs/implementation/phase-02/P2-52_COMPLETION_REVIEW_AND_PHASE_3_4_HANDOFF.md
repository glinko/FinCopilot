# P2-52 — Completion review and Phase 3–4 handoff

Status: [awaiting phase decision](reports/P2-52_REPORT.md). Phase: 2. Criticality: critical.
Source of status: [manifest](implementation.yaml); this static specification is not completion evidence.

## Objective and functional requirements

Review the [P2-25 scope decision](reports/P2-25_REPORT.md) and deferred [PLD-DIRECT-01](PLD-DIRECT-01.md) explicitly. PLD-09 remains unverified. Do not infer full parity or phase approval from scoped acceptance.

- Produce the completion report, verified test evidence, accepted ADRs, API and metric contracts, and Phase 3–4 dependency map.
- Acceptance: all mandatory Definition of Done items have evidence and no mandatory blocker is hidden by a placeholder or skipped test.

Require the entire reconciled scope, including P2-25 Plaid, P2-26–37 and P2-38–51 registration/management at its assigned L0/L1 scope, actual provider limitations, accepted role dashboards and reviewed exceptions. Independent phase acceptance is mandatory. Phase03 actual L2 and release L3 remain named future obligations, not passing Phase02 evidence or automatically authorized execution.

- Require explicit evidence for all52 mapped tasks, including MODERN, all required Sandbox routes, recipient totals and admin dashboards. PLD-03 verified_unsupported completes only that investigation; blocked/unverified is not a result or a blanket provider exception.

The [exit reconciliation](../../phases/PHASE_02_RECONCILIATION.md#phase-2-exit-scope--2026-12-21) assigns the direct Plaid route, PLD-03/09 and load measurement to Phase 3. The original case list remains for traceability.

## Context and prerequisites

Read [pack scope/gates](README.md), [provisional reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[phase specification](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[root instructions](../../../AGENTS.md), [execution protocol](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md) and accepted relevant ADRs.
Use the [accepted overview](../../design/mockups/README.md),
[MODERN plan](../../design/modern/IMPLEMENTATION_PLAN.md) and
[provider plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md) where relevant; illustrations/source stories do not grant scope.

Recommended dependencies: P2-24.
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

[Authoritative assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-52). All listed IDs are mandatory within their defined scope; this is a test plan, not passing evidence.

| Case | Scenario | Required result / evidence |
|---|---|---|
| DOC-01 | Accepted baseline and approvals | Record accepted P1-26 revision or the actual missing gate; planning audit never fabricates phase acceptance or starts Phase02. |
| DOC-02 | Current decisions and graph | All52 task IDs/specs, ADR-024/025/026, acyclic advisory dependencies, test mappings and closure coverage agree; no stale Safe to Spend deferral. |
| DOC-03 | Future handoff | MAIL-01/HH-01/OPS-UI-01 early Phase03, AI Phase05, production mail Phase07 and advanced restrictions/preferences Phase08 are recorded without a phantom pack or implementation claim. |
| PHASE-01 | Independent final acceptance | All52 tasks have current scope-specific evidence and the phase DoD/traceability/outstanding exceptions and next-phase handoff are independently reviewed at an identified source; no implementer self-acceptance of phase or automatic deployment. |
| PROV-01 | Per-origin capability and outcome matrix | Keep actual owned Sandbox origin/config/products/rights/budgets and supported operations separate for direct Plaid, Quiltt-Plaid, MX and Finicity; unknown/PROD/paid-unapproved fails closed. |
| PLD-09 | Same-key unsupported disposition | PLD-03 completes only with observed supported use or evidenced verified_unsupported configuration. Missing access/timeouts are blocked/unverified. Direct and mediated functional proof, financial/access/privacy gates and owned cleanup remain mandatory. |
| MOD-04 | Complete Phase02 presentation scope | At integrated acceptance, supported Personal/Household/Business/Unified and Today/Understand/Review/Future capabilities are available in both modes with truthful unavailable states; no AI/advanced prediction claim. |
| PRIV-01 | New entity lifecycle | Planning/relationships/recurrence/insights, global preference, recipient-derived reads and admin records follow explicit export/erasure/retention/restore rules; permission loss denies reads before asynchronous cleanup. |
| R2-LEVEL-01 | Evidence level integrity | Phase02 closes required L0/L1 slice only. TR-04/05/06/07/21 actual L2 and TR-24 L3 remain named future obligations, not passed, waived or whole-proposal completion. Assigned scope: L1 |
| R2-GUARD-01 | Safe simulated release checks | Production-mode config refuses mock sender/inbox/test issuer; real-provider error cannot enable capture. Check without deploying or trusting test claims in public runtime. Assigned scope: L0/L1 |

Acceptance requires source-bound actual results, existing financial/access/consent invariants, appropriate real PostgreSQL/broker/identity/browser evidence, migration/recovery when state changes, and updated API/client/report/manifest. Test fixtures never establish hosted provider support. Missing evidence remains not_run/blocked; exceptions require their actual authorized disposition.

## Deliverables, exclusions and documentation

Deliver reviewed source/tests and required contracts/runbooks in existing paths,
plus `reports/P2-52_REPORT.md` when work starts. The report may be
absent before execution. No new orchestration framework, duplicated domain store,
speculative provider entitlement or unrelated future-phase feature belongs here.
Update relevant API/OpenAPI/client, metric/scope, privacy/retention, migration/
recovery, UI and readiness documents with implementation. Assess downstream impact;
Phase 3 documentation is deferred until Phase 2 development under the maintainer's
current sequencing instruction. Preserve its existing provisional draft.

## Acceptance route and handoff

review_required: true.
Independent phase review/maintainer acceptance is mandatory; implementer verification cannot close this phase.
No self-approval of the pack, phase transition, deployment or next task is implied.
Record actual implemented/tested source and hand off verified interfaces; future
tasks must revalidate authority rather than trusting a manifest flag alone.

## User-story handoff — 2026-12-09

[Current criterion-level map](USER_STORY_TASK_MAP.md) / [machine-readable assignments](USER_STORY_TASK_MAP.json). Accepted USR/OPD criteria retain their approved text; draft details keep their recorded approval status. The task owns only its listed interface and integration scope; partial coverage must stay visible.

Traceability: cross-cutting consumer obligations.

Independent phase review must assess the accepted criterion ledger, TAA/STAT/OPW/NAV evidence and documented future L2/L3 obligations against the intended source. Reused closed/active producer reports are historical evidence, not retroactive story acceptance. Preserve the step/phase acceptance policy and no automatic deployment/next phase.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
