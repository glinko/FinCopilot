# P1-22 — Observability and Usage Control

Status: completed; implementer_verified at4ee0c06 | Phase: 1 | Criticality: high

## Objective

Reuse closed low-cardinality telemetry; add provider/webhook/sync/quality/privacy lag/error metrics and restricted operations dashboard/runbook.

### System administration planning boundary — 2026-12-08

The maintainer-accepted [System administrator overview](../../design/mockups/README.md)
is a design reference for diagnostic presentation and unknown/stale states only.
Its separate incident and conditional recovery examples do not add write controls
or console implementation to this task. Use the role contracts and existing
P1-22 scope when adapting the accepted overview.

Reconcile the [system administrator role boundary](../../product/SYSTEM_ADMINISTRATION.md)
and [PLAN-SYSTEM-ADMIN-001](../SYSTEM_ADMINISTRATION_PLAN.md) when defining restricted
diagnostic views. Reuse operator-only sanitized telemetry, minimum technical
projections, freshness/unknown semantics and existing private-network access.
No financial/source/consent inventory, arbitrary payload/command access or public
metrics listener is authorized. The separate system-console track, incident
writes, tenant registry and conditional operational controls need their own
reviewed contracts and scoped implementation assignment; they are not silently
added to P1-22 by this planning update. Existing task state/acceptance is unchanged.

## Context and source requirements

Retain [Phase1 specification](../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) §§1.23–1.24; original task ID1.30.1 is preserved. Apply the approved CR-0001 amendment and accepted ADR-014/015. Read [pack gates](README.md), [provisional reconciliation](../../phases/PHASE_01_RECONCILIATION.md), root AGENTS, [execution protocol](../EXECUTION_PROTOCOL.md), [documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), actual accepted dependency reports and relevant source before editing.

## Dependencies and readiness

Recommended dependencies: P1-03, P1-12 under the effective maintainer advisory-dependency rule. Actual scoped telemetry/usage implementation and evidence are recorded in the task report. Whole-phase gates include accepted Phase0 closure, current reconciliation, independently approved specification/pack and explicit Phase1 execution authorization.

## Pre-implementation audit

Verify branch/base revision, clean ownership and accepted dependency revisions. Inspect existing financial domain, provider contracts/gateway, namespace, consent and worker seams; classify reuse/adapt/missing/conflict. Run relevant existing baseline checks, record failures, unavailable environments and required decisions before changes. No manifest flag substitutes for evidence.

## Functional requirements

- Reuse closed low-cardinality telemetry; add provider/webhook/sync/quality/privacy lag/error metrics and restricted operations dashboard/runbook.
- Track measured calls separately from versioned cost estimates/invoices, enforce approved budgets/cooldowns and protect critical queue capacity.

## Technical requirements and architecture constraints

- No account/user/merchant/amount labels or raw cursors/tokens in logs.
- No invented billable rates, paid refresh or infrastructure resize from this task.
- Reuse modular monolith, canonical domain and existing API/worker/database tooling. Explicit tenant/provider/environment/config/source context is mandatory. Membership, ownership, attribution, consent and external authorization remain independent.
- Exact minor-unit/Decimal money, original source versions, provenance, unknown values and atomic allocation conservation remain authoritative. No cross-currency aggregation or uncertain merge.

## Implementation steps

1. Complete and record the audit, contract mapping, affected docs and applicable decisions.
2. Implement only this task's smallest compatible change; coordinate shared migrations/API/locks and preserve unrelated work.
3. Execute the test matrix below plus relevant existing regression/security tests on isolated synthetic resources.
4. Record actual evidence, remaining limitations and source-bound handoff. Apply [step completion policy](../STEP_ACCEPTANCE_POLICY.md): close this step after verification if the plan is unchanged and no questions remain; otherwise request the actual decision/review.

## Deliverables

