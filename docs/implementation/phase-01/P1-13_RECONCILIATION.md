# P1-13 — Transaction Reconciliation

Status: completed; implementer_verified at74b42d947fd790ece78c7293b3080513cc088dfe | Phase: 1 | Criticality: critical

## Objective

Handle explicit pending→posted links, revisions, verified removals and reconnection identity while retaining history.

## Context and source requirements

Retain [Phase1 specification](../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) §§1.11, 1.17, 1.22; original task ID1.30.1 is preserved. Apply the approved CR-0001 amendment and accepted ADR-014/015. Read [pack gates](README.md), [provisional reconciliation](../../phases/PHASE_01_RECONCILIATION.md), root AGENTS, [execution protocol](../EXECUTION_PROTOCOL.md), [documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), actual accepted dependency reports and relevant source before editing.

## Dependencies and readiness

Recommended predecessors: P1-09, P1-12; actual interfaces verified. Start dependencies: none; this pack grants no preliminary implementation authority. Current states/evidence are recorded in the manifest/report. Whole-phase gates include accepted Phase0 closure, current reconciliation, independently approved specification/pack and explicit Phase1 execution authorization.

## Pre-implementation audit

Verify branch/base revision, clean ownership and accepted dependency revisions. Inspect existing financial domain, provider contracts/gateway, namespace, consent and worker seams; classify reuse/adapt/missing/conflict. Run relevant existing baseline checks, record failures, unavailable environments and required decisions before changes. No manifest flag substitutes for evidence.

## Functional requirements

- Handle explicit pending→posted links, revisions, verified removals and reconnection identity while retaining history.
- Keep uncertain matches as review candidates, preserve confirmed decisions when identity proven and invalidate/revalidate allocations on source changes.

## Technical requirements and architecture constraints

- Similar date/merchant/amount never justifies automatic merge.
- Partial captures, multiple captures, genuine duplicates and incomplete snapshots remain distinct.
- Reuse modular monolith, canonical domain and existing API/worker/database tooling. Explicit tenant/provider/environment/config/source context is mandatory. Membership, ownership, attribution, consent and external authorization remain independent.
- Exact minor-unit/Decimal money, original source versions, provenance, unknown values and atomic allocation conservation remain authoritative. No cross-currency aggregation or uncertain merge.

## Implementation steps

1. Complete and record the audit, contract mapping, affected docs and applicable decisions.
2. Implement only this task's smallest compatible change; coordinate shared migrations/API/locks and preserve unrelated work.
3. Execute the test matrix below plus relevant existing regression/security tests on isolated synthetic resources.
4. Record actual evidence, remaining limitations and source-bound handoff. Apply [step completion policy](../STEP_ACCEPTANCE_POLICY.md): close this step after verification if the plan is unchanged and no questions remain; otherwise request the actual decision/review.

## Deliverables

Code/configuration/tests required by the functional requirements, source-bound task report, and maintained contracts/runbooks: TRANSACTION_LIFECYCLE, identity evidence and migration/review rules. Reuse existing document paths where equivalent; draft new ADRs only at unused IDs with maintainer review.

## Security requirements

Server authorization on every object/list/filter/history/job/cache/export; actual non-bypass DB isolation tests where applicable. Recheck source/consent before execution and protected persistence, bind stale work to generation and prevent deletion resurrection. No administrative financial bypass. No secret/provider token/raw financial payloads in source, logs, CI artifacts or metrics. Synthetic-only offline defaults; opt-in sandbox uses authorized scoped secret storage, never chat-supplied production credentials. Live banking, money movement and external AI processing remain disabled.

## Test scenarios

| Test ID | Scenario | Expected result | Evidence |
|---|---|---|---|
| P1-13-TEST-001 | F1-013–018 exact golden lifecycle results, no double count or lost genuine purchase. | Requirements/invariants enforced; actual command, environment and exit code retained | [Verified source](reports/P1-13_REPORT.md) |
| P1-13-TEST-002 | F1-038 partial snapshot cannot remove; competing source revision atomically rejects stale state. | Requirements/invariants enforced; actual command, environment and exit code retained | [Verified source](reports/P1-13_REPORT.md) |
| P1-13-TEST-003 | Authorization and stale/revoked/cross-tenant negative cases for changed interfaces | Denied with no unauthorized effect or private metadata disclosure | [Verified source](reports/P1-13_REPORT.md) |

Source integration coverage: F1-013,F1-014,F1-015,F1-016,F1-017,F1-018,F1-038. See [traceability](TRACEABILITY.md) for full catalog; these references do not replace additional task-specific tests or claim execution.

## Acceptance criteria

- [x] Every functional requirement and relevant original source acceptance obligation has actual evidence.
- [x] Task tests and affected existing regressions pass at required real integration/security level; missing mandatory evidence blocks acceptance.
- [x] API/schema/event/migration/rollback and documentation impacts are resolved; source facts, exact money and access/consent invariants preserved.
- [x] Report records commands, exit codes, environment, revisions, limitations, external capability status and downstream handoff.
- [x] Closure is recorded for the verified revision under [step policy](../STEP_ACCEPTANCE_POLICY.md). No independent step acceptance is required when checks pass, the approved plan is unchanged and no questions remain.

## Out of scope

Unassigned task implementation, Phase2 analytics, production release, provider purchases/agreements, new infrastructure, live customer data, unverified acceptance and future-phase execution. Optional direct Plaid/manual/CSV work requires its own approved scope; no adapter is added to satisfy a directory diagram.

## Documentation and ADR updates

Update the deliverable documents plus README/OpenAPI/client/environment examples/security contracts when changed. Apply lifecycle create/update/propose/defer gates. Record planning milestones and affected N+1/N+2 contracts in the report. Proposed provider/taxonomy/retention/financial semantics are reviewed, never silently accepted.

## Completion report and handoff

Write `reports/P1-13_REPORT.md` using [report template](../IMPLEMENTATION_REPORT_TEMPLATE.md) when execution begins; absence before then is expected. Include baseline, source revision, migration preservation/recovery and rollback/forward-fix strategy, actual test results, acceptance mapping, documentation impact, risks and concrete consumer handoff. Additive0021 passed isolated clean/protected recovery verification; shared deployment is separate. Stop after this verified step completion or the actual pending decision/blocker; do not dispatch another task.


## P1-03 provider composition amendment — review proposal

Maintainer requested independent provider switching/composition. See
[ADR-016 proposal](../../decisions/ADR-016-provider-composition.md) and
[current client/routing boundary](../../providers/QUILTT_INTEGRATION.md).

Provider cutover handoff: support an explicit source migration boundary, provider-specific checkpoints, overlapping-history reconciliation, evidence-based canonical matching and ambiguity quarantine. Preserve old source provenance/read-only history and stable canonical IDs, prevent duplicate counts, verify pending/posted/removal semantics and per-currency totals, and provide controlled route/binding rollback. A timeout does not authorize automatic bank-provider replacement.
This amends the design handoff; no implementation of this task is claimed by P1-03.
