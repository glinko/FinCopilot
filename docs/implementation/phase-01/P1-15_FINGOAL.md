# P1-15 — FinGoal Enrichment

Status: Proposed draft; implementation pending | Phase: 1 | Criticality: high

## Objective

Retrieve permitted actual FinGoal fields through Quiltt, versioned per transaction/source revision/schema; process late results idempotently.

## Context and source requirements

Retain [Phase1 specification](../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) §§1.4.3, 1.12–1.13; original task ID1.30.1 is preserved. Apply the approved CR-0001 amendment and accepted ADR-014/015. Read [pack gates](README.md), [provisional reconciliation](../../phases/PHASE_01_RECONCILIATION.md), root AGENTS, [execution protocol](../EXECUTION_PROTOCOL.md), [documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), actual accepted dependency reports and relevant source before editing.

## Dependencies and readiness

Hard task dependencies: P1-11, P1-13. Start dependencies: none; this pack grants no preliminary implementation authority. All task statuses remain pending. Whole-phase gates include accepted Phase0 closure, current reconciliation, independently approved specification/pack and explicit Phase1 execution authorization.

## Pre-implementation audit

Verify branch/base revision, clean ownership and accepted dependency revisions. Inspect existing financial domain, provider contracts/gateway, namespace, consent and worker seams; classify reuse/adapt/missing/conflict. Run relevant existing baseline checks, record failures, unavailable environments and required decisions before changes. No manifest flag substitutes for evidence.

## Functional requirements

- Retrieve permitted actual FinGoal fields through Quiltt, versioned per transaction/source revision/schema; process late results idempotently.
- Keep partial/pending/unsupported/failed distinct, provenance and supplied confidence only; profile insight scope enforced independently.

## Technical requirements and architecture constraints

- No duplicate direct FinGoal submissions when Quiltt enriches.
- No invented tags/confidence; no profile-wide insights for subset-authorized user; source import continues on outage.
- Reuse modular monolith, canonical domain and existing API/worker/database tooling. Explicit tenant/provider/environment/config/source context is mandatory. Membership, ownership, attribution, consent and external authorization remain independent.
- Exact minor-unit/Decimal money, original source versions, provenance, unknown values and atomic allocation conservation remain authoritative. No cross-currency aggregation or uncertain merge.

## Implementation steps

1. Complete and record the audit, contract mapping, affected docs and applicable decisions.
2. Implement only this task's smallest compatible change; coordinate shared migrations/API/locks and preserve unrelated work.
3. Execute the test matrix below plus relevant existing regression/security tests on isolated synthetic resources.
4. Record actual evidence, remaining limitations and source-bound handoff. Apply [step completion policy](../STEP_ACCEPTANCE_POLICY.md): close this step after verification if the plan is unchanged and no questions remain; otherwise request the actual decision/review.

## Deliverables

Code/configuration/tests required by the functional requirements, source-bound task report, and maintained contracts/runbooks: FINGOAL_ENRICHMENT verified field/rights matrix and opt-in contract tests. Reuse existing document paths where equivalent; draft new ADRs only at unused IDs with maintainer review.

## Security requirements

Server authorization on every object/list/filter/history/job/cache/export; actual non-bypass DB isolation tests where applicable. Recheck source/consent before execution and protected persistence, bind stale work to generation and prevent deletion resurrection. No administrative financial bypass. No secret/provider token/raw financial payloads in source, logs, CI artifacts or metrics. Synthetic-only offline defaults; opt-in sandbox uses authorized scoped secret storage, never chat-supplied production credentials. Live banking, money movement and external AI processing remain disabled.

## Test scenarios

| Test ID | Scenario | Expected result | Evidence |
|---|---|---|---|
| P1-15-TEST-001 | F1-019/020 unavailable/late actual sandbox enrichment, stale revision rejection. | Requirements/invariants enforced; actual command, environment and exit code retained | Pending |
| P1-15-TEST-002 | Profile scope/rights minimization and existing user category unchanged. | Requirements/invariants enforced; actual command, environment and exit code retained | Pending |
| P1-15-TEST-003 | Authorization and stale/revoked/cross-tenant negative cases for changed interfaces | Denied with no unauthorized effect or private metadata disclosure | Pending |

