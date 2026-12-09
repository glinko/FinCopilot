# P2-05 — Transfer and credit card settlement matching

Status: completed under delegated step verification; see the source-bound report. Phase: 2. Criticality: high.
Source of status: [manifest](implementation.yaml); this static specification is not completion evidence.

## Objective and functional requirements

- Implement indexed candidate detection, deterministic confirmed relationships and review fallback. Handle one-sided evidence and cross-context transfers without fabricating counterparties.
- Acceptance: card payments and confirmed internal transfers do not inflate income or spending; ambiguous candidates are not automatically merged.

- Apply ADR-025 deterministic-only automatic confirmation; preserve one-sided/ambiguous evidence as qualified review, with no invented counterpart or duplicate contribution.

## Context and prerequisites

Read [pack scope/gates](README.md), [provisional reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[phase specification](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[root instructions](../../../AGENTS.md), [execution protocol](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md) and accepted relevant ADRs.
Use the [accepted overview](../../design/mockups/README.md),
[MODERN plan](../../design/modern/IMPLEMENTATION_PLAN.md) and
[provider plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md) where relevant; illustrations/source stories do not grant scope.

Recommended dependencies: P2-04.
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
tenant/operations roles and presentation mode grant no financial access. Preserve
current source/consent and actual-recipient ADR-021/022/023 boundaries, protected
manual decisions, atomic allocation conservation, idempotency and revocation races.
Unknown/stale/partial is not zero or complete. No cross-tenant totals, automatic
FX, private payload logs, credentials, money movement, live customer data or
unapproved provider/worker/paid/external-service activation. Preserve applied
migrations; test actual constraints on isolated real PostgreSQL where relevant.

## Test scenarios and acceptance criteria

[Authoritative assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-05). All listed IDs are mandatory within their defined scope; this is a test plan, not passing evidence.

| Case | Scenario | Required result / evidence |
|---|---|---|
| F2-007 | Credit card purchase and repayment | Single economic expense, cash settlement visible |
| F2-008 | Confirmed internal transfer | No extra economic income or spending |
| F2-009 | Cross-entity transfer | Entity-level cash effect retained |
| F2-010 | Equal amounts at same merchant | Genuine purchases preserved |
| F2-011 | Ambiguous transfer candidates | No unsupported auto-confirmation |
| F2-012 | Missing counterpart | No invented record or private data leak |
| REL-01 | Deterministic auto-confirmation versus heuristic review | Only explicit verified source linkage with compatible scope/currency/amount/revision can auto-confirm; equal amount/date/merchant remains a candidate; no source-fact mutation and rejected candidates stay rejected until material evidence changes. |

Acceptance requires source-bound actual results, existing financial/access/consent invariants, appropriate real PostgreSQL/broker/identity/browser evidence, migration/recovery when state changes, and updated API/client/report/manifest. Test fixtures never establish hosted provider support. Missing evidence remains not_run/blocked; exceptions require their actual authorized disposition.

## Deliverables, exclusions and documentation

Deliver reviewed source/tests and required contracts/runbooks in existing paths,
plus `reports/P2-05_REPORT.md` when work starts. The report may be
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
