# P1-24 — Extended Mock Provider

Status: completed; implementer_verified at4ee0c06 | Phase: 1 | Criticality: high

## Objective

Extend accepted deterministic synthetic generator/Mock with15 specified failure/lifecycle scenarios and separate expected canonical/event/quality outcomes.

## Context and source requirements

Retain [Phase1 specification](../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) §§1.28.2; original task ID1.30.1 is preserved. Apply the approved CR-0001 amendment and accepted ADR-014/015. Read [pack gates](README.md), [provisional reconciliation](../../phases/PHASE_01_RECONCILIATION.md), root AGENTS, [execution protocol](../EXECUTION_PROTOCOL.md), [documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), actual accepted dependency reports and relevant source before editing.

## Dependencies and readiness

Recommended dependencies: P1-09, P1-10 under the effective maintainer advisory-dependency rule. The maintainer assigned this task in the bounded P1-21/P1-22/P1-24 batch. Source-bound reports and actual tests determine readiness; open independent follow-ups do not automatically block work. Phase closure and production connectivity remain separate decisions.

## Pre-implementation audit

Verify branch/base revision, clean ownership and accepted dependency revisions. Inspect existing financial domain, provider contracts/gateway, namespace, consent and worker seams; classify reuse/adapt/missing/conflict. Run relevant existing baseline checks, record failures, unavailable environments and required decisions before changes. No manifest flag substitutes for evidence.

## Functional requirements

- Extend accepted deterministic synthetic generator/Mock with15 specified failure/lifecycle scenarios and separate expected canonical/event/quality outcomes.
- Add authorized seeds for delayed/reordered data, lease/crash/revocation/partial snapshot/identity/enrichment cases.

## Technical requirements and architecture constraints

- Never encode expected answers as runtime-visible input or use real/customer records.
- Mock success does not verify Quiltt/FinGoal/business coverage or commercial rights.
- Reuse modular monolith, canonical domain and existing API/worker/database tooling. Explicit tenant/provider/environment/config/source context is mandatory. Membership, ownership, attribution, consent and external authorization remain independent.
- Exact minor-unit/Decimal money, original source versions, provenance, unknown values and atomic allocation conservation remain authoritative. No cross-currency aggregation or uncertain merge.

## Implementation steps

1. Complete and record the audit, contract mapping, affected docs and applicable decisions.
2. Implement only this task's smallest compatible change; coordinate shared migrations/API/locks and preserve unrelated work.
3. Execute the test matrix below plus relevant existing regression/security tests on isolated synthetic resources.
4. Record actual evidence, remaining limitations and source-bound handoff. Apply [step completion policy](../STEP_ACCEPTANCE_POLICY.md): close this step after verification if the plan is unchanged and no questions remain; otherwise request the actual decision/review.

## Deliverables

Delivered opt-in `synthetic/scenarios.py`, dedicated scenario and10000 golden
tests, independent evaluation-only oracle and the
[catalog/reproduction runbook](../../development/MOCK_SCENARIOS.md). Native524-case
PG/broker regression and the exact10000/two-replay golden pass; see the
[verified report](reports/P1-24_REPORT.md). Mock evidence establishes no vendor rights.

Code/configuration/tests required by the functional requirements, source-bound task report, and maintained contracts/runbooks: Synthetic scenario catalog, independent oracle and reproduction commands. Reuse existing document paths where equivalent; draft new ADRs only at unused IDs with maintainer review.

## Security requirements

Server authorization on every object/list/filter/history/job/cache/export; actual non-bypass DB isolation tests where applicable. Recheck source/consent before execution and protected persistence, bind stale work to generation and prevent deletion resurrection. No administrative financial bypass. No secret/provider token/raw financial payloads in source, logs, CI artifacts or metrics. Synthetic-only offline defaults; opt-in sandbox uses authorized scoped secret storage, never chat-supplied production credentials. Live banking, money movement and external AI processing remain disabled.

## Test scenarios

| Test ID | Scenario | Expected result | Evidence |
|---|---|---|---|
| P1-24-TEST-001 | All15 scenarios reproduce from seed, fault/recovery assert final facts and events. | Requirements/invariants enforced; actual command, environment and exit code retained | [Verified report](reports/P1-24_REPORT.md) |
| P1-24-TEST-002 | F1-036 exact10000-record golden dataset and no repeated financial effects. | Requirements/invariants enforced; actual command, environment and exit code retained | [Verified report](reports/P1-24_REPORT.md) |
| P1-24-TEST-003 | Authorization and stale/revoked/cross-tenant negative cases for changed interfaces | Denied with no unauthorized effect or private metadata disclosure | [Verified report](reports/P1-24_REPORT.md) |

Source integration coverage: F1-008,F1-010,F1-012,F1-013,F1-014,F1-015,F1-017,F1-019,F1-029,F1-032,F1-036,F1-038. See [traceability](TRACEABILITY.md) for full catalog; these references do not replace additional task-specific tests or claim execution.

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

Write `reports/P1-24_REPORT.md` using [report template](../IMPLEMENTATION_REPORT_TEMPLATE.md) when execution begins; absence before then is expected. Include baseline, source revision, migration preservation/recovery and rollback/forward-fix strategy, actual test results, acceptance mapping, documentation impact, risks and concrete consumer handoff. No migrations are authorized by this planning draft. Stop after this verified step completion or the actual pending decision/blocker; do not dispatch another task.
