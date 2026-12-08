# P1-25 — Security and Integration Testing

Status: review; functional/security evidence ready, further load testing deferred by maintainer2026-12-08 | Phase: 1 | Criticality: critical

## Objective

Run complete F1-001–040 lifecycle matrix across deterministic tests, real non-bypass PostgreSQL, real broker/workers and browser.

## Context and source requirements

Retain [Phase1 specification](../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) §§1.25, 1.28, 1.31; original task ID1.30.1 is preserved. Apply the approved CR-0001 amendment and accepted ADR-014/015. Read [pack gates](README.md), [provisional reconciliation](../../phases/PHASE_01_RECONCILIATION.md), root AGENTS, [execution protocol](../EXECUTION_PROTOCOL.md), [documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), actual accepted dependency reports and relevant source before editing.

## Dependencies and readiness

Hard task dependencies: P1-01, P1-02, P1-03, P1-04, P1-05, P1-06, P1-07, P1-08, P1-09, P1-10, P1-11, P1-12, P1-13, P1-14, P1-15, P1-16, P1-17, P1-18, P1-19, P1-20, P1-21, P1-22, P1-24. Start dependency: P1-01, permitting only separately assigned preliminary test/security planning after whole-phase authorization. Hard dependencies still gate full implementation review and acceptance. All task statuses remain pending. Whole-phase gates include accepted Phase0 closure, current reconciliation, independently approved specification/pack and explicit Phase1 execution authorization.

## Pre-implementation audit

Verify branch/base revision, clean ownership and accepted dependency revisions. Inspect existing financial domain, provider contracts/gateway, namespace, consent and worker seams; classify reuse/adapt/missing/conflict. Run relevant existing baseline checks, record failures, unavailable environments and required decisions before changes. No manifest flag substitutes for evidence.

## Functional requirements

- Run complete F1-001–040 lifecycle matrix across deterministic tests, real non-bypass PostgreSQL, real broker/workers and browser.
- Execute required opt-in provider contracts separately from mock claims; record unresolved external items as blockers.
- Measure synthetic load targets1.28.3 on approved measured capacity; report actual latency/recovery/query plans and resource limits.

## Technical requirements and architecture constraints

- Mandatory security/financial checks cannot be waived or silently skipped.
- No paid provider load, shared production DB reset or new capacity without approval.
- Reuse modular monolith, canonical domain and existing API/worker/database tooling. Explicit tenant/provider/environment/config/source context is mandatory. Membership, ownership, attribution, consent and external authorization remain independent.
- Exact minor-unit/Decimal money, original source versions, provenance, unknown values and atomic allocation conservation remain authoritative. No cross-currency aggregation or uncertain merge.

## Implementation steps

1. Complete and record the audit, contract mapping, affected docs and applicable decisions.
2. Implement only this task's smallest compatible change; coordinate shared migrations/API/locks and preserve unrelated work.
3. Execute the test matrix below plus relevant existing regression/security tests on isolated synthetic resources.
4. Record actual evidence, remaining limitations and source-bound handoff. Apply [step completion policy](../STEP_ACCEPTANCE_POLICY.md): close this step after verification if the plan is unchanged and no questions remain; otherwise request the actual decision/review.

## Deliverables

Code/configuration/tests required by the functional requirements, source-bound task report, and maintained contracts/runbooks: Source-bound full test/security/load evidence and CI references. Reuse existing document paths where equivalent; draft new ADRs only at unused IDs with maintainer review.

## Security requirements

Server authorization on every object/list/filter/history/job/cache/export; actual non-bypass DB isolation tests where applicable. Recheck source/consent before execution and protected persistence, bind stale work to generation and prevent deletion resurrection. No administrative financial bypass. No secret/provider token/raw financial payloads in source, logs, CI artifacts or metrics. Synthetic-only offline defaults; opt-in sandbox uses authorized scoped secret storage, never chat-supplied production credentials. Live banking, money movement and external AI processing remain disabled.

## Test scenarios

| Test ID | Scenario | Expected result | Evidence |
|---|---|---|---|
| P1-25-TEST-001 | All40 source test IDs plus additional signature/session/lease/restore/race negatives. | Requirements/invariants enforced; actual command, environment and exit code retained | All40 executed; source-bound unit/worker/golden matrix in report |
| P1-25-TEST-002 | 25000-record profile,100 connections,1000-event burst,1M-record aggregate,50 API clients and forced worker restart on isolated approved test resources. | Requirements/invariants enforced; actual command, environment and exit code retained | Partial:25k/100/1000 pass, actual worker restart covered; API load fails;1M unexecuted. Further load deferred by maintainer2026-12-08 |
| P1-25-TEST-003 | Authorization and stale/revoked/cross-tenant negative cases for changed interfaces | Denied with no unauthorized effect or private metadata disclosure | Actual restricted PG/broker and OIDC/browser checks pass; see report |

Source integration coverage: F1-001–F1-040. See [traceability](TRACEABILITY.md) for full catalog; these references do not replace additional task-specific tests or claim execution.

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

Write `reports/P1-25_REPORT.md` using [report template](../IMPLEMENTATION_REPORT_TEMPLATE.md) when execution begins; absence before then is expected. Include baseline, source revision, migration preservation/recovery and rollback/forward-fix strategy, actual test results, acceptance mapping, documentation impact, risks and concrete consumer handoff. No migrations are authorized by this planning draft. Stop after this verified step completion or the actual pending decision/blocker; do not dispatch another task.


## PLAN-P1-HISTORY-001 — proposed planning follow-up

HIST-02 / HIST-03 / HIST-04 / HIST-05 / HIST-06 / HIST-07: **History optimization regression plan**. See the [source plan](HISTORY_STORAGE_SYNC_IMPROVEMENT_PLAN.md)
and its [planning integration report](reports/HISTORY_STORAGE_SYNC_PLANNING_REPORT.md).

Before adopting the affected optimizations, require exact result equivalence against full-reference reconciliation, zero-call local reads, unchanged enrichment idempotency, actual restricted DB/broker crash/revocation/pagination negatives, scoped export/deletion and protected restore-time anti-resurrection. Retain existing evidence and failures; planned scenarios here are not executed tests or automatic task-completion claims.

Status: proposed. This addendum preserves the task's existing status, accepted
revision/evidence and mandatory criteria. It is planning input for an explicitly
authorized follow-up or affected future step; material policy/contract changes
need their own decision. Section IDs are not new tasks or hard dependencies.


## Current execution authorization — 2026-12-08

Maintainer explicitly assigned this step with parallel subagents and selected optional P1-23 separately. Execution is in progress from merged9e386715; relevant prerequisites including P1-21/22/24 are actually accepted at9812b54. Historical draft/all-pending text above is superseded by current evidence and effective step/advisory dependency policies. Preserve all security/financial checks. New CSV source will receive integration coverage after its bounded contract is delivered; it does not invalidate existing source-bound baseline evidence. No P1-26 or Phase2 execution is authorized.

## Review scope and load deferral — 2026-12-08

The maintainer subsequently deferred further load testing on the current limited
machine. Functional/security and browser evidence is ready for review; remaining
performance work is explicitly deferred, not passed or accepted. Preserve all
failures and unchanged targets. Resume load testing on a representative selected
environment with fresh capacity/source evidence; no resource resize or additional
run is authorized by this note. The current step is review, not completed; no
mandatory financial/security check is waived and no phase approval is inferred.
