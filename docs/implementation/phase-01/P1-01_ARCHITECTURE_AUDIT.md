# P1-01 — Architecture Audit

Status: Audit submitted for review | Phase: 1 | Criticality: high

## Objective

Reconcile accepted Phase0 closure revision, code/migrations, OpenAPI/client, workers, privacy and provider seams; rerun changed prerequisite checks.

## Context and source requirements

Retain [Phase1 specification](../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) §§1.1, 1.17, 1.29, 1.30, 1.34; original task ID1.30.1 is preserved. Apply the approved CR-0001 amendment and accepted ADR-014/015. Read [pack gates](README.md), [provisional reconciliation](../../phases/PHASE_01_RECONCILIATION.md), root AGENTS, [execution protocol](../EXECUTION_PROTOCOL.md), [documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), actual accepted dependency reports and relevant source before editing.

## Dependencies and readiness

No internal prerequisite task. The maintainer accepted P0-16 at `bfc08ae` and
authorized P1-01 as the next audit; see [acceptance](../phase-00/P0-16_ACCEPTANCE.md).
Dependencies are recommended ordering under the current policy. The full pack's
material proposals are not silently accepted. Perform this bounded source audit
and return the refreshed baseline/extension map for review before affected code changes.

## Pre-implementation audit

Verify branch/base revision, clean ownership and accepted dependency revisions. Inspect existing financial domain, provider contracts/gateway, namespace, consent and worker seams; classify reuse/adapt/missing/conflict. Run relevant existing baseline checks, record failures, unavailable environments and required decisions before changes. No manifest flag substitutes for evidence.

## Functional requirements

- Reconcile accepted Phase0 closure revision, code/migrations, OpenAPI/client, workers, privacy and provider seams; rerun changed prerequisite checks.
- Approve an extension map and obtain material ADR decisions before changing provider namespace, consent or source contracts.

## Technical requirements and architecture constraints

- No duplicate domain/store/framework; preserve all accepted IDs and applied migrations.
- Record actual dependency acceptance and independent implementation authorization.
- Reuse modular monolith, canonical domain and existing API/worker/database tooling. Explicit tenant/provider/environment/config/source context is mandatory. Membership, ownership, attribution, consent and external authorization remain independent.
- Exact minor-unit/Decimal money, original source versions, provenance, unknown values and atomic allocation conservation remain authoritative. No cross-currency aggregation or uncertain merge.

## Implementation steps

1. Complete and record the audit, contract mapping, affected docs and applicable decisions.
2. Implement only this task's smallest compatible change; coordinate shared migrations/API/locks and preserve unrelated work.
3. Execute the test matrix below plus relevant existing regression/security tests on isolated synthetic resources.
4. Record actual evidence, remaining limitations and source-bound handoff. Apply [step completion policy](../STEP_ACCEPTANCE_POLICY.md): close this step after verification if the plan is unchanged and no questions remain; otherwise request the actual decision/review.

## Deliverables

Code/configuration/tests required by the functional requirements, source-bound task report, and maintained contracts/runbooks: PHASE_01_RECONCILIATION.md; accepted ADRs and extension map. Reuse existing document paths where equivalent; draft new ADRs only at unused IDs with maintainer review.

## Security requirements

Server authorization on every object/list/filter/history/job/cache/export; actual non-bypass DB isolation tests where applicable. Recheck source/consent before execution and protected persistence, bind stale work to generation and prevent deletion resurrection. No administrative financial bypass. No secret/provider token/raw financial payloads in source, logs, CI artifacts or metrics. Synthetic-only offline defaults; opt-in sandbox uses authorized scoped secret storage, never chat-supplied production credentials. Live banking, money movement and external AI processing remain disabled.

## Test scenarios

| Test ID | Scenario | Expected result | Evidence |
|---|---|---|---|
| P1-01-TEST-001 | Reconciliation against sealed Phase0 revision and migration head. | Requirements/invariants enforced; actual command, environment and exit code retained | Pending |
| P1-01-TEST-002 | Detect changed/missing acceptance evidence; report actual scope/compatibility risks without automatic task-order blocking. | Requirements/invariants enforced; actual command, environment and exit code retained | Pending |
| P1-01-TEST-003 | Authorization and stale/revoked/cross-tenant negative cases for changed interfaces | Denied with no unauthorized effect or private metadata disclosure | Pending |

Source integration coverage: F1-028,F1-037. See [traceability](TRACEABILITY.md) for full catalog; these references do not replace additional task-specific tests or claim execution.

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

Write `reports/P1-01_REPORT.md` using [report template](../IMPLEMENTATION_REPORT_TEMPLATE.md) when execution begins; absence before then is expected. Include baseline, source revision, migration preservation/recovery and rollback/forward-fix strategy, actual test results, acceptance mapping, documentation impact, risks and concrete consumer handoff. No migrations are authorized by this planning draft. Stop after this verified step completion or the actual pending decision/blocker; do not dispatch another task.
