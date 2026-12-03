# P0-10 — Synthetic Data Engine

| Field | Value |
|---|---|
| Phase | 0 — Product & Technical Foundation |
| Status | Proposed; implementation not verified |
| Criticality | High |
| Source | [PHASE_00_FOUNDATION.md](../../phases/PHASE_00_FOUNDATION.md), sections 0.9, 0.4, 0.10 |
| Hard dependencies for acceptance | P0-07, P0-08 |
| Start dependencies | P0-07, P0-08 |
| Review required | Yes |

Follow the shared [Execution Protocol](../EXECUTION_PROTOCOL.md) and [Report Template](../IMPLEMENTATION_REPORT_TEMPLATE.md). The existing repository may differ from this specification; reconcile before implementing and do not silently weaken invariants.

## 1. Objective

Generate coherent, reproducible financial histories with six fictional personas and separate evaluation ground truth.

## 2. Context and dependency readiness

Read PROJECT_VISION, Phase 0, AGENTS.md (where present), relevant ADRs and accepted dependency reports. Hard dependencies must be verified before acceptance. Start dependencies permit preliminary work only; cross-cutting tasks must return for final integration review. P0-09 sandbox exceptions require explicit approval, not a fictional pass.

## 3. Pre-implementation audit

Inspect domain constraints, mock adapter input, supported currencies and fixture tooling. Identify reference date, seed and generator version conventions. Ensure no real financial data is present.

Record base revision, baseline checks, existing implementation, gaps, reuse and proposed deviations before editing code.

## 4. Functional requirements

- Implement six personas: salaried employee, family (shared/private accounts), freelancer (irregular mixed use), small business owner (separate LLC and owner flows), financial stress (low reserve/debt), multiple businesses (independent entities/common merchants).
- Generate 1–24 months of history with configurable income/expenses, recurring payments, seasonality, price changes, shocks, internal transfers, refunds, pending/posted examples, mixed purchases, wrong-account business/personal purchases, duplicates, missing data and delayed/error cases.
- Use deterministic seed + explicit reference date + generator version and stable synthetic IDs; deterministic ordering and timezone. Keep ground truth separate from app-visible fixtures, never expose labels for future evaluations. Ledger balances reconcile to opening balance plus modeled movements with documented credit/liability semantics.
- Support CLI/Make seed PROFILE=... MONTHS=... SEED=... with explicit reference date option; activation/reset scoped to authenticated demo owner. Repeated seed activation must not duplicate records or overwrite unrelated workspaces.
- Generate expected outputs for later algorithms without claiming those algorithms implemented. Include fixtures for access isolation and duplicate account visibility.

## 5. Technical requirements and architecture constraints

Use the Phase 0 modular monolith and accepted ADRs; prefer existing interfaces and pinned dependencies. All changes must satisfy the task-specific requirements above, shared execution protocol, and existing security and financial invariants. Use explicit types, bounded inputs and deterministic tests. Where names or paths differ, document the mapping rather than duplicating components. Do not introduce production integrations or future-phase features.

## 6. Implementation steps

1. Design persona configuration and ground truth schema; define ledger accounting and synthetic ID strategy.
2. Implement deterministic generator, fixtures and mock adapter integration.
3. Implement scoped seed/activation/reset workflow and safe validation of parameters.
4. Add golden tests, reconciliation checks, edge case fixtures and separate evaluation output.

## 7. Deliverables

Six persona configurations, generator/CLI, demo fixtures, expected outcomes, deterministic tests and dataset documentation.

## 8. Security requirements

Fictional names/IDs only; no scraped or real banking records. Prevent seed/reset outside verified synthetic environment; no global deletion; ground truth inaccessible to ordinary frontend/API.

## 9. Test scenarios

| Test ID | Scenario | Expected result | Evidence status |
|---|---|---|---|
| P0-10-TEST-001 | Generate same profile/seed/date/version twice (T-012) | Identical canonical output | Pending |
| P0-10-TEST-002 | Generate 1 and 24 months | Valid bounded histories with expected date coverage | Pending |
| P0-10-TEST-003 | Reconcile balances and allocations for all six personas | Exact invariants hold | Pending |
| P0-10-TEST-004 | Generate mixed business and personal purchases | Source account and economic purpose remain separate | Pending |
| P0-10-TEST-005 | Activate same demo twice | No duplicates or unrelated changes | Pending |
| P0-10-TEST-006 | Reset User A demo while User B exists | User B records unaffected | Pending |
| P0-10-TEST-007 | Request ground truth via app endpoint | Not exposed | Pending |

Execute relevant existing regression checks in addition to these cases. Record exact commands and outcomes in the task report. Pending evidence is not a passing test.

## 10. Acceptance criteria

- [ ] All six personas available with coherent histories.
- [ ] Generator reproducibility and financial invariants verified.
- [ ] Expected outcomes isolated from application data.
- [ ] Mock provider can serve generated records.
- [ ] Scoped seed/reset operations cannot touch other users or non-demo data.
- [ ] Task report documents actual implementation, evidence, deviations, known limitations and handoff.
- [ ] Reviewer accepts the change against the current repository revision.

## 11. Out of scope

Production-data anonymization, real provider simulation guarantees, forecasting or tax calculations.

## 12. Documentation and ADR updates

Synthetic dataset guide, generator version/seed contract, README seed/reset instructions.

## 13. Completion report and handoff

Create `reports/P0-10_REPORT.md` using the shared template. Record implemented and deferred work, actual test results, migration considerations, security review and unresolved blockers. Do not mark completed until reviewed.

P0-15 receives demo activation fixtures; Phases 1–5 receive labeled test scenarios and expected outcomes.

Do not automatically start another task.

## CR-0001 approved amendment — 2026-12-02

Authority: [approved scope](CR-0001_APPROVAL.md) and [ADR-014](../../decisions/ADR-014-tenancy.md). Original requirements/test IDs remain mandatory.

Retain six personas; add first-party plus independent synthetic tenant contexts, explicit multi-membership identity, legitimate coincident external IDs in distinct verified namespaces, scoped deterministic seed/reset and negative fixtures. No customer data or tenant-wide destructive reset. WL-23.
