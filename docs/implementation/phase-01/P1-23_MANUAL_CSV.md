# P1-23 — Manual Accounts and CSV Import

Status: completed; maintainer-accepted2026-12-08 at1ac0cfa, further load testing deferred. Published b055940/0032 review/synthetic.

## Objective

Optional: after separate selection, add bounded upload/preview/explicit mapping/sign/date validation and canonical manual provenance.

## Context and source requirements

Retain [Phase1 specification](../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) §§1.26; original task ID1.30.1 is preserved. Apply the approved CR-0001 amendment and accepted ADR-014/015. Read [pack gates](README.md), [provisional reconciliation](../../phases/PHASE_01_RECONCILIATION.md), root AGENTS, [execution protocol](../EXECUTION_PROTOCOL.md), [documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), actual accepted dependency reports and relevant source before editing.

## Dependencies and readiness

Recommended sequence: P1-09 and P1-13; their canonical normalization and reconciliation interfaces are accepted and reused. The maintainer explicitly selected this optional task with P1-25, and the coordinator assigned the bounded synthetic implementation from merged base9e386715. It remains outside the mandatory phase-closure set. Existing source/consent invariants and independent phase acceptance still apply; an earlier draft's pending-selection wording does not create a new step gate.

## Pre-implementation audit

Verify branch/base revision, clean ownership and accepted dependency revisions. Inspect existing financial domain, provider contracts/gateway, namespace, consent and worker seams; classify reuse/adapt/missing/conflict. Run relevant existing baseline checks, record failures, unavailable environments and required decisions before changes. No manifest flag substitutes for evidence.

## Functional requirements

- Optional: after separate selection, add bounded upload/preview/explicit mapping/sign/date validation and canonical manual provenance.
- Confirm import and uncertain duplicate candidates; purge temporary uploads and protect exported CSV formula cells.

## Technical requirements and architecture constraints

- Optional excluded from mandatory closure by original1.26, pending pack approval; not auto-selected.
- No bank credential/SSN/full account fields and no overwriting provider facts.
- Reuse modular monolith, canonical domain and existing API/worker/database tooling. Explicit tenant/provider/environment/config/source context is mandatory. Membership, ownership, attribution, consent and external authorization remain independent.
- Exact minor-unit/Decimal money, original source versions, provenance, unknown values and atomic allocation conservation remain authoritative. No cross-currency aggregation or uncertain merge.

## Implementation steps

1. Complete and record the audit, contract mapping, affected docs and applicable decisions.
2. Implement only this task's smallest compatible change; coordinate shared migrations/API/locks and preserve unrelated work.
3. Execute the test matrix below plus relevant existing regression/security tests on isolated synthetic resources.
4. Record actual evidence, remaining limitations and source-bound handoff. Apply [step completion policy](../STEP_ACCEPTANCE_POLICY.md): close this step after verification if the plan is unchanged and no questions remain; otherwise request the actual decision/review.

## Deliverables

Selected implementation uses explicit synthetic manual sources, bounded memory-only
CSV preview/confirmation and existing Owner/consent/privacy contracts. Current
limits and supported behavior are in [MANUAL_CSV](../../development/MANUAL_CSV.md).
Source evidence is in [the report](reports/P1-23_REPORT.md); pending native checks
must not be reported as completion. The current assignment resolves the earlier
optional-selection wording; no Phase2/admin track or production source is selected.

Code/configuration/tests required by the functional requirements, source-bound task report, and maintained contracts/runbooks: Manual/CSV format, retention and import runbook. Reuse existing document paths where equivalent; draft new ADRs only at unused IDs with maintainer review.

## Security requirements

Server authorization on every object/list/filter/history/job/cache/export; actual non-bypass DB isolation tests where applicable. Recheck source/consent before execution and protected persistence, bind stale work to generation and prevent deletion resurrection. No administrative financial bypass. No secret/provider token/raw financial payloads in source, logs, CI artifacts or metrics. Synthetic-only offline defaults; opt-in sandbox uses authorized scoped secret storage, never chat-supplied production credentials. Live banking, money movement and external AI processing remain disabled.

## Test scenarios

| Test ID | Scenario | Expected result | Evidence |
|---|---|---|---|
| P1-23-TEST-001 | Malformed/oversize/formula/date/decimal inputs, preview cancellation and temp cleanup. | Requirements/invariants enforced; actual command, environment and exit code retained | Parser in846 Linux units; manual UI10/128 web tests; scoped PG7; report below |
| P1-23-TEST-002 | Repeat import stable-ID idempotency; genuine identical manual purchases not merged. | Requirements/invariants enforced; actual command, environment and exit code retained | Actual scoped PG cases and complete531-case worker regression; report below |
| P1-23-TEST-003 | Authorization and stale/revoked/cross-tenant negative cases for changed interfaces | Denied with no unauthorized effect or private metadata disclosure | Actual BFF/PG negatives, Owner/recipient privacy checks and real OIDC regression; report below |

Source integration coverage: F1-016,F1-028,F1-039. See [traceability](TRACEABILITY.md) for full catalog; these references do not replace additional task-specific tests or claim execution.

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

Maintain `reports/P1-23_REPORT.md` using [report template](../IMPLEMENTATION_REPORT_TEMPLATE.md). Include baseline, source revision, migration preservation/recovery and rollback/forward-fix strategy, actual test results, acceptance mapping, documentation impact, risks and concrete consumer handoff. Additive0032 is coordinated for this selected task; applied predecessor bodies remain immutable. Stop after this verified step completion or the actual pending decision/blocker; do not dispatch another task.

## Current execution authorization — 2026-12-08

Maintainer explicitly selected this optional step alongside P1-25. Implementation is in progress from merged9e386715, isolated from the accepted4895818 review release. Use current step acceptance/advisory dependency policies; historical proposed readiness wording does not override actual accepted prerequisites. Bounded synthetic Owner/manual/CSV scope, current tenant/workspace/financial-data consent; no external provider calls or new retention policy. Migration0032 is reserved for this step.
