# P2-29 — Quiltt MX and Finicity connect and canonical ingestion

Status: proposed task; execution pending. Phase: 2. Criticality: critical.
Source of status: [manifest](implementation.yaml); this static specification is not completion evidence.

## Objective and functional requirements

- Extend the existing protected Sandbox reader/Connector lifecycle for approved MX and Finicity origins: connect, server verification, discovery, initial/history/incremental acquisition and authorized local reads.
- A broad enum edit is insufficient. Recheck whole inventory/source/consent before pages and commit, preserve uncertain outcomes, idempotency, provenance, local history, revision-safe reconciliation and privacy/usage controls. No automatic ingress or shared worker activation.
- Acceptance evidence: Exercise actual supported payloads, callback/substitution/replay, pagination/resume, balances/nulls, outage, reconciliation, privacy/revoke races and Mock/FinGoal regressions using real isolated PostgreSQL/broker where required.

## Context and prerequisites

Read [pack scope/gates](README.md), [provisional reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[phase specification](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[root instructions](../../../AGENTS.md), [execution protocol](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md) and accepted relevant ADRs.
Use the [accepted overview](../../design/mockups/README.md),
[MODERN plan](../../design/modern/IMPLEMENTATION_PLAN.md) and
[provider plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md) where relevant; illustrations/source stories do not grant scope.

Recommended dependencies: P2-28.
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

| Test | Scenario | Required result / evidence |
|---|---|---|
| P2-29-TEST-01 | Functional requirements above on labeled synthetic records | Observable expected behavior, exact values/revisions and permitted evidence; actual command/result |
| P2-29-TEST-02 | Unauthorized tenant/source/role/recipient, revoked or stale scope; malformed inputs | Deny without hidden data, state corruption, privilege/consent bypass or stale response restoration |
| P2-29-TEST-03 | Empty/partial/stale/conflict, replay/race/failure and rollback/recovery relevant to this change | Preserve valid facts, current grants, exact conservation and truthful unavailable/uncertain state; no fabricated pass |
| P2-29-TEST-04 | Existing affected canonical/API/worker/privacy/Classic/Modern regressions | Actual task-specific unit, integration and browser evidence at intended source; unavailable mandatory tests remain explicit |

- [ ] All in-scope requirements have source-bound evidence, including relevant domain-specific cases in the linked plans.
- [ ] Real access/financial gates pass; exceptions and unresolved questions are visible, not hidden behind fixtures or generated code.
- [ ] Relevant migration/recovery, performance and UI/accessibility evidence is current; no unrelated changes or secret/data leakage.
- [ ] API/contracts, documentation, task report and manifest reflect actual behavior and closure mode.

## Deliverables, exclusions and documentation

Deliver reviewed source/tests and required contracts/runbooks in existing paths,
plus `reports/P2-29_REPORT.md` when work starts. The report may be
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
