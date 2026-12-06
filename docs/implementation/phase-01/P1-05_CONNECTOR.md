# P1-05 — Bank Connector Integration

Status: completed; maintainer accepted009fec3 (implementation070669f, extra unit evidence d2b8b04) with recorded live-E2E/pre-enablement limits | Phase: 1 | Criticality: high

Current Mock + opt-in Quiltt candidate and accepted Sandbox contract are recorded in
[report](reports/P1-05_REPORT.md) and [ADR-018](../../decisions/ADR-018-sandbox-connector-boundary.md).
Historical planning/dependency language below grants no additional rights; the
maintainer advisory-dependency decision applies. Full real-provider scope is not
silently reduced to Mock, and acceptance/deployment remain separate.

## Objective

Add authorized connect flow using existing application shell/session/CSRF; display requested permissions and synthetic environment.

## Context and source requirements

Retain [Phase1 specification](../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) §§1.6, 1.20, 1.25; original task ID1.30.1 is preserved. Apply the approved CR-0001 amendment and accepted ADR-014/015. Read [pack gates](README.md), [provisional reconciliation](../../phases/PHASE_01_RECONCILIATION.md), root AGENTS, [execution protocol](../EXECUTION_PROTOCOL.md), [documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), actual accepted dependency reports and relevant source before editing.

## Dependencies and readiness

Hard task dependencies: P1-04. Start dependencies: none; this pack grants no preliminary implementation authority. All task statuses remain pending. Whole-phase gates include accepted Phase0 closure, current reconciliation, independently approved specification/pack and explicit Phase1 execution authorization.

## Pre-implementation audit

Verify branch/base revision, clean ownership and accepted dependency revisions. Inspect existing financial domain, provider contracts/gateway, namespace, consent and worker seams; classify reuse/adapt/missing/conflict. Run relevant existing baseline checks, record failures, unavailable environments and required decisions before changes. No manifest flag substitutes for evidence.

## Functional requirements

- Add authorized connect flow using existing application shell/session/CSRF; display requested permissions and synthetic environment.
- Backend verifies resulting connection/accounts through provider API; callbacks are hints with bound nonce, issuer and expiry.

## Technical requirements and architecture constraints

- No bank credentials collected; no tokens in URLs, logs or durable browser storage.
- Keep session generation and tenant switch clearing semantics.
- Reuse modular monolith, canonical domain and existing API/worker/database tooling. Explicit tenant/provider/environment/config/source context is mandatory. Membership, ownership, attribution, consent and external authorization remain independent.
- Exact minor-unit/Decimal money, original source versions, provenance, unknown values and atomic allocation conservation remain authoritative. No cross-currency aggregation or uncertain merge.

## Implementation steps

1. Complete and record the audit, contract mapping, affected docs and applicable decisions.
2. Implement only this task's smallest compatible change; coordinate shared migrations/API/locks and preserve unrelated work.
3. Execute the test matrix below plus relevant existing regression/security tests on isolated synthetic resources.
4. Record actual evidence, remaining limitations and source-bound handoff. Apply [step completion policy](../STEP_ACCEPTANCE_POLICY.md): close this step after verification if the plan is unchanged and no questions remain; otherwise request the actual decision/review.

## Deliverables

Code/configuration/tests required by the functional requirements, source-bound task report, and maintained contracts/runbooks: Connector runbook, accessible loading/cancel/error states and typed client. Reuse existing document paths where equivalent; draft new ADRs only at unused IDs with maintainer review.

## Security requirements

Server authorization on every object/list/filter/history/job/cache/export; actual non-bypass DB isolation tests where applicable. Recheck source/consent before execution and protected persistence, bind stale work to generation and prevent deletion resurrection. No administrative financial bypass. No secret/provider token/raw financial payloads in source, logs, CI artifacts or metrics. Synthetic-only offline defaults; opt-in sandbox uses authorized scoped secret storage, never chat-supplied production credentials. Live banking, money movement and external AI processing remain disabled.

## Test scenarios

| Test ID | Scenario | Expected result | Evidence |
|---|---|---|---|
| P1-05-TEST-001 | F1-002 successful synthetic Connector browser flow. | Requirements/invariants enforced; actual command, environment and exit code retained | Mock:11/11 browser preview + real PG/BFF path; Quiltt SDK/panel fixtures and current read-only contract checks passed; no new live vendor-hosted bank-link E2E claimed. [Report](reports/P1-05_REPORT.md) |
| P1-05-TEST-002 | Callback substitution/replay, stale generation and subset token exposure denied. | Requirements/invariants enforced; actual command, environment and exit code retained | Real PG Mock negatives and UI late-response checks passed; Quiltt capability path now fixture-tested (fresh/exclusive, encrypted recovery, stale generations); new live flow not claimed. [Report](reports/P1-05_REPORT.md) |
| P1-05-TEST-003 | Authorization and stale/revoked/cross-tenant negative cases for changed interfaces | Denied with no unauthorized effect or private metadata disclosure | Real non-bypass PG/Redis-backed BFF passed, including consent/expiry/config/cancel race and direct-DML denial. [Report](reports/P1-05_REPORT.md) |

Source integration coverage: F1-002,F1-032,F1-039. See [traceability](TRACEABILITY.md) for full catalog; these references do not replace additional task-specific tests or claim execution.

## Acceptance criteria

- [ ] Every functional requirement and relevant original source acceptance obligation has actual evidence. Implemented Mock/Sandbox paths have source-bound fixture/browser/database evidence; new live vendor-hosted E2E remains an explicit pre-enablement verification, not claimed complete.
- [x] Task tests and affected existing regressions pass at required real integration/security level; missing mandatory evidence blocks acceptance.
- [x] API/schema/event/migration/rollback and documentation impacts are resolved; source facts, exact money and access/consent invariants preserved.
- [x] Report records commands, exit codes, environment, revisions, limitations, external capability status and downstream handoff.
- [x] Closure is recorded for the verified revision under [step policy](../STEP_ACCEPTANCE_POLICY.md). No independent step acceptance is required when checks pass, the approved plan is unchanged and no questions remain.

## Out of scope

Unassigned task implementation, Phase2 analytics, production release, provider purchases/agreements, new infrastructure, live customer data, automatic task acceptance and future-phase execution. Optional direct Plaid/manual/CSV work requires its own approved scope; no adapter is added to satisfy a directory diagram.

## Documentation and ADR updates

Update the deliverable documents plus README/OpenAPI/client/environment examples/security contracts when changed. Apply lifecycle create/update/propose/defer gates. Record planning milestones and affected N+1/N+2 contracts in the report. Proposed provider/taxonomy/retention/financial semantics are reviewed, never silently accepted.

## Completion report and handoff

Write `reports/P1-05_REPORT.md` using [report template](../IMPLEMENTATION_REPORT_TEMPLATE.md) when execution begins; absence before then is expected. Include baseline, source revision, migration preservation/recovery and rollback/forward-fix strategy, actual test results, acceptance mapping, documentation impact, risks and concrete consumer handoff. No migrations are authorized by this planning draft. Stop after this verified step completion or the actual pending decision/blocker; do not dispatch another task.
