# P1-25 — Security and Integration Testing

Status: Proposed draft; implementation pending | Phase: 1 | Criticality: critical

**Upstream evidence handoff, 2026-12-08:**
[FOLLOWUP-QUILTT-MULTI-01](QUILTT_MX_FINICITY_SANDBOX_PLAN.md) defines 18 QMF cases
and separate per-upstream receipts. When the bounded MX/Finicity extension is
included in the reviewed scope, verify hosted connect → canonical import → API/UI,
incremental/lifecycle, isolation and cleanup for each. Mock/fixture evidence or an
enabled Dashboard flag is not a real upstream E2E pass. Record fallback separately;
do not add an unconditional phase gate or reopen prior scoped completions here.

**Tenant registration evidence handoff, 2026-12-08:**
[PLAN-TENANT-REG-001](TENANT_REGISTRATION_PLAN.md) adds proposed TR-01–24 cases:
two-brand entry, actual email/SMS and Google/Apple/Facebook flows, explicit enrollment,
linking/recovery, concurrency and non-bypass tenant/financial isolation. When this
extension is included in the reviewed scope, retain separate receipts per method;
existing Keycloak registration tests or mocked providers do not prove full support.
This note does not change F1 coverage, prior completion or mandatory phase scope.

**Admin/mock evidence handoff, 2026-12-08:**
[TA-01–20](TENANT_ADMIN_PLAN.md) cover management permissions, scoped writes,
brand publication, capabilities/dashboard configuration and no financial bypass.
[MR-01–18](REGISTRATION_MOCK_DELIVERY_PLAN.md) cover development without external
email/SMS: real internal verification/enrollment plus mock capture, no outbound send,
inbox isolation and release guards. Label L0/L1 separately from actual provider L2;
missing real delivery does not block independent mock/internal test execution.
These proposals neither waive existing TR/F1 obligations nor add a blanket phase gate.

**Operator workflow/statistics handoff, 2026-12-09:**
[OPD-17–25](../../design/PLATFORM_OPERATOR_DASHBOARD_USER_STORIES.md) add private pins/
saved filters, eligible assignees, in-progress and snooze with source finding kept
separate. Test actor/tenant isolation, version conflicts, revoked actor and cancelled/
resolved/escalated reminder races. [TST-01–12](TENANT_STATISTICS_PLAN.md) require
correct populations/designations, purpose-scoped aggregation, contributor/cohort and
differencing protection, lifecycle/restore and no raw financial/PII admin bypass.
Synthetic evidence does not authorize actual customer statistics or prove anonymity.

**Accepted product requirements, 2026-12-09:**
[OPD-17–25 decision](../../design/OPERATOR_STORIES_17_25_ACCEPTANCE.md) records nine
accepted stories/36 criteria. Use current canonical criteria for each bounded
implementation slice; verify partial coverage honestly and apply OPD-25 with each
affected metric. Product approval is not a test pass, customer-data authority or
phase closure. [Tenant-admin TAD draft](../../design/TENANT_ADMIN_USER_STORIES.md)
has no accepted status from that decision.

**Tenant staff positive/negative read amendment, 2026-12-09:**
[TAA-01–16](TENANT_ANALYSIS_ACCESS_PLAN.md) require positive admin reads of all
authorized own-tenant accounts+transactions, narrow specialist permissions and
negative no-agreement/no-grant/foreign-tenant/revoked cases. Preserve existing
Owner-path regression and accepted OPD aggregate criteria/digests. Test real RLS,
versioned agreement/signup, delegation/revocation races, audit, identified versus
aggregate API boundaries and dedicated dashboards. No obsolete blanket deny is
waived silently; reconcile the new predicates under [ADR-021 Proposed](../../decisions/ADR-021-tenant-analysis-access.md).

**Role navigation evidence, 2026-12-09:** [NAV-01–08](../../design/ROLE_BASED_SIDEBAR.md)
requires admin-first order, independent multi-expand, correct leaf/context/active
state, narrow-role filtering, separately granted platform scope, no grant/provider
side effects, safe persistence/revocation/tenant switch and accessible mobile/keyboard.
Menu checks never substitute for API/DB/data-purpose authorization or destination readiness.

**Accepted end-user traceability, 2026-12-09:** [USR-01–20](../../design/END_USER_USER_STORIES.md)
and 60 [accepted criteria](../../design/END_USER_REQUIREMENTS_ACCEPTANCE.md) require actual browser/backend/DB customer journeys,
agreement disclosure, consent/tenant/source negatives, Money/dedup/transfer/
classification/allocation integrity and privacy/restore lifecycle. Trace every
applicable USR-xx-AC1/AC2/AC3 in the assigned slice; partial coverage is explicit,
not completion of the whole story. Mock/internal and actual provider/delivery
evidence remain distinct; privacy checks start with each affected slice, not only
the final U6 closure. Product acceptance is not a test pass. Existing F1/TAA/OPD
acceptance requirements and frozen sections are not weakened.

## Objective

