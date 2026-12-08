# P1-20 — Financial API and Frontend

Status: completed, implementer_verified; ADR-022 recipient read/list API/UI approved; see [report](reports/P1-20_REPORT.md) | Phase: 1 | Criticality: high

## Objective

Extend existing typed API/client/BFF/shell with connection/account/transaction history/classification/allocation/review/readiness views.

## Context and source requirements

Retain [Phase1 specification](../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) §§1.6–1.7, 1.20–1.21; original task ID1.30.1 is preserved. Apply the approved CR-0001 amendment and accepted ADR-014/015. Read [pack gates](README.md), [provisional reconciliation](../../phases/PHASE_01_RECONCILIATION.md), root AGENTS, [execution protocol](../EXECUTION_PROTOCOL.md), [documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), actual accepted dependency reports and relevant source before editing.

## Dependencies and readiness

Recommended task dependencies under the effective [maintainer amendment](../MAINTAINER_CONTINUATION_DECISION.md): P1-06, P1-07, P1-14, P1-15, P1-17, P1-19, P1-21. Existing source-owner/consent/session/read/review contracts are reused; P1-21 async export/erasure and retention work remains separate and is not simulated. Actual status/evidence is in the manifest/report. Independent phase acceptance and separate deployment/provider gates remain.

## Pre-implementation audit

Verify branch/base revision, clean ownership and accepted dependency revisions. Inspect existing financial domain, provider contracts/gateway, namespace, consent and worker seams; classify reuse/adapt/missing/conflict. Run relevant existing baseline checks, record failures, unavailable environments and required decisions before changes. No manifest flag substitutes for evidence.

## Functional requirements

- Extend existing typed API/client/BFF/shell with connection/account/transaction history/classification/allocation/review/readiness views.
- Implement bounded server filters/search/stable pagination, revision-conflict save/cancel, accessible loading/partial/empty/error/stale states and privacy navigation.
- Per accepted ADR-022, present already issued ADR-021 synthetic grants through read/list API and tenant-bound recipient pages. Preserve the exact eight-field allowlist and source/consent/membership invalidation; no sharing writer, role enrollment or bank/source navigation.

## Technical requirements and architecture constraints

- Never fetch entire history for frontend filters or mutate bank facts.
- Preserve session/tenant switch invalidation and server authorization for objects/counts/history/search/exports.
- Reuse modular monolith, canonical domain and existing API/worker/database tooling. Explicit tenant/provider/environment/config/source context is mandatory. Membership, ownership, attribution, consent and external authorization remain independent.
- Exact minor-unit/Decimal money, original source versions, provenance, unknown values and atomic allocation conservation remain authoritative. No cross-currency aggregation or uncertain merge.

## Implementation steps

1. Complete and record the audit, contract mapping, affected docs and applicable decisions.
2. Implement only this task's smallest compatible change; coordinate shared migrations/API/locks and preserve unrelated work.
3. Execute the test matrix below plus relevant existing regression/security tests on isolated synthetic resources.
4. Record actual evidence, remaining limitations and source-bound handoff. Apply [step completion policy](../STEP_ACCEPTANCE_POLICY.md): close this step after verification if the plan is unchanged and no questions remain; otherwise request the actual decision/review.

## Deliverables

Code/configuration/tests required by the functional requirements, source-bound task report, and maintained contracts/runbooks: OpenAPI/client and UI/API boundary docs, browser tests. Reuse existing document paths where equivalent; draft new ADRs only at unused IDs with maintainer review.

## Security requirements

Server authorization on every object/list/filter/history/job/cache/export; actual non-bypass DB isolation tests where applicable. Recheck source/consent before execution and protected persistence, bind stale work to generation and prevent deletion resurrection. No administrative financial bypass. No secret/provider token/raw financial payloads in source, logs, CI artifacts or metrics. Synthetic-only offline defaults; opt-in sandbox uses authorized scoped secret storage, never chat-supplied production credentials. Live banking, money movement and external AI processing remain disabled.

## Test scenarios

| Test ID | Scenario | Expected result | Evidence |
|---|---|---|---|
| P1-20-TEST-001 | Browser connect→import→review→repair/disconnect/privacy flows with real backend contracts. | Requirements/invariants enforced; actual command, environment and exit code retained | [Verified source and results](reports/P1-20_REPORT.md) |
| P1-20-TEST-002 | F1-032/033/037 tenant/subset/limited-projection negatives; large exact Money and keyboard states. | Requirements/invariants enforced; actual command, environment and exit code retained | [Verified source and results](reports/P1-20_REPORT.md) |
| P1-20-TEST-003 | Authorization and stale/revoked/cross-tenant negative cases for changed interfaces | Denied with no unauthorized effect or private metadata disclosure | [Verified source and results](reports/P1-20_REPORT.md) |

Source integration coverage: F1-002,F1-005,F1-022,F1-023,F1-032,F1-033,F1-037,F1-040. See [traceability](TRACEABILITY.md) for full catalog; these references do not replace additional task-specific tests or claim execution.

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

Write `reports/P1-20_REPORT.md` using [report template](../IMPLEMENTATION_REPORT_TEMPLATE.md) when execution begins; absence before then is expected. Include baseline, source revision, migration preservation/recovery and rollback/forward-fix strategy, actual test results, acceptance mapping, documentation impact, risks and concrete consumer handoff. No migrations are authorized by this planning draft. Stop after this verified step completion or the actual pending decision/blocker; do not dispatch another task.


## P1-03 provider composition amendment — review proposal

Maintainer requested independent provider switching/composition. See
[ADR-016 proposal](../../decisions/ADR-016-provider-composition.md) and
[current client/routing boundary](../../providers/QUILTT_INTEGRATION.md).

Provider composition handoff: expose provider/capability/readiness and controlled migration state clearly, while financial UI remains based on canonical APIs. No client-supplied route/reference/feature flag grants access. Changing enrichment must not rewrite bank history or user confirmation. Present any required bank reauthorization/cutover and pending/unknown results honestly; no one-click seamless migration claim until implemented and tested.
This amends the design handoff; no implementation of this task is claimed by P1-03.


## PLAN-P1-HISTORY-001 — proposed planning follow-up

HIST-03: **Read local history without provider calls**. See the [source plan](HISTORY_STORAGE_SYNC_IMPROVEMENT_PLAN.md)
and its [planning integration report](reports/HISTORY_STORAGE_SYNC_PLANNING_REPORT.md).

Plan lists/details/filters against the canonical PostgreSQL repository, with zero provider calls on opening/reopening history. Refresh requests a separate bounded job. Verify authorized stored-history reads during provider outage, cross-tenant/source denial and visible stale/partial states. Local retention, permission to view and permission to acquire new facts remain independent.

Status: proposed. This addendum preserves the task's existing status, accepted
revision/evidence and mandatory criteria. It is planning input for an explicitly
authorized follow-up or affected future step; material policy/contract changes
need their own decision. Section IDs are not new tasks or hard dependencies.
