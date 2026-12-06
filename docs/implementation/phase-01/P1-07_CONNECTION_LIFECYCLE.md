# P1-07 — Connection Lifecycle

Status: completed (implementer_verified at 7b9b2c4) | Phase: 1 | Criticality: high

## Objective

Model independent authorization/connectivity/coverage/enrichment states; map only schema-verified provider enums.

## Context and source requirements

Retain [Phase1 specification](../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) §§1.7, 1.18.1, 1.23; original task ID1.30.1 is preserved. Apply the approved CR-0001 amendment and accepted ADR-014/015. Read [pack gates](README.md), [provisional reconciliation](../../phases/PHASE_01_RECONCILIATION.md), root AGENTS, [execution protocol](../EXECUTION_PROTOCOL.md), [documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), actual accepted dependency reports and relevant source before editing.

## Dependencies and readiness

Recommended sequencing: P1-04 (accepted at ee51f48); P1-05 and P1-06 actual source/session/account contracts are also reused. Start dependencies: none. The maintainer's continuation selects this one full task under the approved Phase 1 execution baseline and advisory dependency policy. Accepted ADR-019 authorizes bounded existing-Profile Sandbox repair; initial ADR-018 linking stays unchanged. Runtime activation, deployment and phase acceptance remain separate.

## Pre-implementation audit

Verify branch/base revision, clean ownership and accepted dependency revisions. Inspect existing financial domain, provider contracts/gateway, namespace, consent and worker seams; classify reuse/adapt/missing/conflict. Run relevant existing baseline checks, record failures, unavailable environments and required decisions before changes. No manifest flag substitutes for evidence.

## Functional requirements

- Model independent authorization/connectivity/coverage/enrichment states; map only schema-verified provider enums.
- Implement repair, disconnect and unsupported-refresh feedback, cooldowns and truthful async states.

## Technical requirements and architecture constraints

- Unknown status never means healthy; late success cannot override revocation.
- Disconnect is independent of data deletion and upstream authorization.
- Reuse modular monolith, canonical domain and existing API/worker/database tooling. Explicit tenant/provider/environment/config/source context is mandatory. Membership, ownership, attribution, consent and external authorization remain independent.
- Exact minor-unit/Decimal money, original source versions, provenance, unknown values and atomic allocation conservation remain authoritative. No cross-currency aggregation or uncertain merge.

## Implementation steps

1. Complete and record the audit, contract mapping, affected docs and applicable decisions.
2. Implement only this task's smallest compatible change; coordinate shared migrations/API/locks and preserve unrelated work.
3. Execute the test matrix below plus relevant existing regression/security tests on isolated synthetic resources.
4. Record actual evidence, remaining limitations and source-bound handoff. Apply [step completion policy](../STEP_ACCEPTANCE_POLICY.md): close this step after verification if the plan is unchanged and no questions remain; otherwise request the actual decision/review.

## Deliverables

Code/configuration/tests required by the functional requirements, source-bound task report, and maintained contracts/runbooks: Connection state machine, lifecycle/error runbook. Reuse existing document paths where equivalent; draft new ADRs only at unused IDs with maintainer review.

## Security requirements

Server authorization on every object/list/filter/history/job/cache/export; actual non-bypass DB isolation tests where applicable. Recheck source/consent before execution and protected persistence, bind stale work to generation and prevent deletion resurrection. No administrative financial bypass. No secret/provider token/raw financial payloads in source, logs, CI artifacts or metrics. Synthetic-only offline defaults; opt-in sandbox uses authorized scoped secret storage, never chat-supplied production credentials. Live banking, money movement and external AI processing remain disabled.

## Test scenarios

| Test ID | Scenario | Expected result | Evidence |
|---|---|---|---|
| P1-07-TEST-001 | F1-030 disconnect stops applicable sync; repair and stale/out-of-order status cases. | Requirements/invariants enforced; actual command, environment and exit code retained | Verified: [report](reports/P1-07_REPORT.md) |
| P1-07-TEST-002 | Unknown enums and denied refresh do not imply new bank data. | Requirements/invariants enforced; actual command, environment and exit code retained | Verified: [report](reports/P1-07_REPORT.md) |
| P1-07-TEST-003 | Authorization and stale/revoked/cross-tenant negative cases for changed interfaces | Denied with no unauthorized effect or private metadata disclosure | Verified: [report](reports/P1-07_REPORT.md) |

Source integration coverage: F1-010,F1-017,F1-030,F1-034. See [traceability](TRACEABILITY.md) for full catalog; these references do not replace additional task-specific tests or claim execution.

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

Maintain [source-bound report](reports/P1-07_REPORT.md), including baseline, implementation revision, migration preservation/recovery and forward-fix strategy, actual tests, documentation, limitations and handoff. Append p107_0017 within this assigned lifecycle scope; no shared migration/deployment is authorized. Stop after this one verified step or a real pending decision/blocker; do not dispatch another task.
