# P0-04 — Frontend Foundation

| Field | Value |
|---|---|
| Phase | 0 — Product & Technical Foundation |
| Status | Proposed; implementation not verified |
| Criticality | Medium |
| Source | [PHASE_00_FOUNDATION.md](../../phases/PHASE_00_FOUNDATION.md), sections 0.5, 0.10, 0.13 |
| Hard dependencies for acceptance | P0-01, P0-03 |
| Start dependencies | P0-01, P0-03 |
| Review required | Yes |

Follow the shared [Execution Protocol](../EXECUTION_PROTOCOL.md) and [Report Template](../IMPLEMENTATION_REPORT_TEMPLATE.md). The existing repository may differ from this specification; reconcile before implementing and do not silently weaken invariants.

## 1. Objective

Create the responsive Next.js application shell and accessible UI primitives without presenting mock analytics as real.

## 2. Context and dependency readiness

Read PROJECT_VISION, Phase 0, AGENTS.md (where present), relevant ADRs and accepted dependency reports. Hard dependencies must be verified before acceptance. Start dependencies permit preliminary work only; cross-cutting tasks must return for final integration review. P0-09 sandbox exceptions require explicit approval, not a fictional pass.

## 3. Pre-implementation audit

Inspect existing frontend, design system, package manager, routing and any API client. Determine compatible Next.js/React/TypeScript versions and avoid replacing an accepted UI.

Record base revision, baseline checks, existing implementation, gaps, reuse and proposed deviations before editing code.

## 4. Functional requirements

- Build responsive navigation: Today, Understand, Future, Review, Journey, Ask AI, Accounts, Settings. Provide route shells for landing, login, register, onboarding and workspace/privacy settings; mark unavailable features clearly.
- Use typed components, Tailwind and shadcn/ui where compatible; keep data access behind an API client boundary. Workspace selector shell must not assume access from client state. UI must distinguish empty, loading, error and demo states.
- Basic keyboard navigation, focus, readable contrast, accessible form labels and mobile layout. Use synthetic placeholders explicitly labeled; no real bank connector or LLM calls.
- Authentication and live authorized data are connected in P0-05/06/15; until then do not claim protected routes or functional registration are implemented.

## 5. Technical requirements and architecture constraints

Use the Phase 0 modular monolith and accepted ADRs; prefer existing interfaces and pinned dependencies. All changes must satisfy the task-specific requirements above, shared execution protocol, and existing security and financial invariants. Use explicit types, bounded inputs and deterministic tests. Where names or paths differ, document the mapping rather than duplicating components. Do not introduce production integrations or future-phase features.

## 6. Implementation steps

1. Initialize or reconcile frontend and lockfile, TypeScript/lint settings.
2. Create navigation layout, routes and shared components; add error/loading/empty states.
3. Add typed client integration seam and synthetic-only shell, without hard-coded production credentials.
4. Test navigation, responsive layout and build; record API integration dependencies.

## 7. Deliverables

Frontend package, route shell, reusable UI components, responsive layout, build and component tests.

## 8. Security requirements

No tokens in localStorage by default; do not expose server secrets in public env. No unsanitized external HTML. Client route guards are UX only, never an authorization boundary.

## 9. Test scenarios

| Test ID | Scenario | Expected result | Evidence status |
|---|---|---|---|
| P0-04-TEST-001 | Render desktop and mobile widths | Navigation usable without overflow | Pending |
| P0-04-TEST-002 | Navigate future-feature route | Clear unavailable/placeholder state | Pending |
| P0-04-TEST-003 | Keyboard traverse interactive components | Visible focus and accessible labels | Pending |
| P0-04-TEST-004 | Run typecheck, lint and build | Successful with pinned dependencies | Pending |
| P0-04-TEST-005 | Simulate API failure at client boundary | Sanitized error and recovery state | Pending |

Execute relevant existing regression checks in addition to these cases. Record exact commands and outcomes in the task report. Pending evidence is not a passing test.

## 10. Acceptance criteria

- [ ] All Phase 0 route shells exist and build.
- [ ] Navigation and basic accessibility checks pass.
- [ ] Demo content is visibly labeled and future features are not represented as live.
- [ ] Typed API integration seam available for P0-05/15.
- [ ] Task report documents actual implementation, evidence, deviations, known limitations and handoff.
- [ ] Reviewer accepts the change against the current repository revision.

## 11. Out of scope

Full OIDC integration, actual workspace authorization, financial analytics, mobile native apps, real bank connection.

## 12. Documentation and ADR updates

ADR-003, UI route map and frontend setup instructions.

## 13. Completion report and handoff

Create `reports/P0-04_REPORT.md` using the shared template. Record implemented and deferred work, actual test results, migration considerations, security review and unresolved blockers. Do not mark completed until reviewed.

P0-05/06/15 receive shell components, routing, API client seam and design conventions.

Do not automatically start another task.

## CR-0001 approved amendment — 2026-12-02

Authority: [approved scope](CR-0001_APPROVAL.md) and [ADR-014](../../decisions/ADR-014-tenancy.md). Original requirements/test IDs remain mandatory.

Consume accepted P0-03 metadata/config contracts. Add safe tenant state generation/switch invalidation and two validated themes without redesign. No executable brand content, remote logos, token storage, flag-derived permission or unavailable-feature activation. WL-19/20 plus all original responsive/accessibility tests. Hard/start dependencies become P0-01,P0-03.
