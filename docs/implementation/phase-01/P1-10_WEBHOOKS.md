# P1-10 — Webhook Gateway

Status: Completed, implementer_verified at `f4bc688af4b66d95c9950163f5f9c7072aac3be6` | Phase: 1 | Criticality: critical

## Objective

Verify exact documented raw-body signature construction, timestamp window/key rotation and size bounds before parsing.

## Context and source requirements

Retain [Phase1 specification](../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) §§1.9, 1.22, 1.25; original task ID1.30.1 is preserved. Apply the approved CR-0001 amendment and accepted ADR-014/015. Read [pack gates](README.md), [provisional reconciliation](../../phases/PHASE_01_RECONCILIATION.md), root AGENTS, [execution protocol](../EXECUTION_PROTOCOL.md), [documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), actual accepted dependency reports and relevant source before editing.

## Dependencies and readiness

Recommended dependencies P1-03 and P1-08 are maintainer-accepted and their actual client/storage interfaces verified. This single task follows the authorized continuation and step-completion policies; no whole-phase acceptance, deployment or future-phase authority is inferred. See [report](reports/P1-10_REPORT.md) and [acceptance log](ACCEPTANCE_LOG.md).

## Pre-implementation audit

Verify branch/base revision, clean ownership and accepted dependency revisions. Inspect existing financial domain, provider contracts/gateway, namespace, consent and worker seams; classify reuse/adapt/missing/conflict. Run relevant existing baseline checks, record failures, unavailable environments and required decisions before changes. No manifest flag substitutes for evidence.

## Functional requirements

- Verify exact documented raw-body signature construction, timestamp window/key rotation and size bounds before parsing.
- Resolve tenant/config/environment/connection; persist minimized verified durable inbox then acknowledge and recover dispatcher publication.

## Technical requirements and architecture constraints

- No generic approximate HMAC; independently verified test vectors.
- Valid signature is not consent or source authorization; no default raw-payload retention.
- Reuse modular monolith, canonical domain and existing API/worker/database tooling. Explicit tenant/provider/environment/config/source context is mandatory. Membership, ownership, attribution, consent and external authorization remain independent.
- Exact minor-unit/Decimal money, original source versions, provenance, unknown values and atomic allocation conservation remain authoritative. No cross-currency aggregation or uncertain merge.

## Implementation steps

1. Complete and record the audit, contract mapping, affected docs and applicable decisions.
2. Implement only this task's smallest compatible change; coordinate shared migrations/API/locks and preserve unrelated work.
3. Execute the test matrix below plus relevant existing regression/security tests on isolated synthetic resources.
4. Record actual evidence, remaining limitations and source-bound handoff. Apply [step completion policy](../STEP_ACCEPTANCE_POLICY.md): close this step after verification if the plan is unchanged and no questions remain; otherwise request the actual decision/review.

## Deliverables

Code/configuration/tests required by the functional requirements, source-bound task report, and maintained contracts/runbooks: [WEBHOOK_SECURITY](../../security/WEBHOOK_SECURITY.md) and [durable inbox/dispatcher contract](../../architecture/WEBHOOK_INBOX.md). Reuse existing document paths where equivalent; draft new ADRs only at unused IDs with maintainer review.

## Security requirements

Server authorization on every object/list/filter/history/job/cache/export; actual non-bypass DB isolation tests where applicable. Recheck source/consent before execution and protected persistence, bind stale work to generation and prevent deletion resurrection. No administrative financial bypass. No secret/provider token/raw financial payloads in source, logs, CI artifacts or metrics. Synthetic-only offline defaults; opt-in sandbox uses authorized scoped secret storage, never chat-supplied production credentials. Live banking, money movement and external AI processing remain disabled.

## Test scenarios

| Test ID | Scenario | Expected result | Evidence |
|---|---|---|---|
| P1-10-TEST-001 | F1-008–010 duplicate/invalid/out-of-order events, replay/future timestamp. | Requirements/invariants enforced; actual command, environment and exit code retained | [Current evidence](reports/P1-10_REPORT.md) |
| P1-10-TEST-002 | Crash after inbox commit before enqueue; unscoped event cannot schedule financial effect. | Requirements/invariants enforced; actual command, environment and exit code retained | [Current evidence](reports/P1-10_REPORT.md) |
| P1-10-TEST-003 | Authorization and stale/revoked/cross-tenant negative cases for changed interfaces | Denied with no unauthorized effect or private metadata disclosure | [Current evidence](reports/P1-10_REPORT.md) |

Source integration coverage: F1-008,F1-009,F1-010,F1-035,F1-039. See [traceability](TRACEABILITY.md) for full catalog; these references do not replace additional task-specific tests or claim execution.

## Acceptance criteria

- [x] Every functional requirement and relevant original source acceptance obligation has actual evidence.
- [x] Task tests and affected existing regressions pass at required real integration/security level; missing mandatory evidence blocks acceptance.
- [x] API/schema/event/migration/rollback and documentation impacts are resolved; source facts, exact money and access/consent invariants preserved.
- [x] Report records commands, exit codes, environment, revisions, limitations, external capability status and downstream handoff.
- [x] Closure is recorded for the verified revision under [step policy](../STEP_ACCEPTANCE_POLICY.md). No independent step acceptance is required when checks pass, the approved plan is unchanged and no questions remain.

## Out of scope

Unassigned task implementation, Phase2 analytics, production release, provider purchases/agreements, new infrastructure, live customer data, unverified task/phase acceptance and future-phase execution. Optional direct Plaid/manual/CSV work requires its own approved scope; no adapter is added to satisfy a directory diagram.

## Documentation and ADR updates

Update the deliverable documents plus README/OpenAPI/client/environment examples/security contracts when changed. Apply lifecycle create/update/propose/defer gates. Record planning milestones and affected N+1/N+2 contracts in the report. Proposed provider/taxonomy/retention/financial semantics are reviewed, never silently accepted.

## Completion report and handoff

Write `reports/P1-10_REPORT.md` using [report template](../IMPLEMENTATION_REPORT_TEMPLATE.md) when execution begins; absence before then is expected. Include baseline, source revision, migration preservation/recovery and rollback/forward-fix strategy, actual test results, acceptance mapping, documentation impact, risks and concrete consumer handoff. This authorized implementation appends p110_0018, preserving all17 applied predecessors; shared migration/deployment requires separate authorization. Stop after this verified step completion or the actual pending decision/blocker; do not dispatch another task.


## PLAN-P1-HISTORY-001 — proposed planning follow-up

HIST-01 / HIST-02: **Qualified webhook ranges**. See the [source plan](HISTORY_STORAGE_SYNC_IMPROVEMENT_PLAN.md)
and its [planning integration report](reports/HISTORY_STORAGE_SYNC_PLANNING_REPORT.md).

Check signed range metadata independently for each event type, duplicates, reordered/lost events and missing ranges. A notification is only a wakeup until its range/completeness semantics are demonstrated. Unknown/missing metadata never proves no changes or authoritative deletion.

Status: proposed. This addendum preserves the task's existing status, accepted
revision/evidence and mandatory criteria. It is planning input for an explicitly
authorized follow-up or affected future step; material policy/contract changes
need their own decision. Section IDs are not new tasks or hard dependencies.
