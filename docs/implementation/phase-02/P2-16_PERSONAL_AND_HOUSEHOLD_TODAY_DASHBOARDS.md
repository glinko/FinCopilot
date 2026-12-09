# P2-16 — Personal and household Today dashboards

Status: proposed task; execution pending. Phase: 2. Criticality: high.
Source of status: [manifest](implementation.yaml); this static specification is not completion evidence.

## Objective and functional requirements

- Build Today using actual API results, including coverage, freshness, optional planning estimate and insights. Reuse workspace selector and design system.
- Acceptance: mode switching and loading, partial, empty, stale and error states work without fabricated values.

Support both presentations through shared contracts when the MODERN shell is available. Do not duplicate calculations; P2-26/27 establish presentation behavior.

- Household shows currently authorized data only; family invitations/read/edit sharing are early Phase03 HH-01. Primary planning excludes future income and withholds unknown available cash.

## Context and prerequisites

Read [pack scope/gates](README.md), [provisional reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[phase specification](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[root instructions](../../../AGENTS.md), [execution protocol](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md) and accepted relevant ADRs.
Use the [accepted overview](../../design/mockups/README.md),
[MODERN plan](../../design/modern/IMPLEMENTATION_PLAN.md) and
[provider plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md) where relevant; illustrations/source stories do not grant scope.

Recommended dependencies: P2-15.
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

[Authoritative assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-16). All listed IDs are mandatory within their defined scope; this is a test plan, not passing evidence.

| Case | Scenario | Required result / evidence |
|---|---|---|
| F2-001 | Personal mode | Only authorized personal records and metrics |
| F2-003 | Repeated references to one verified authorized canonical account | Count once in an authorized aggregate; no new family-sharing writer or synthetic grant treated as implemented sharing. |
| F2-005 | Unified view | Separate ownership and no combined spendable cash |
| F2-024 | Missing available balance | Unknown, not zero or assumed spendable |
| F2-025 | Credit limit | Never included in cash reserve |
| F2-050 | Failed financial API response | Error/partial state, not fake $0 |
| HH-BASE-01 | Phase02 Household scope | Only currently authorized records appear; no new family invitation/read/edit grant or implied joint-owner access. Same-tenant and canonical-account deduplication stay enforced; HH-01 remains future. |
| LIQ-01 | No-future-income primary | Cash500/reserve100, confirmed1000 inflow tomorrow and600 bill in three days: main excludes inflow and yields estimate0/reserve shortfall200; separate conditional yields estimate400/ending900 with dated assumptions. Never replace the main result. |
| LIQ-02 | Strict available-cash requirement | Current1000 with available=null yields estimate=null/not_ready, not1000 or0; reliable available0 is a real known zero. No current-only fallback or double pending adjustment. |
| UI-01 | Responsive accessible real states | Authenticated screens at320/390/768px and desktop/200% zoom provide keyboard/focus/table alternatives; loading/empty/partial/stale/denied/conflict/error do not fabricate zero or restore a previous scope. |
| MOD-04 | Complete Phase02 presentation scope | At integrated acceptance, supported Personal/Household/Business/Unified and Today/Understand/Review/Future capabilities are available in both modes with truthful unavailable states; no AI/advanced prediction claim. |

Acceptance requires source-bound actual results, existing financial/access/consent invariants, appropriate real PostgreSQL/broker/identity/browser evidence, migration/recovery when state changes, and updated API/client/report/manifest. Test fixtures never establish hosted provider support. Missing evidence remains not_run/blocked; exceptions require their actual authorized disposition.

## Deliverables, exclusions and documentation

Deliver reviewed source/tests and required contracts/runbooks in existing paths,
plus `reports/P2-16_REPORT.md` when work starts. The report may be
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

Traceability: USR-04, USR-06, USR-07, USR-08, USR-09, USR-15, USR-17.

Deliver CLASSIC Today and owned first-run/account selection using existing canonical account/designation APIs; preserve personal/household authority, currency/quality, cash versus debt/credit/net-worth labels and evidence links. Own USR-06 selection/designation UI with P2-15 and provider-supported restrictions. Resume-safe setup does not grant new household sharing. Baseline Safe to Spend is P2-12, never fabricated.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
