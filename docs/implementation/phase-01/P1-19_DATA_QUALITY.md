# P1-19 — Data Quality Engine

Status: completed, maintainer_accepted at `17792b52a01ec1f5a0ec2709e95bf4f5327cd5ee`; tested source dccfa6c | Phase: 1 | Criticality: high

## Objective

Evaluate freshness/coverage/uniqueness/reconciliation/enrichment/attribution/authorization independently with explicit denominators.

## Context and source requirements

Retain [Phase1 specification](../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) §§1.16, 1.19, 1.32; original task ID1.30.1 is preserved. Apply the approved CR-0001 amendment and accepted ADR-014/015. Read [pack gates](README.md), [provisional reconciliation](../../phases/PHASE_01_RECONCILIATION.md), root AGENTS, [execution protocol](../EXECUTION_PROTOCOL.md), [documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), actual accepted dependency reports and relevant source before editing.

## Dependencies and readiness

Recommended dependencies: P1-13, P1-14, verified against actual accepted interfaces and reports. Explicit maintainer assignment authorized P1-19. No predecessor is reopened or marked blocked. Whole-phase gates include accepted Phase0 closure, current reconciliation, independently approved specification/pack and explicit Phase1 execution authorization.

## Pre-implementation audit

Verify branch/base revision, clean ownership and accepted dependency revisions. Inspect existing financial domain, provider contracts/gateway, namespace, consent and worker seams; classify reuse/adapt/missing/conflict. Run relevant existing baseline checks, record failures, unavailable environments and required decisions before changes. No manifest flag substitutes for evidence.

## Functional requirements

- Evaluate freshness/coverage/uniqueness/reconciliation/enrichment/attribution/authorization independently with explicit denominators.
- Provide capability/scope/purpose-specific readiness ready/with warnings/not_ready/unknown without leaking account references.

## Technical requirements and architecture constraints

- No complete claim from successful processing or empty/incomplete history.
- Readiness contracts only; future obligations/analytics algorithms remain unknown/unimplemented.
- Reuse modular monolith, canonical domain and existing API/worker/database tooling. Explicit tenant/provider/environment/config/source context is mandatory. Membership, ownership, attribution, consent and external authorization remain independent.
- Exact minor-unit/Decimal money, original source versions, provenance, unknown values and atomic allocation conservation remain authoritative. No cross-currency aggregation or uncertain merge.

## Implementation steps

1. Complete and record the audit, contract mapping, affected docs and applicable decisions.
2. Implement only this task's smallest compatible change; coordinate shared migrations/API/locks and preserve unrelated work.
3. Execute the test matrix below plus relevant existing regression/security tests on isolated synthetic resources.
4. Record actual evidence, remaining limitations and source-bound handoff. Apply [step completion policy](../STEP_ACCEPTANCE_POLICY.md): close this step after verification if the plan is unchanged and no questions remain; otherwise request the actual decision/review.

## Deliverables

Code/configuration/tests required by the functional requirements, source-bound task report, and maintained contracts/runbooks: DATA_QUALITY/readiness definitions and Phase2 handoff. Reuse existing document paths where equivalent; draft new ADRs only at unused IDs with maintainer review.

## Security requirements

Server authorization on every object/list/filter/history/job/cache/export; actual non-bypass DB isolation tests where applicable. Recheck source/consent before execution and protected persistence, bind stale work to generation and prevent deletion resurrection. No administrative financial bypass. No secret/provider token/raw financial payloads in source, logs, CI artifacts or metrics. Synthetic-only offline defaults; opt-in sandbox uses authorized scoped secret storage, never chat-supplied production credentials. Live banking, money movement and external AI processing remain disabled.

## Test scenarios

| Test ID | Scenario | Expected result | Evidence |
|---|---|---|---|
| P1-19-TEST-001 | F1-040 stale balances/history and no reliable timestamps block/qualify capability. | Requirements/invariants enforced; actual command, environment and exit code retained | [Actual evidence and limits](reports/P1-19_REPORT.md) |
| P1-19-TEST-002 | F1-028 grouped currency, missing coverage, restricted account IDs/counts and zero denominators. | Requirements/invariants enforced; actual command, environment and exit code retained | [Actual evidence and limits](reports/P1-19_REPORT.md) |
| P1-19-TEST-003 | Authorization and stale/revoked/cross-tenant negative cases for changed interfaces | Denied with no unauthorized effect or private metadata disclosure | [Actual evidence and limits](reports/P1-19_REPORT.md) |