Source integration coverage: F1-019,F1-020,F1-022,F1-032. See [traceability](TRACEABILITY.md) for full catalog; these references do not replace additional task-specific tests or claim execution.

## Acceptance criteria

- [ ] Every functional requirement and relevant original source acceptance obligation has actual evidence.
- [ ] Task tests and affected existing regressions pass at required real integration/security level; missing mandatory evidence blocks acceptance.
- [ ] API/schema/event/migration/rollback and documentation impacts are resolved; source facts, exact money and access/consent invariants preserved.
- [ ] Report records commands, exit codes, environment, revisions, limitations, external capability status and downstream handoff.
- [ ] Closure is recorded for the verified revision under [step policy](../STEP_ACCEPTANCE_POLICY.md). No independent step acceptance is required when checks pass, the approved plan is unchanged and no questions remain.

## Out of scope

Unassigned task implementation, Phase2 analytics, production release, provider purchases/agreements, new infrastructure, live customer data, automatic task acceptance and future-phase execution. Optional direct Plaid/manual/CSV work requires its own approved scope; no adapter is added to satisfy a directory diagram.

## Documentation and ADR updates

Update the deliverable documents plus README/OpenAPI/client/environment examples/security contracts when changed. Apply lifecycle create/update/propose/defer gates. Record planning milestones and affected N+1/N+2 contracts in the report. Proposed provider/taxonomy/retention/financial semantics are reviewed, never silently accepted.

## Completion report and handoff

Write `reports/P1-15_REPORT.md` using [report template](../IMPLEMENTATION_REPORT_TEMPLATE.md) when execution begins; absence before then is expected. Include baseline, source revision, migration preservation/recovery and rollback/forward-fix strategy, actual test results, acceptance mapping, documentation impact, risks and concrete consumer handoff. No migrations are authorized by this planning draft. Stop after this verified step completion or the actual pending decision/blocker; do not dispatch another task.


## P1-03 provider composition amendment — review proposal

Maintainer requested independent provider switching/composition. See
[ADR-016 proposal](../../decisions/ADR-016-provider-composition.md) and
[current client/routing boundary](../../providers/QUILTT_INTEGRATION.md).

Independent enrichment handoff: consume embedded FinGoal results once and distinguish them from an external enrichment request. Route enrichment independently of account/transaction acquisition using canonical transaction/source revision, provider/configuration and known integration/model/policy versions. Preserve old results and user-confirmed decisions. Do not automatically re-enrich/backfill or retry ambiguous writes. Quiltt enrichment applies Environment-wide; local selection does not stop upstream processing/cost. Direct Plaid-to-Quiltt enrichment/import requires separate actual endpoint/entitlement/rights and mapping verification; imported enrichment copies must not become duplicate bank facts.
This amends the design handoff; no implementation of this task is claimed by P1-03.


## PLAN-P1-HISTORY-001 — proposed planning follow-up

HIST-04: **Enrichment reuse follow-up**. See the [source plan](HISTORY_STORAGE_SYNC_IMPROVEMENT_PLAN.md)
and its [planning integration report](reports/HISTORY_STORAGE_SYNC_PLANNING_REPORT.md).

Reconcile against the now-closed b106f1b observations/effective-result contract. Reuse only results matching bank/source/canonical/schema/route versions and supported timestamps; verify unchanged rereads create no new processing/send effect, stale results are rejected and confirmed classifications survive. Reading existing remoteData is distinct from paid submission or upstream automatic enrichment; no cost saving or production right is inferred.

Status: proposed. This addendum preserves the task's existing status, accepted
revision/evidence and mandatory criteria. It is planning input for an explicitly
authorized follow-up or affected future step; material policy/contract changes
need their own decision. Section IDs are not new tasks or hard dependencies.
