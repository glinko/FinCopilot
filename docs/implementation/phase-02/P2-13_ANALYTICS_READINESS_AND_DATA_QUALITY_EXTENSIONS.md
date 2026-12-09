# P2-13 — Analytics readiness and data-quality extensions

Status: completed under delegated step verification; see the source-bound report. Phase: 2. Criticality: high.
Source of status: [manifest](implementation.yaml); this static specification is not completion evidence.

## Objective and functional requirements

- Add metric-specific prerequisites to existing readiness contract. Define partial, stale, unknown and blocked responses.
- Acceptance: critical missing data prevents unsupported estimates, while valid observed subsets remain accessible with warnings.

- Own the trusted generation-bound history coverage producer/contract: coordinate actual bounded acquisition proofs with P2-25/29 and existing Mock ingestion; invalidate on gaps, source switch, revocation or incomplete backfill. Pin versioned metric-specific maximum ages and evidence origins before implementation.

## Context and prerequisites

Read [pack scope/gates](README.md), [provisional reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[phase specification](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[root instructions](../../../AGENTS.md), [execution protocol](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md) and accepted relevant ADRs.
Use the [accepted overview](../../design/mockups/README.md),
[MODERN plan](../../design/modern/IMPLEMENTATION_PLAN.md) and
[provider plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md) where relevant; illustrations/source stories do not grant scope.

Recommended dependencies: P2-02, P2-03.
Start dependencies: none. Apply the advisory-dependency policy to actual interfaces;
this draft does not authorize preliminary execution or bypass phase acceptance.
Phase 1 acceptance, current reconciliation, reviewed Phase 2 pack and explicit
execution authorization remain separate. Complete one assigned task per run.

Coverage/readiness contracts and trusted producers are an early prerequisite for
consumers, not a final afterthought. Metric/source-specific fixtures establish
this task; P2-23/24 repeat integrated acceptance after consumers are implemented.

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
tenant/operations roles and presentation mode grant no financial access. Preserve
current source/consent and actual-recipient ADR-021/022/023 boundaries, protected
manual decisions, atomic allocation conservation, idempotency and revocation races.
Unknown/stale/partial is not zero or complete. No cross-tenant totals, automatic
FX, private payload logs, credentials, money movement, live customer data or
unapproved provider/worker/paid/external-service activation. Preserve applied
migrations; test actual constraints on isolated real PostgreSQL where relevant.

## Test scenarios and acceptance criteria

[Authoritative assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-13). All listed IDs are mandatory within their defined scope; this is a test plan, not passing evidence.

| Case | Scenario | Required result / evidence |
|---|---|---|
| F2-024 | Missing available balance | Unknown, not zero or assumed spendable |
| F2-029 | New account or partial history | Trend not falsely presented as comparable |
| F2-034 | Missed recurring payment with stale connection | No claim of cancellation |
| F2-041 | Unknown critical planning input | Estimate withheld, value null |
| HIST-01 | Generation-bound coverage producer | Publish a trusted per-source/account interval/completeness proof tied to successful bounded acquisition and current selected-source generation; client claims, local write time or empty pages cannot fabricate coverage. |
| HIST-02 | Coverage loss and freshness | Partial backfill, source switch, revocation, gaps, stale/unknown/future timestamps invalidate the relevant coverage/comparison; no unsupported definitive trend. Pin versioned metric-specific ages before coding. |
| LIQ-02 | Strict available-cash requirement | Current1000 with available=null yields estimate=null/not_ready, not1000 or0; reliable available0 is a real known zero. No current-only fallback or double pending adjustment. |

Acceptance requires source-bound actual results, existing financial/access/consent invariants, appropriate real PostgreSQL/broker/identity/browser evidence, migration/recovery when state changes, and updated API/client/report/manifest. Test fixtures never establish hosted provider support. Missing evidence remains not_run/blocked; exceptions require their actual authorized disposition.

## Deliverables, exclusions and documentation

Deliver reviewed source/tests and required contracts/runbooks in existing paths,
plus `reports/P2-13_REPORT.md` when work starts. The report may be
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
