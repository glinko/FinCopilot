# P1-21 — Privacy and Data Lifecycle

Status: completed; implementer_verified at4ee0c06 | Phase: 1 | Criticality: critical

## Objective

Extend explicit Phase0 consent to approved account/provider purposes and generations; separate bank access/sharing/enrichment/disconnect/deletion.

## Context and source requirements

Retain [Phase1 specification](../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) §§1.18, 1.21.4, 1.25; original task ID1.30.1 is preserved. Apply the approved CR-0001 amendment and accepted ADR-014/015. Read [pack gates](README.md), [provisional reconciliation](../../phases/PHASE_01_RECONCILIATION.md), root AGENTS, [execution protocol](../EXECUTION_PROTOCOL.md), [documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), actual accepted dependency reports and relevant source before editing.

## Dependencies and readiness

Recommended task dependencies: P1-07, P1-08, P1-12 under the effective maintainer advisory-dependency rule. The maintainer authorized this task in the P1-21/P1-22/P1-24 batch and accepted ADR-023's exact synthetic policy. Existing consent purposes remain; source operations select one whole Owner workspace, recipient export selects one existing eight-field projection. Actual source-bound evidence, limitations and approved downstream decisions remain explicit in the report. No production rights or phase closure follow from implementation.

## Pre-implementation audit

P1-20 handoff: accepted ADR-022 exposes only read/list presentation of existing
ADR-021 synthetic grants. Include projection/authority records and disclosure
generations in the lifecycle inventory. Export/erasure/restored-backup suppression
must preserve independent source Owner consent and recipient grant scope; a
recipient must never obtain the personal source or remainder through a lifecycle
operation. Existing grant/role writers remain internal, with no real-data or new
retention-duration approval. This is an affected-contract handoff, not P1-21
implementation or authorization to change infrastructure/policy.

Verify branch/base revision, clean ownership and accepted dependency revisions. Inspect existing financial domain, provider contracts/gateway, namespace, consent and worker seams; classify reuse/adapt/missing/conflict. Run relevant existing baseline checks, record failures, unavailable environments and required decisions before changes. No manifest flag substitutes for evidence.

## Functional requirements

- Extend explicit Phase0 consent to approved account/provider purposes and generations; separate bank access/sharing/enrichment/disconnect/deletion.
- Add asynchronous protected export and verified local/provider/backup deletion stages, reauthentication policy and restore suppression of deleted/revoked data.

## Technical requirements and architecture constraints

- No global profile delete for subset request; shared independent authorizations handled explicitly.
- Retention periods are proposals pending rights/security review; never promise completed external deletion without evidence.
- Reuse modular monolith, canonical domain and existing API/worker/database tooling. Explicit tenant/provider/environment/config/source context is mandatory. Membership, ownership, attribution, consent and external authorization remain independent.
- Exact minor-unit/Decimal money, original source versions, provenance, unknown values and atomic allocation conservation remain authoritative. No cross-currency aggregation or uncertain merge.

## Implementation steps

1. Complete and record the audit, contract mapping, affected docs and applicable decisions.
2. Implement only this task's smallest compatible change; coordinate shared migrations/API/locks and preserve unrelated work.
3. Execute the test matrix below plus relevant existing regression/security tests on isolated synthetic resources.
4. Record actual evidence, remaining limitations and source-bound handoff. Apply [step completion policy](../STEP_ACCEPTANCE_POLICY.md): close this step after verification if the plan is unchanged and no questions remain; otherwise request the actual decision/review.

## Deliverables

Code/configuration/tests required by the functional requirements, source-bound task report, and maintained contracts/runbooks: Consent/retention/provider security/deletion/export runbooks and ADR proposals. Reuse existing document paths where equivalent; draft new ADRs only at unused IDs with maintainer review.

## Security requirements

Server authorization on every object/list/filter/history/job/cache/export; actual non-bypass DB isolation tests where applicable. Recheck source/consent before execution and protected persistence, bind stale work to generation and prevent deletion resurrection. No administrative financial bypass. No secret/provider token/raw financial payloads in source, logs, CI artifacts or metrics. Synthetic-only offline defaults; opt-in sandbox uses authorized scoped secret storage, never chat-supplied production credentials. Live banking, money movement and external AI processing remain disabled.

## Test scenarios

| Test ID | Scenario | Expected result | Evidence |
|---|---|---|---|
| P1-21-TEST-001 | F1-029/030 in-flight/queued enrichment and sync stopped at commit after revoke. | Requirements/invariants enforced; actual command, environment and exit code retained | [Verified report](reports/P1-21_REPORT.md) |
| P1-21-TEST-002 | F1-031 local/external partial failure + restore anti-resurrection; export creation/download authorization and expiry. | Requirements/invariants enforced; actual command, environment and exit code retained | [Verified report](reports/P1-21_REPORT.md) |
| P1-21-TEST-003 | Authorization and stale/revoked/cross-tenant negative cases for changed interfaces | Denied with no unauthorized effect or private metadata disclosure | [Verified report](reports/P1-21_REPORT.md) |

Source integration coverage: F1-029,F1-030,F1-031,F1-032,F1-037,F1-039. See [traceability](TRACEABILITY.md) for full catalog; these references do not replace additional task-specific tests or claim execution.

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

Maintain `reports/P1-21_REPORT.md` using the [report template](../IMPLEMENTATION_REPORT_TEMPLATE.md). Include baseline, source revision, migration preservation/recovery and rollback/forward-fix strategy, actual test results, acceptance mapping, documentation impact, risks and concrete consumer handoff. The authorized Sandbox implementation appends privacy migration0030 after usage0029; preserve all28 applied predecessors. Stop after this bounded assigned batch; no P1-23/25/26, deployment or next phase is authorized.


## PLAN-P1-HISTORY-001 — proposed planning follow-up

HIST-05 / HIST-06: **Storage protection, retention and erasure**. See the [source plan](HISTORY_STORAGE_SYNC_IMPROVEMENT_PLAN.md)
and its [planning integration report](reports/HISTORY_STORAGE_SYNC_PLANNING_REPORT.md).

Inventory live volumes/WAL/exports/backups/keys, prove actual encryption/TLS and separate key custody, and propose explicit RPO/RTO rather than claiming defaults. Define per-data-class rights/purpose/retention and scoped export/ordered erasure across observations, mappings, work/outbox/queues and derivatives. Verify partial external failure remains pending/failed and restored backups apply newer revocation/deletion suppression before service. No blanket seven-year or indefinite retention policy, infrastructure change or new client-data right is adopted.

Status: proposed. This addendum preserves the task's existing status, accepted
revision/evidence and mandatory criteria. It is planning input for an explicitly
authorized follow-up or affected future step; material policy/contract changes
need their own decision. Section IDs are not new tasks or hard dependencies.