Code/configuration/tests required by the functional requirements, source-bound task report, and maintained contracts/runbooks: PROVIDER_COST_MODEL, operations dashboards/alerts and resource evidence. Reuse existing document paths where equivalent; draft new ADRs only at unused IDs with maintainer review.

## Security requirements

Server authorization on every object/list/filter/history/job/cache/export; actual non-bypass DB isolation tests where applicable. Recheck source/consent before execution and protected persistence, bind stale work to generation and prevent deletion resurrection. No administrative financial bypass. No secret/provider token/raw financial payloads in source, logs, CI artifacts or metrics. Synthetic-only offline defaults; opt-in sandbox uses authorized scoped secret storage, never chat-supplied production credentials. Live banking, money movement and external AI processing remain disabled.

## Test scenarios

| Test ID | Scenario | Expected result | Evidence |
|---|---|---|---|
| P1-22-TEST-001 | F1-034 rate limits/coalescing and budget/circuit-breaker boundaries. | Requirements/invariants enforced; actual command, environment and exit code retained | [Verified report](reports/P1-22_REPORT.md) |
| P1-22-TEST-002 | F1-039 telemetry redaction; stalled sync/deletion alert fault and privacy queue starvation. | Requirements/invariants enforced; actual command, environment and exit code retained | [Verified report](reports/P1-22_REPORT.md) |
| P1-22-TEST-003 | Authorization and stale/revoked/cross-tenant negative cases for changed interfaces | Denied with no unauthorized effect or private metadata disclosure | [Verified report](reports/P1-22_REPORT.md) |

Source integration coverage: F1-034,F1-035,F1-039. See [traceability](TRACEABILITY.md) for full catalog; these references do not replace additional task-specific tests or claim execution.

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

Write `reports/P1-22_REPORT.md` using [report template](../IMPLEMENTATION_REPORT_TEMPLATE.md) when execution begins; absence before then is expected. Include baseline, source revision, migration preservation/recovery and rollback/forward-fix strategy, actual test results, acceptance mapping, documentation impact, risks and concrete consumer handoff. The assigned parallel batch reserves additive p122_0029 after p118_0028; all28 accepted predecessors remain immutable. Stop after this verified step completion or the actual pending decision/blocker; do not dispatch another task.


## P1-03 provider composition amendment — review proposal

Maintainer requested independent provider switching/composition. See
[ADR-016 proposal](../../decisions/ADR-016-provider-composition.md) and
[current client/routing boundary](../../providers/QUILTT_INTEGRATION.md).

Provider cost handoff: record acquisition/enrichment processing chain and operation volume by approved scope without financial values/identifiers in labels. Use actual versioned price units/currency/effective dates, quotas/bundles and budget approvals; unknown prices are not zero. Prefer bounded incremental work and explicit reprocessing idempotence over duplicate provider calls. Do not dispatch data to extra providers merely to compare results/prices, and account for Environment-wide upstream enrichment that already occurs before local routing selection.
This amends the design handoff; no implementation of this task is claimed by P1-03.


## PLAN-P1-HISTORY-001 — proposed planning follow-up

HIST-04 / HIST-07: **Measured provider calls and budgets**. See the [source plan](HISTORY_STORAGE_SYNC_IMPROVEMENT_PLAN.md)
and its [planning integration report](reports/HISTORY_STORAGE_SYNC_PLANNING_REPORT.md).

Measure attempts/retries, inventory/schema checks, pages/records and changed/unchanged observations, enrichment reads/submissions and forced refresh separately. Benchmark identical synthetic 1/24-month and 10,000-transaction scenarios. Distinguish measured requests, versioned contractual rate-card estimates and actual invoices; no fixed savings claim. Keep private scoped usage ledgers authorized, public labels bounded, and privacy/revoke/delete work independent of financial sync quotas.

Status: proposed. This addendum preserves the task's existing status, accepted
revision/evidence and mandatory criteria. It is planning input for an explicitly
authorized follow-up or affected future step; material policy/contract changes
need their own decision. Section IDs are not new tasks or hard dependencies.