Source integration coverage: F1-027,F1-028,F1-032,F1-040. See [traceability](TRACEABILITY.md) for full catalog; these references do not replace additional task-specific tests or claim execution.

## Acceptance criteria

- [x] Every functional requirement and relevant original source acceptance obligation has actual evidence.
- [ ] Task tests and affected existing regressions pass at required real integration/security level; missing mandatory evidence blocks acceptance.
- [x] API/schema/event/migration/rollback and documentation impacts are resolved; source facts, exact money and access/consent invariants preserved.
- [x] Report records commands, exit codes, environment, revisions, limitations, external capability status and downstream handoff.
- [ ] Closure is recorded for the verified revision under [step policy](../STEP_ACCEPTANCE_POLICY.md). No independent step acceptance is required when checks pass, the approved plan is unchanged and no questions remain.

## Out of scope

Unassigned task implementation, Phase2 analytics, production release, provider purchases/agreements, new infrastructure, live customer data, automatic task acceptance and future-phase execution. Optional direct Plaid/manual/CSV work requires its own approved scope; no adapter is added to satisfy a directory diagram.

## Documentation and ADR updates

Update the deliverable documents plus README/OpenAPI/client/environment examples/security contracts when changed. Apply lifecycle create/update/propose/defer gates. Record planning milestones and affected N+1/N+2 contracts in the report. Proposed provider/taxonomy/retention/financial semantics are reviewed, never silently accepted.

## Completion report and handoff

Write `reports/P1-19_REPORT.md` using [report template](../IMPLEMENTATION_REPORT_TEMPLATE.md) when execution begins; absence before then is expected. Include baseline, source revision, migration preservation/recovery and rollback/forward-fix strategy, actual test results, acceptance mapping, documentation impact, risks and concrete consumer handoff. The original draft alone authorized no migration; explicit assignment authorized additive0027, now task-focused verified. Its acceptance pin remains pending review. Stop after this verified step completion or the actual pending decision/blocker; do not dispatch another task.


## PLAN-P1-HISTORY-001 — proposed planning follow-up

HIST-03 / HIST-04: **Qualified local-history freshness**. See the [source plan](HISTORY_STORAGE_SYNC_IMPROVEMENT_PLAN.md)
and its [planning integration report](reports/HISTORY_STORAGE_SYNC_PLANNING_REPORT.md).

Keep local write time, trustworthy source freshness, history coverage/gaps, enrichment coverage and background-work status distinct. Provider outage must not erase authorized stored facts or turn partial history into complete/fresh data. Readiness for later analytics must carry those qualifications.

Status: proposed. This addendum preserves the task's existing status, accepted
revision/evidence and mandatory criteria. It is planning input for an explicitly
authorized follow-up or affected future step; material policy/contract changes
need their own decision. Section IDs are not new tasks or hard dependencies.


## Actual review item

Implementation and17 task-specific real PostgreSQL/broker cases are verified at
dccfa6c5077028a2719ff721847cd89a685efa24. Full regression is red on the unchanged maximum24-month demo reset;
the identical failure reproduces on accepted main c7b98a8 without P1-19. See the
report for both failed profiles and focused migration/restore evidence. Keep
P1-18 accepted with this newly observed follow-up; do not invent a dependency
block or report full CI passing. Decide the bounded reset-performance repair or
explicit handling of this baseline failure before P1-19 closure. This concrete
failed check is the reason for a review exception under STEP_ACCEPTANCE_POLICY,
not a restored blanket independent-review gate. P1-20 is not started.

Maintainer accepted this scoped result2026-12-07 and separately assigned the
reset-performance repair/full regression. Historical failures above stay failures;
the review item is resolved by explicit maintainer acceptance, not a fabricated
all-green result. See the report acceptance addendum.
