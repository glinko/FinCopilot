# P1-08 — Financial Database Extensions

Status: Review, 2026-12-05 | Phase: 1 | Criticality: critical

Current source audit selects P1-08 before P1-04 because persistent bindings are
missing. [Acceptance/authorization](ACCEPTANCE_LOG.md),
[storage contract](../../architecture/PROVIDER_STORAGE.md),
[implementation evidence](reports/P1-08_REPORT.md). The authorized additive schema
preserves existing financial writers/consent and introduces no active provider
pipeline. Historical planning-only gate wording below grants no additional scope.

## Objective

Map logical entities to existing finance/namespace/consent/worker schema; add only missing reviewed structures.

## Context and source requirements

Retain [Phase1 specification](../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) §§1.10, 1.17, 1.18, 1.22; original task ID1.30.1 is preserved. Apply the approved CR-0001 amendment and accepted ADR-014/015. Read [pack gates](README.md), [provisional reconciliation](../../phases/PHASE_01_RECONCILIATION.md), root AGENTS, [execution protocol](../EXECUTION_PROTOCOL.md), [documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), actual accepted dependency reports and relevant source before editing.

## Dependencies and readiness

Recommended dependency: P1-01, independently accepted at 17f4119. No preliminary
mode: this is one full task under explicit continuation and the advisory policy.
P1-03 client/composition design is accepted at f480e5f. Actual financial/access/
consent prerequisites and separate infrastructure/deployment gates remain.

## Pre-implementation audit

Verify branch/base revision, clean ownership and accepted dependency revisions. Inspect existing financial domain, provider contracts/gateway, namespace, consent and worker seams; classify reuse/adapt/missing/conflict. Run relevant existing baseline checks, record failures, unavailable environments and required decisions before changes. No manifest flag substitutes for evidence.

## Functional requirements

- Map logical entities to existing finance/namespace/consent/worker schema; add only missing reviewed structures.
- Append migration-tested scoped profile/ref/sync/inbox/outbox/enrichment/readiness primitives, runtime RLS and fixed writers as needed by reviewed contracts.

## Technical requirements and architecture constraints

- Preserve exact Money/nulls/history; never edit applied migrations or reset shared databases.
- Consent changes need migration/lock-order/version design; no automatic grants.
- Reuse modular monolith, canonical domain and existing API/worker/database tooling. Explicit tenant/provider/environment/config/source context is mandatory. Membership, ownership, attribution, consent and external authorization remain independent.
- Exact minor-unit/Decimal money, original source versions, provenance, unknown values and atomic allocation conservation remain authoritative. No cross-currency aggregation or uncertain merge.

## Implementation steps

1. Complete and record the audit, contract mapping, affected docs and applicable decisions.
2. Implement only this task's smallest compatible change; coordinate shared migrations/API/locks and preserve unrelated work.
3. Execute the test matrix below plus relevant existing regression/security tests on isolated synthetic resources.
4. Record actual evidence, remaining limitations and source-bound handoff. Apply [step completion policy](../STEP_ACCEPTANCE_POLICY.md): close this step after verification if the plan is unchanged and no questions remain; otherwise request the actual decision/review.

## Deliverables

Code/configuration/tests required by the functional requirements, source-bound task report, and maintained contracts/runbooks: Migration/recovery notes, entity mapping and privilege contract. Reuse existing document paths where equivalent; draft new ADRs only at unused IDs with maintainer review.

## Security requirements

Server authorization on every object/list/filter/history/job/cache/export; actual non-bypass DB isolation tests where applicable. Recheck source/consent before execution and protected persistence, bind stale work to generation and prevent deletion resurrection. No administrative financial bypass. No secret/provider token/raw financial payloads in source, logs, CI artifacts or metrics. Synthetic-only offline defaults; opt-in sandbox uses authorized scoped secret storage, never chat-supplied production credentials. Live banking, money movement and external AI processing remain disabled.

## Test scenarios

| Test ID | Scenario | Expected result | Evidence |
|---|---|---|---|
| P1-08-TEST-001 | Fresh DB and nonempty Phase0 upgrade/recovery with runtime non-bypass role. | Requirements/invariants enforced; actual command, environment and exit code retained | Final native source 9cd6de7; see P1-08_REPORT.md |
| P1-08-TEST-002 | Same-tenant compound refs, privilege/trigger negatives, concurrent source/revocation locks. | Requirements/invariants enforced; actual command, environment and exit code retained | Final native source 9cd6de7; see P1-08_REPORT.md |
| P1-08-TEST-003 | Authorization and stale/revoked/cross-tenant negative cases for changed interfaces | Denied with no unauthorized effect or private metadata disclosure | Final native source 9cd6de7; see P1-08_REPORT.md |

Source integration coverage: F1-014,F1-028,F1-029,F1-037. See [traceability](TRACEABILITY.md) for full catalog; these references do not replace additional task-specific tests or claim execution.

## Acceptance criteria

- [x] Every functional requirement and relevant original source acceptance obligation has actual evidence.
- [x] Task tests and affected existing regressions pass at required real integration/security level; missing mandatory evidence blocks acceptance.
- [x] API/schema/event/migration/rollback and documentation impacts are resolved; source facts, exact money and access/consent invariants preserved.
- [x] Report records commands, exit codes, environment, revisions, limitations, external capability status and downstream handoff.
- [ ] Closure is recorded for the verified revision under [step policy](../STEP_ACCEPTANCE_POLICY.md). No independent step acceptance is required when checks pass, the approved plan is unchanged and no questions remain.

## Out of scope

Unassigned task implementation, Phase2 analytics, production release, provider purchases/agreements, new infrastructure, live customer data, automatic task acceptance and future-phase execution. Optional direct Plaid/manual/CSV work requires its own approved scope; no adapter is added to satisfy a directory diagram.

## Documentation and ADR updates

Update the deliverable documents plus README/OpenAPI/client/environment examples/security contracts when changed. Apply lifecycle create/update/propose/defer gates. Record planning milestones and affected N+1/N+2 contracts in the report. Proposed provider/taxonomy/retention/financial semantics are reviewed, never silently accepted.

## Completion report and handoff

The [report](reports/P1-08_REPORT.md) records baseline, source revision, migration
preservation/recovery, compatibility, commands/results, acceptance mapping, risks
and consumer handoff. The original planning draft did not authorize execution;
the current maintainer continuation above authorizes this single additive task.
Stop at review; do not dispatch another task or apply this migration to the shared
review system without its separate rollout authorization.


## P1-03 accepted provider composition handoff

Maintainer requested independent provider switching/composition. See
[accepted ADR-016](../../decisions/ADR-016-provider-composition.md) and
[current client/routing boundary](../../providers/QUILTT_INTEGRATION.md).

Provider portability handoff: append route revisions, immutable source bindings and multiple scoped external references to canonical accounts/transactions as needed; preserve accepted canonical IDs and existing namespace history. An account_mapping_ref from the pure P1-03 contract must be resolved for tenant, source access, proof and current state in DB, never treated as authorization by UUID alone. Test nonempty upgrade/restore and rollback without losing source/classification/allocation history.
This amends the design handoff; no implementation of this task was claimed by P1-03.
