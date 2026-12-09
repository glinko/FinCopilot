# P2-27 — MODERN Present and Past desktop and mobile

Status: proposed task; execution pending. Phase: 2. Criticality: high.
Source of status: [manifest](implementation.yaml); this static specification is not completion evidence.

## Objective and functional requirements

- Deliver the first useful MODERN Present/Past slice on shared APIs after the first verified CLASSIC Personal dashboard. Do not wait for every Classic chart; later contexts extend the same shared components.
- Present shows observed cash/debt/credit separately with coverage; Past uses bounded server history, protected category/purpose decisions and shared allocation contracts. Future consumes P2-20 only when available; no Copilot, prediction, new ledger or duplicate provider API.
- Acceptance evidence: Verify cross-mode canonical IDs/revisions/Money, category and allocation parity, deep links, scope invalidation, provider outage, 320/390/768px, desktop, keyboard/focus and Classic fallback.

- Consume the global principal preference; first useful MODERN slice follows the first verified CLASSIC Personal slice. Final integrated Phase02 capabilities have financial/action parity across both modes; no second ledger or provider API.

## Context and prerequisites

Read [pack scope/gates](README.md), [provisional reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[phase specification](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[root instructions](../../../AGENTS.md), [execution protocol](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md) and accepted relevant ADRs.
Use the [accepted overview](../../design/mockups/README.md),
[MODERN plan](../../design/modern/IMPLEMENTATION_PLAN.md) and
[provider plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md) where relevant; illustrations/source stories do not grant scope.

Recommended dependencies: P2-26, P2-15, P2-16.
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

[Authoritative assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-27). All listed IDs are mandatory within their defined scope; this is a test plan, not passing evidence.

| Case | Scenario | Required result / evidence |
|---|---|---|
| MOD-01 | First useful parallel presentation | After first verified CLASSIC Personal slice, MODERN Present/Past uses the same API/domain; no requirement to finish every CLASSIC chart before starting MODERN. |
| MOD-02 | Financial parity | Identical authorized scope/basis/currency/period/revisions give identical amounts, canonical IDs and category/allocation decisions in both presentations; no second financial engine or bank API. |
| MOD-03 | Navigation and drafts | Switching preserves permitted deep links/filters and explicit save/discard/cancel; failed writes or tenant/consent changes cannot revive stale drafts or financial results. |
| MOD-04 | Complete Phase02 presentation scope | At integrated acceptance, supported Personal/Household/Business/Unified and Today/Understand/Review/Future capabilities are available in both modes with truthful unavailable states; no AI/advanced prediction claim. |
| UI-01 | Responsive accessible real states | Authenticated screens at320/390/768px and desktop/200% zoom provide keyboard/focus/table alternatives; loading/empty/partial/stale/denied/conflict/error do not fabricate zero or restore a previous scope. |
| PREF-01 | Principal-wide preference | One current principal preference applies across their tenant contexts/devices; tenant switching neither resets it nor shares preferences with another principal. No tenant override UI/storage in Phase02. |
| PREF-02 | Defaults and cutover | Pin initial MODERN availability/cutover version; new principals default MODERN, existing principals CLASSIC, saved explicit choice wins; a new tenant membership is not a new principal. |
| PREF-03 | Preference persistence failures and fallback | Concurrent writes use revisions; failed saves preserve stored choice and show error; disabled MODERN gives explicit CLASSIC fallback without overwriting saved choice. Logout/principal change clears client state. |

Acceptance requires source-bound actual results, existing financial/access/consent invariants, appropriate real PostgreSQL/broker/identity/browser evidence, migration/recovery when state changes, and updated API/client/report/manifest. Test fixtures never establish hosted provider support. Missing evidence remains not_run/blocked; exceptions require their actual authorized disposition.

## Deliverables, exclusions and documentation

Deliver reviewed source/tests and required contracts/runbooks in existing paths,
plus `reports/P2-27_REPORT.md` when work starts. The report may be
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

Traceability: USR-17.

Verify MODERN against the same USR-08/10/11/15/17 facts, evidence and revisions as CLASSIC; desktop/mobile, keyboard and denied/stale states remain consistent. No second calculation engine. Development can proceed alongside CLASSIC as actual shared interfaces permit.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