Run complete F1-001–040 lifecycle matrix across deterministic tests, real non-bypass PostgreSQL, real broker/workers and browser.

## Context and source requirements

Retain [Phase1 specification](../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) §§1.25, 1.28, 1.31; original task ID1.30.1 is preserved. Apply the approved CR-0001 amendment and accepted ADR-014/015. Read [pack gates](README.md), [provisional reconciliation](../../phases/PHASE_01_RECONCILIATION.md), root AGENTS, [execution protocol](../EXECUTION_PROTOCOL.md), [documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), actual accepted dependency reports and relevant source before editing.

## Dependencies and readiness

Hard task dependencies: P1-01, P1-02, P1-03, P1-04, P1-05, P1-06, P1-07, P1-08, P1-09, P1-10, P1-11, P1-12, P1-13, P1-14, P1-15, P1-16, P1-17, P1-18, P1-19, P1-20, P1-21, P1-22, P1-24. Start dependency: P1-01, permitting only separately assigned preliminary test/security planning after whole-phase authorization. Hard dependencies still gate full implementation review and acceptance. All task statuses remain pending. Whole-phase gates include accepted Phase0 closure, current reconciliation, independently approved specification/pack and explicit Phase1 execution authorization.

## Pre-implementation audit

Verify branch/base revision, clean ownership and accepted dependency revisions. Inspect existing financial domain, provider contracts/gateway, namespace, consent and worker seams; classify reuse/adapt/missing/conflict. Run relevant existing baseline checks, record failures, unavailable environments and required decisions before changes. No manifest flag substitutes for evidence.

## Functional requirements

- Run complete F1-001–040 lifecycle matrix across deterministic tests, real non-bypass PostgreSQL, real broker/workers and browser.
- Execute required opt-in provider contracts separately from mock claims; record unresolved external items as blockers.
- Measure synthetic load targets1.28.3 on approved measured capacity; report actual latency/recovery/query plans and resource limits.

## Technical requirements and architecture constraints

- Mandatory security/financial checks cannot be waived or silently skipped.
- No paid provider load, shared production DB reset or new capacity without approval.
- Reuse modular monolith, canonical domain and existing API/worker/database tooling. Explicit tenant/provider/environment/config/source context is mandatory. Membership, ownership, attribution, consent and external authorization remain independent.
- Exact minor-unit/Decimal money, original source versions, provenance, unknown values and atomic allocation conservation remain authoritative. No cross-currency aggregation or uncertain merge.

## Implementation steps

1. Complete and record the audit, contract mapping, affected docs and applicable decisions.
2. Implement only this task's smallest compatible change; coordinate shared migrations/API/locks and preserve unrelated work.
3. Execute the test matrix below plus relevant existing regression/security tests on isolated synthetic resources.
4. Record actual evidence, remaining limitations and source-bound handoff. Apply [step completion policy](../STEP_ACCEPTANCE_POLICY.md): close this step after verification if the plan is unchanged and no questions remain; otherwise request the actual decision/review.

## Deliverables

Code/configuration/tests required by the functional requirements, source-bound task report, and maintained contracts/runbooks: Source-bound full test/security/load evidence and CI references. Reuse existing document paths where equivalent; draft new ADRs only at unused IDs with maintainer review.

## Security requirements

Server authorization on every object/list/filter/history/job/cache/export; actual non-bypass DB isolation tests where applicable. Recheck source/consent before execution and protected persistence, bind stale work to generation and prevent deletion resurrection. No administrative financial bypass. No secret/provider token/raw financial payloads in source, logs, CI artifacts or metrics. Synthetic-only offline defaults; opt-in sandbox uses authorized scoped secret storage, never chat-supplied production credentials. Live banking, money movement and external AI processing remain disabled.

## Test scenarios

| Test ID | Scenario | Expected result | Evidence |
|---|---|---|---|
| P1-25-TEST-001 | All40 source test IDs plus additional signature/session/lease/restore/race negatives. | Requirements/invariants enforced; actual command, environment and exit code retained | Pending |
| P1-25-TEST-002 | 25000-record profile,100 connections,1000-event burst,1M-record aggregate,50 API clients and forced worker restart on isolated approved test resources. | Requirements/invariants enforced; actual command, environment and exit code retained | Pending |
| P1-25-TEST-003 | Authorization and stale/revoked/cross-tenant negative cases for changed interfaces | Denied with no unauthorized effect or private metadata disclosure | Pending |

Source integration coverage: F1-001–F1-040. See [traceability](TRACEABILITY.md) for full catalog; these references do not replace additional task-specific tests or claim execution.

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

Write `reports/P1-25_REPORT.md` using [report template](../IMPLEMENTATION_REPORT_TEMPLATE.md) when execution begins; absence before then is expected. Include baseline, source revision, migration preservation/recovery and rollback/forward-fix strategy, actual test results, acceptance mapping, documentation impact, risks and concrete consumer handoff. No migrations are authorized by this planning draft. Stop after this verified step completion or the actual pending decision/blocker; do not dispatch another task.
