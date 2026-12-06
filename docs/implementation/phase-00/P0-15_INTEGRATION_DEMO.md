# P0-15 — Integration & Demo

| Field | Value |
|---|---|
| Phase | 0 — Product & Technical Foundation |
| Status | Maintainer-accepted current implementation; F16-01/02 verification follow-ups retained; see [acceptance](P0-15_ACCEPTANCE.md) |
| Criticality | High |
| Source | [PHASE_00_FOUNDATION.md](../../phases/PHASE_00_FOUNDATION.md), sections 0.9–0.10, 0.13, 0.17–0.18 |
| Hard dependencies for acceptance | P0-02, P0-03, P0-04, P0-05, P0-06, P0-07, P0-08, P0-09, P0-10, P0-11, P0-12, P0-13, P0-14 |
| Start dependencies | P0-02, P0-03, P0-04 |
| Review required | Yes |

Follow the shared [Execution Protocol](../EXECUTION_PROTOCOL.md) and [Report Template](../IMPLEMENTATION_REPORT_TEMPLATE.md). The existing repository may differ from this specification; reconcile before implementing and do not silently weaken invariants.

## 1. Objective

Integrate the foundation into a working synthetic-only end-to-end application.

## 2. Context and dependency readiness

Read PROJECT_VISION, Phase 0, AGENTS.md (where present), relevant ADRs and accepted dependency reports. Hard dependencies must be verified before acceptance. Start dependencies permit preliminary work only; cross-cutting tasks must return for final integration review. P0-09 sandbox exceptions require explicit approval, not a fictional pass.

## 3. Pre-implementation audit

Review accepted dependency reports and run clean setup; identify outstanding integration gaps and permitted P0-09 sandbox exception. Reconcile route names, generated client, schema, session policy, workspace authorization and demo activation/reset semantics.

Record base revision, baseline checks, existing implementation, gaps, reuse and proposed deviations before editing code.

## 4. Functional requirements

- Wire provider-hosted registration/sign-in, onboarding (Personal, Business or Both; goals/interests; demo persona), workspace creation/selector and authorized account/transaction views. Household model and boundaries tested; unsupported collaboration workflows clearly unavailable.
- Implement /api/v1/demo/profiles and /demo/activate plus accounts/transactions read routes through canonical services, not hard-coded frontend financial values. Add pagination, empty/loading/error states. Seed only scoped synthetic data.
- Provide Today synthetic summary and Accounts view, Personal/Business/Unified selector. Compute simple exact summaries from authorized unique accounts; distinguish business cash from personal cash, avoid duplicate balances and mixed-currency aggregation. Label all demo data; future analytics/AI/forecast/review features are placeholders, not real advice.
- Integrate consent display and revoke path, guarded reset, sample worker operation, health and observability. Add Playwright end-to-end tests to CI; ensure clean bootstrap/up/seed/test commands work.
- No bank API access required. A P0-09 external sandbox exception may allow demo only if explicitly approved; all actual mandatory security/financial controls must pass.

## 5. Technical requirements and architecture constraints

Use the Phase 0 modular monolith and accepted ADRs; prefer existing interfaces and pinned dependencies. All changes must satisfy the task-specific requirements above, shared execution protocol, and existing security and financial invariants. Use explicit types, bounded inputs and deterministic tests. Where names or paths differ, document the mapping rather than duplicating components. Do not introduce production integrations or future-phase features.

## 6. Implementation steps

1. Run clean startup and audit dependency interfaces; resolve integration-only gaps or return changes to responsible task.
2. Connect onboarding, workspace selector and typed API to mock/canonical services.
3. Implement authorized demo summaries and transaction/account views; integrate privacy and error states.
4. Run complete browser, API and security scenarios for two users and multiple workspaces; verify restart and scoped reset.
5. Update README, smoke workflow, demo screenshots using fictional data and handoff report.

## 7. Deliverables

Working local application, onboarding and demo routes, authorized synthetic summaries, integration/E2E tests, updated startup instructions and demo runbook.

## 8. Security requirements

Demo data only; no live connector or provider secrets. Authorization checked server-side for lists and totals. Revoked consent and stale cache must not leak data. Reset scoped to demo data and authenticated owner.

## 9. Test scenarios

| Test ID | Scenario | Expected result | Evidence status |
|---|---|---|---|
| P0-15-TEST-001 | Fresh clone/bootstrap/up and register | User reaches onboarding and demo dashboard | Pending |
| P0-15-TEST-002 | Activate each of six personas | Accounts and transactions load with synthetic labels | Pending |
| P0-15-TEST-003 | Switch Personal/Business/Unified (T-004, T-018) | Correct authorized unique-account totals; separate personal/business cash | Pending |
| P0-15-TEST-004 | User B guesses User A account or workspace | Denied at API and UI | Pending |
| P0-15-TEST-005 | Revoke consent then refresh page (T-013, T-020) | Revoked data unavailable; unrelated permitted data intact | Pending |
| P0-15-TEST-006 | Repeat demo activation and reset | No duplicate records or cross-user deletion | Pending |
| P0-15-TEST-007 | Restart containers and worker (T-014, T-015) | Persistent state and idempotent task behavior | Pending |
| P0-15-TEST-008 | Open AI/forecast route | Clearly unavailable; no real financial advice or LLM call | Pending |

Execute relevant existing regression checks in addition to these cases. Record exact commands and outcomes in the task report. Pending evidence is not a passing test.

## 10. Acceptance criteria

- [ ] Fresh environment supports working registration, onboarding and synthetic demo.
- [ ] All six personas accessible through scoped activation.
- [ ] Workspace selector, accounts, transactions and basic summaries use backend data.
- [ ] Unified totals deduplicate accounts and preserve ownership boundaries.
- [ ] Privacy, reset, worker and security smoke tests pass.
- [ ] No live banking, predictive advice or hidden production dependency.
- [ ] E2E checks added to CI and setup instructions validated.
- [ ] Task report documents actual implementation, evidence, deviations, known limitations and handoff.
- [ ] Reviewer accepts the change against the current repository revision.

## 11. Out of scope

Full analytics, transaction enrichment, business tax suggestions, AI, native mobile or production deployment.

## 12. Documentation and ADR updates

README, demo runbook, API route docs and test matrix; update relevant ADRs only via review.

## 13. Completion report and handoff

Create `reports/P0-15_REPORT.md` using the shared template. Record implemented and deferred work, actual test results, migration considerations, security review and unresolved blockers. Do not mark completed until reviewed.

P0-16 receives integrated app, clean startup evidence, E2E results and unresolved nonblocking limitations.

Do not automatically start another task.

## CR-0001 approved amendment — 2026-12-02

Authority: [approved scope](CR-0001_APPROVAL.md) and [ADR-014](../../decisions/ADR-014-tenancy.md). Original requirements/test IDs remain mandatory.

Demonstrate two synthetic organizations/themes with separate histories and authorized first-party experience, same-user tenant switching and cross-tenant denial. Integrate original demo/consent/worker/E2E checks; no real banking or commercial product claim. WL-27.
