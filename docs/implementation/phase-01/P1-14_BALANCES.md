# P1-14 — Balance Synchronization

Status: completed; implementer_verified at f13a2e569 | Phase: 1 | Criticality: high

## Objective

Persist idempotent balance observations with current/available/limit currency and provider timestamp precision/source.

## Context and source requirements

Retain [Phase1 specification](../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) §§1.15–1.16; original task ID1.30.1 is preserved. Apply the approved CR-0001 amendment and accepted ADR-014/015. Read [pack gates](README.md), [provisional reconciliation](../../phases/PHASE_01_RECONCILIATION.md), root AGENTS, [execution protocol](../EXECUTION_PROTOCOL.md), [documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), actual accepted dependency reports and relevant source before editing.

## Dependencies and readiness

Hard task dependencies: P1-06, P1-08. Start dependencies: none; this pack grants no preliminary implementation authority. These dependencies are accepted and their actual interfaces are verified; see the execution report. The historical planning draft did not establish acceptance. Whole-phase gates include accepted Phase0 closure, current reconciliation, independently approved specification/pack and explicit Phase1 execution authorization.

## Pre-implementation audit

Verify branch/base revision, clean ownership and accepted dependency revisions. Inspect existing financial domain, provider contracts/gateway, namespace, consent and worker seams; classify reuse/adapt/missing/conflict. Run relevant existing baseline checks, record failures, unavailable environments and required decisions before changes. No manifest flag substitutes for evidence.

## Functional requirements

- Persist idempotent balance observations with current/available/limit currency and provider timestamp precision/source.
- Normalize asset/liability and available-credit semantics by verified account type; track freshness separately from ingestion.

## Technical requirements and architecture constraints

- No missing→zero or ingestion time masquerading as bank as_of.
- No reconstructing balance from partial transaction history or treating business cash as personal.
- Reuse modular monolith, canonical domain and existing API/worker/database tooling. Explicit tenant/provider/environment/config/source context is mandatory. Membership, ownership, attribution, consent and external authorization remain independent.
- Exact minor-unit/Decimal money, original source versions, provenance, unknown values and atomic allocation conservation remain authoritative. No cross-currency aggregation or uncertain merge.

## Implementation steps

1. Complete and record the audit, contract mapping, affected docs and applicable decisions.
2. Implement only this task's smallest compatible change; coordinate shared migrations/API/locks and preserve unrelated work.
3. Execute the test matrix below plus relevant existing regression/security tests on isolated synthetic resources.
4. Record actual evidence, remaining limitations and source-bound handoff. Apply [step completion policy](../STEP_ACCEPTANCE_POLICY.md): close this step after verification if the plan is unchanged and no questions remain; otherwise request the actual decision/review.

## Deliverables

Code/configuration/tests required by the functional requirements, source-bound task report, and maintained contracts/runbooks: Balance semantics/freshness contract and golden cases. Reuse existing document paths where equivalent; draft new ADRs only at unused IDs with maintainer review.

## Security requirements

Server authorization on every object/list/filter/history/job/cache/export; actual non-bypass DB isolation tests where applicable. Recheck source/consent before execution and protected persistence, bind stale work to generation and prevent deletion resurrection. No administrative financial bypass. No secret/provider token/raw financial payloads in source, logs, CI artifacts or metrics. Synthetic-only offline defaults; opt-in sandbox uses authorized scoped secret storage, never chat-supplied production credentials. Live banking, money movement and external AI processing remain disabled.

## Test scenarios

| Test ID | Scenario | Expected result | Evidence |
|---|---|---|---|
| P1-14-TEST-001 | F1-027/028 absent values, currencies/exponents and credit/loan signs. | Requirements/invariants enforced; actual command, environment and exit code retained | [Verified report](reports/P1-14_REPORT.md#final-verified-evidence-and-closure) |
| P1-14-TEST-002 | Repeated observation and stale/as_of unknown; authorized balance history only. | Requirements/invariants enforced; actual command, environment and exit code retained | [Verified report](reports/P1-14_REPORT.md#final-verified-evidence-and-closure) |
| P1-14-TEST-003 | Authorization and stale/revoked/cross-tenant negative cases for changed interfaces | Denied with no unauthorized effect or private metadata disclosure | [Verified report](reports/P1-14_REPORT.md#final-verified-evidence-and-closure) |

Source integration coverage: F1-027,F1-028,F1-040. See [traceability](TRACEABILITY.md) for full catalog; these references do not replace additional task-specific tests or claim execution.

## Acceptance criteria

- [x] Every functional requirement and relevant original source acceptance obligation has actual evidence.
- [x] Task tests and affected existing regressions pass at required real integration/security level; missing mandatory evidence blocks acceptance.
- [x] API/schema/event/migration/rollback and documentation impacts are resolved; source facts, exact money and access/consent invariants preserved.
- [x] Report records commands, exit codes, environment, revisions, limitations, external capability status and downstream handoff.
- [x] Closure is recorded for the verified revision under [step policy](../STEP_ACCEPTANCE_POLICY.md). No independent step acceptance is required when checks pass, the approved plan is unchanged and no questions remain.

## Out of scope

Unassigned task implementation, Phase2 analytics, production release, provider purchases/agreements, new infrastructure, live customer data, automatic task acceptance and future-phase execution. Optional direct Plaid/manual/CSV work requires its own approved scope; no adapter is added to satisfy a directory diagram.

## Documentation and ADR updates

Update the deliverable documents plus README/OpenAPI/client/environment examples/security contracts when changed. Apply lifecycle create/update/propose/defer gates. Record planning milestones and affected N+1/N+2 contracts in the report. Proposed provider/taxonomy/retention/financial semantics are reviewed, never silently accepted.

## Completion report and handoff

Write `reports/P1-14_REPORT.md` using [report template](../IMPLEMENTATION_REPORT_TEMPLATE.md) when execution begins; absence before then is expected. Include baseline, source revision, migration preservation/recovery and rollback/forward-fix strategy, actual test results, acceptance mapping, documentation impact, risks and concrete consumer handoff. The planning draft itself did not authorize migrations; the scoped continuation implemented and verified additive p114_0022, preserving all21 predecessors. Stop after this verified step completion or the actual pending decision/blocker; do not dispatch another task.


## Provider composition handoff from P1-03 — review proposal

When accounts and balances come from different adapters, verify their explicit
canonical account mapping and current source/consent/coverage before accepting a
balance observation. Keep provider/configuration/time/provenance per snapshot and
select the active authoritative observation for that account under the route policy;
do not sum alternative provider copies, treat missing values as zero or assume
arrival time proves source freshness. Retain old snapshots and cutover history.
See [ADR-016](../../decisions/ADR-016-provider-composition.md). This future-task
requirement is not implemented by the P1-03 pure route contract.
