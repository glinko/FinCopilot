# P0-06 — Workspace Management

| Field | Value |
|---|---|
| Phase | 0 — Product & Technical Foundation |
| Status | Proposed; implementation not verified |
| Criticality | Critical |
| Source | [PHASE_00_FOUNDATION.md](../../phases/PHASE_00_FOUNDATION.md), sections 0.3, 0.7, 0.10, 0.11 |
| Hard dependencies for acceptance | P0-05 |
| Start dependencies | P0-05 |
| Review required | Yes |

Follow the shared [Execution Protocol](../EXECUTION_PROTOCOL.md) and [Report Template](../IMPLEMENTATION_REPORT_TEMPLATE.md). The existing repository may differ from this specification; reconcile before implementing and do not silently weaken invariants.

## 1. Objective

Implement multi-workspace ownership and centralized authorization for personal, household and separate business contexts.

## 2. Context and dependency readiness

Read PROJECT_VISION, Phase 0, AGENTS.md (where present), relevant ADRs and accepted dependency reports. Hard dependencies must be verified before acceptance. Start dependencies permit preliminary work only; cross-cutting tasks must return for final integration review. P0-09 sandbox exceptions require explicit approval, not a fictional pass.

## 3. Pre-implementation audit

Inspect user schema, principal dependency, RLS design, existing workspace/membership records and frontend selector. Confirm migration ownership and shared security requirements with P0-11.

Record base revision, baseline checks, existing implementation, gaps, reuse and proposed deviations before editing code.

## 4. Functional requirements

- Create workspaces, memberships and business_entities with UUIDs, foreign keys, distinct personal/household/business types and role enum Owner/Admin/Member/Accountant/Viewer. Implement Owner permissions; unsupported delegated permissions deny by default. Create workspace and owner membership atomically.
- Allow multiple independent business workspaces; distinguish legal entity/activity metadata from verified ownership. Avoid collecting EIN/SSN. Household membership never implies access to private accounts.
- Implement GET/POST /workspaces, GET/PATCH /workspaces/{id}, membership-aware selector and scope resolution. Unified is a projection of permitted workspaces, not a persisted owner or access bypass.
- Implement centralized service authorization and PostgreSQL RLS defense-in-depth with non-bypass runtime role, transaction-scoped context and safe connection pool reuse. Define explicit source permissions for later cross-workspace data disclosure; allocation alone is never authorization.

## 5. Technical requirements and architecture constraints

Use the Phase 0 modular monolith and accepted ADRs; prefer existing interfaces and pinned dependencies. All changes must satisfy the task-specific requirements above, shared execution protocol, and existing security and financial invariants. Use explicit types, bounded inputs and deterministic tests. Where names or paths differ, document the mapping rather than duplicating components. Do not introduce production integrations or future-phase features.

## 6. Implementation steps

1. Agree model and permission matrix; write migrations with atomic owner creation.
2. Implement policy/service functions and scoped repositories; apply RLS policies to available tables.
3. Add routes, validation and frontend selector/settings; do not implement invitations beyond approved scope.
4. Exercise two users, two businesses, household and unified selection with positive and negative tests.

## 7. Deliverables

Workspace/membership/business schema, authorization service, RLS policies, API and selector, access matrix and regression tests.

## 8. Security requirements

Validate object, list, mutation and aggregate access independently. Reject client role escalation and workspace ownership changes outside scope. Clear DB context on transaction end and test pool reuse; do not use superuser in app tests.

## 9. Test scenarios

| Test ID | Scenario | Expected result | Evidence status |
|---|---|---|---|
| P0-06-TEST-001 | Create Personal and Business spaces (T-001, T-002) | Owner membership committed atomically | Pending |
| P0-06-TEST-002 | Create two business spaces (T-003) | Independent IDs and access boundaries | Pending |
| P0-06-TEST-003 | Switch workspace (T-004) | Only authorized scopes selected | Pending |
| P0-06-TEST-004 | User B requests User A workspace (T-005) | Denied without metadata leakage | Pending |
| P0-06-TEST-005 | Household or Accountant role requests private records | Denied absent explicit access | Pending |
| P0-06-TEST-006 | Unified scope includes unauthorized ID | No unauthorized information returned | Pending |
| P0-06-TEST-007 | Reuse pooled DB connection with another principal | No context or row leakage | Pending |

Execute relevant existing regression checks in addition to these cases. Record exact commands and outcomes in the task report. Pending evidence is not a passing test.

## 10. Acceptance criteria

- [ ] Owner operations and selector work.
- [ ] Personal, Household and multiple Business contexts represented and tested.
- [ ] Unified is a computed authorized scope, not an owner.
- [ ] Centralized authorization and RLS run under non-bypass role.
- [ ] Unsupported roles fail closed; negative tests pass.
- [ ] Task report documents actual implementation, evidence, deviations, known limitations and handoff.
- [ ] Reviewer accepts the change against the current repository revision.

## 11. Out of scope

Full invitation/delegation workflow, accountant UI, live bank grants, tax profiles.

## 12. Documentation and ADR updates

ADR-005; access matrix and RLS policy docs; workspace API docs.

## 13. Completion report and handoff

Create `reports/P0-06_REPORT.md` using the shared template. Record implemented and deferred work, actual test results, migration considerations, security review and unresolved blockers. Do not mark completed until reviewed.

P0-07/10/11/15 receive workspace ownership, membership and authorization contracts.

Do not automatically start another task.

## CR-0001 approved amendment — 2026-12-02

Authority: [approved scope](CR-0001_APPROVAL.md) and [ADR-014](../../decisions/ADR-014-tenancy.md). Original requirements/test IDs remain mandatory.

Bind workspaces/memberships/business entities to immutable tenant roots with compound FKs, atomic Owner creation and same-tenant active membership. Unified is within one tenant plus workspace permission; tenant administration grants no finance. Preserve stable IDs/source privacy; verified mapping only. WL-05/06/07/08/09/10/17/18.
