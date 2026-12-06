# P1-04 — Provider Profile Management

Status: Review, 2026-12-05 | Phase: 1 | Criticality: critical

Current implementation: [Profile/session contract](../../architecture/PROVIDER_PROFILES.md),
[ADR-017 proposal](../../decisions/ADR-017-provider-profile-sessions.md),
[report](reports/P1-04_REPORT.md). P1-08 accepted at f7dd34e; this is one authorized
server-only synthetic metadata task. It does not grant Connector, external
financial processing, new consent purpose, deployment or browser-wide token rights.

## Objective

Implement explicit tenant/environment/config/profile/source bindings and scoped profile lifecycle through existing gateway.

## Context and source requirements

Retain [Phase1 specification](../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) §§1.5, 1.6.3, 1.18, CR-0001; original task ID1.30.1 is preserved. Apply the approved CR-0001 amendment and accepted ADR-014/015. Read [pack gates](README.md), [provisional reconciliation](../../phases/PHASE_01_RECONCILIATION.md), root AGENTS, [execution protocol](../EXECUTION_PROTOCOL.md), [documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), actual accepted dependency reports and relevant source before editing.

## Dependencies and readiness

Recommended dependencies: P1-03 and P1-08, independently accepted at f480e5f and
f7dd34e with actual client/storage interfaces verified. Current task authority is
the maintainer continuation in ACCEPTANCE_LOG.md. Task ordering is advisory;
financial/access/consent and deployment boundaries remain independent.

## Pre-implementation audit

Verify branch/base revision, clean ownership and accepted dependency revisions. Inspect existing financial domain, provider contracts/gateway, namespace, consent and worker seams; classify reuse/adapt/missing/conflict. Run relevant existing baseline checks, record failures, unavailable environments and required decisions before changes. No manifest flag substitutes for evidence.

## Functional requirements

- Implement explicit tenant/environment/config/profile/source bindings and scoped profile lifecycle through existing gateway.
- Bind short-lived session issuance to active identity, verified tenant, source permission and applicable purpose consent; server resolves external references.

## Technical requirements and architecture constraints

- Do not copy mock actor→profile mapping, infer from email, or assume profile per workspace.
- Never issue a profile-wide token to a subset-authorized member.
- Reuse modular monolith, canonical domain and existing API/worker/database tooling. Explicit tenant/provider/environment/config/source context is mandatory. Membership, ownership, attribution, consent and external authorization remain independent.
- Exact minor-unit/Decimal money, original source versions, provenance, unknown values and atomic allocation conservation remain authoritative. No cross-currency aggregation or uncertain merge.

## Implementation steps

1. Complete and record the audit, contract mapping, affected docs and applicable decisions.
2. Implement only this task's smallest compatible change; coordinate shared migrations/API/locks and preserve unrelated work.
3. Execute the test matrix below plus relevant existing regression/security tests on isolated synthetic resources.
4. Record actual evidence, remaining limitations and source-bound handoff. Apply [step completion policy](../STEP_ACCEPTANCE_POLICY.md): close this step after verification if the plan is unchanged and no questions remain; otherwise request the actual decision/review.

## Deliverables

Code/configuration/tests required by the functional requirements, source-bound task report, and maintained contracts/runbooks: Profile mapping/security ADR proposal, consent/session contract. Reuse existing document paths where equivalent; draft new ADRs only at unused IDs with maintainer review.

## Security requirements

Server authorization on every object/list/filter/history/job/cache/export; actual non-bypass DB isolation tests where applicable. Recheck source/consent before execution and protected persistence, bind stale work to generation and prevent deletion resurrection. No administrative financial bypass. No secret/provider token/raw financial payloads in source, logs, CI artifacts or metrics. Synthetic-only offline defaults; opt-in sandbox uses authorized scoped secret storage, never chat-supplied production credentials. Live banking, money movement and external AI processing remain disabled.

## Test scenarios

| Test ID | Scenario | Expected result | Evidence |
|---|---|---|---|
| P1-04-TEST-001 | F1-001 profile creation and F1-032 forged profile/connection identity. | Requirements/invariants enforced; actual command, environment and exit code retained | Final native source 0cba753; see P1-04_REPORT.md |
| P1-04-TEST-002 | Cross-tenant/config/environment references, replay and expired/revoked session rejected. | Requirements/invariants enforced; actual command, environment and exit code retained | Final native source 0cba753; see P1-04_REPORT.md |
| P1-04-TEST-003 | Authorization and stale/revoked/cross-tenant negative cases for changed interfaces | Denied with no unauthorized effect or private metadata disclosure | Final native source 0cba753; see P1-04_REPORT.md |

Source integration coverage: F1-001,F1-032,F1-037. See [traceability](TRACEABILITY.md) for full catalog; these references do not replace additional task-specific tests or claim execution.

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

The report records baseline/source, migration/recovery, exact test evidence,
acceptance mapping, risks and consumer handoff. Original planning-only wording
granted no implementation authority; the current maintainer continuation above
authorizes this one additive task. Stop at review; do not deploy or dispatch the
Connector task in the same invocation.
