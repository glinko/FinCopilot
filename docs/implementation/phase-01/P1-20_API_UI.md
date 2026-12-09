# P1-20 — Financial API and Frontend

Status: Proposed draft; implementation pending | Phase: 1 | Criticality: high

**Provider planning handoff, 2026-12-08:** read
[MX / Finicity Sandbox plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md) before exposing
either upstream. Reuse canonical Accounts/history/status views; show connection,
import, enrichment and coverage separately. The plan coordinates a bounded future
extension, does not activate providers or silently expand this task's approved scope.

**Tenant registration handoff, 2026-12-08:**
[PLAN-TENANT-REG-001](TENANT_REGISTRATION_PLAN.md) defines proposed branded entry,
five authentication methods, explicit enrollment and recovery/onboarding UI.
Reuse canonical sessions/workspaces and CLASSIC/MODERN components; no brand,
method selection or membership confers financial access. Reconcile the separately
bounded extension with this task before implementation; no activation is implied.

**Admin/mock planning handoff, 2026-12-08:**
[Admin console](TENANT_ADMIN_PLAN.md) proposes separate management permissions and
brand/capability/registration UI. [Mock delivery](REGISTRATION_MOCK_DELIVERY_PLAN.md)
supports real internal signup/verify/join/recovery browser flows before external
SMTP/SMS is available. A protected test inbox belongs to QA/development, not the
tenant-admin or public user interface. Reconcile bounded scope before coding;
current finance APIs, normal verification and actor permissions remain enforced.

**Tenant analysis UI amendment, 2026-12-09:**
[Role/agreement plan](TENANT_ANALYSIS_ACCESS_PLAN.md) adds own-tenant admin default
accounts+transactions read and separate Statistics/Account/Transaction workspaces.
Use [TAD](../../design/TENANT_ADMIN_USER_STORIES.md)/[TAN](../../design/TENANT_ANALYST_USER_STORIES.md)
as updated discussion inputs; confirmed role direction does not waive server/RLS,
customer analysis agreement, exact Money, source rights or audit. These are bounded
future implementation slices, not current exposed APIs or a new task-state change.

**Role sidebar direction, 2026-12-09:** [NAV-01–08](../../design/ROLE_BASED_SIDEBAR.md)
defines own-admin dashboards first, expandable tenant role groups and authorized
leaf dashboards/tools in one shell. Header expand does not grant/assume a role;
Platform Operator requires separate authority. Coordinate typed catalog/route mapping,
active/keyboard/mobile state and personal expansion persistence with existing tenant
session/generation invalidation. This is a design handoff, not implemented navigation.

**Accepted end-user requirements, 2026-12-09:** [USR-01–20](../../design/END_USER_USER_STORIES.md)
and all 60 criteria are [maintainer accepted product scope](../../design/END_USER_REQUIREMENTS_ACCEPTANCE.md).
Use U1–U6 bounded handoffs and trace applicable AC1–AC3 in actual task reports. Reuse current scoped source/history/review/
allocation/privacy contracts; keep customer navigation separate from staff panels
and disclose the accepted tenant analysis model. Phase2 financial dashboards,
CLASSIC/MODERN and recurring planning remain their own reconciled delivery scope.
Unchanged accepted behavior needs no repeat product approval. This does not dispatch
another task, accept a phase or turn existing internal tests into end-to-end evidence;
concrete technical/data-rights prerequisites and cross-cutting privacy remain.

## Objective

Extend existing typed API/client/BFF/shell with connection/account/transaction history/classification/allocation/review/readiness views.

## Context and source requirements

Retain [Phase1 specification](../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) §§1.6–1.7, 1.20–1.21; original task ID1.30.1 is preserved. Apply the approved CR-0001 amendment and accepted ADR-014/015. Read [pack gates](README.md), [provisional reconciliation](../../phases/PHASE_01_RECONCILIATION.md), root AGENTS, [execution protocol](../EXECUTION_PROTOCOL.md), [documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), actual accepted dependency reports and relevant source before editing.

## Dependencies and readiness

Hard task dependencies: P1-06, P1-07, P1-14, P1-15, P1-17, P1-19, P1-21. Start dependencies: none; this pack grants no preliminary implementation authority. All task statuses remain pending. Whole-phase gates include accepted Phase0 closure, current reconciliation, independently approved specification/pack and explicit Phase1 execution authorization.

## Pre-implementation audit

Verify branch/base revision, clean ownership and accepted dependency revisions. Inspect existing financial domain, provider contracts/gateway, namespace, consent and worker seams; classify reuse/adapt/missing/conflict. Run relevant existing baseline checks, record failures, unavailable environments and required decisions before changes. No manifest flag substitutes for evidence.

## Functional requirements

- Extend existing typed API/client/BFF/shell with connection/account/transaction history/classification/allocation/review/readiness views.
- Implement bounded server filters/search/stable pagination, revision-conflict save/cancel, accessible loading/partial/empty/error/stale states and privacy navigation.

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
| P1-20-TEST-001 | Browser connect→import→review→repair/disconnect/privacy flows with real backend contracts. | Requirements/invariants enforced; actual command, environment and exit code retained | Pending |
| P1-20-TEST-002 | F1-032/033/037 tenant/subset/limited-projection negatives; large exact Money and keyboard states. | Requirements/invariants enforced; actual command, environment and exit code retained | Pending |
| P1-20-TEST-003 | Authorization and stale/revoked/cross-tenant negative cases for changed interfaces | Denied with no unauthorized effect or private metadata disclosure | Pending |

Source integration coverage: F1-002,F1-005,F1-022,F1-023,F1-032,F1-033,F1-037,F1-040. See [traceability](TRACEABILITY.md) for full catalog; these references do not replace additional task-specific tests or claim execution.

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

Write `reports/P1-20_REPORT.md` using [report template](../IMPLEMENTATION_REPORT_TEMPLATE.md) when execution begins; absence before then is expected. Include baseline, source revision, migration preservation/recovery and rollback/forward-fix strategy, actual test results, acceptance mapping, documentation impact, risks and concrete consumer handoff. No migrations are authorized by this planning draft. Stop after this verified step completion or the actual pending decision/blocker; do not dispatch another task.


## P1-03 provider composition amendment — review proposal

Maintainer requested independent provider switching/composition. See
[ADR-016 proposal](../../decisions/ADR-016-provider-composition.md) and
[current client/routing boundary](../../providers/QUILTT_INTEGRATION.md).

Provider composition handoff: expose provider/capability/readiness and controlled migration state clearly, while financial UI remains based on canonical APIs. No client-supplied route/reference/feature flag grants access. Changing enrichment must not rewrite bank history or user confirmation. Present any required bank reauthorization/cutover and pending/unknown results honestly; no one-click seamless migration claim until implemented and tested.
This amends the design handoff; no implementation of this task is claimed by P1-03.
