# P0-09 — Provider Feasibility

| Field | Value |
|---|---|
| Phase | 0 — Product & Technical Foundation |
| Status | Proposed; implementation not verified |
| Criticality | High |
| Source | [PHASE_00_FOUNDATION.md](../../phases/PHASE_00_FOUNDATION.md), sections 0.8.4, 0.11–0.12 |
| Hard dependencies for acceptance | P0-01, P0-08 |
| Start dependencies | P0-01 |
| Review required | Yes |

Follow the shared [Execution Protocol](../EXECUTION_PROTOCOL.md) and [Report Template](../IMPLEMENTATION_REPORT_TEMPLATE.md). The existing repository may differ from this specification; reconcile before implementing and do not silently weaken invariants.

## 1. Objective

Validate Quiltt-first with FinGoal versus direct Plaid using current official contracts and permitted synthetic sandbox experiments.

## 2. Context and dependency readiness

Read PROJECT_VISION, Phase 0, AGENTS.md (where present), relevant ADRs and accepted dependency reports. Hard dependencies must be verified before acceptance. Start dependencies permit preliminary work only; cross-cutting tasks must return for final integration review. P0-09 sandbox exceptions require explicit approval, not a fictional pass.

## 3. Pre-implementation audit

Inspect existing provider research, accepted ADRs, available sandbox access and mock contracts. Record evidence date, environment, API/schema version and which credentials/permissions are actually available. Do not treat earlier descriptions as current verified facts.

Record base revision, baseline checks, existing implementation, gaps, reuse and proposed deviations before editing code.

## 4. Functional requirements

- Compare Quiltt, Plaid and FinGoal on connection/session scope, account types including business, history, pagination/change detection, balance semantics, categories, tags/profile insights, freshness, webhooks, repair/reconnect, disconnect/delete and error/limit handling.
- When authorized sandbox credentials exist, create synthetic profile/session, connect multiple test accounts including business scenario if supported, retrieve balances/history/enrichment, verify webhook signature mechanism, exercise refresh, reconnect, disconnect and deletion. Use isolated test environments and record sanitized evidence; no real bank credentials.
- Investigate profile-to-workspace mapping, shared accounts, multiple businesses and upstream identity changes. Establish which capabilities are demonstrated, documented only, unavailable or unknown.
- Build cost model with confirmed pricing units/minimums/refresh fees versus assumptions; record contract questions about retention, deletion, derived data, AI usage, downstream sharing and real business account coverage. No paid signup or commercial commitment without approval.
- If sandbox blocked, continue research, explicitly record missing tests and exception request; final selection remains proposed until validated. Mock demo must not depend on sandbox access.

## 5. Technical requirements and architecture constraints

Use the Phase 0 modular monolith and accepted ADRs; prefer existing interfaces and pinned dependencies. All changes must satisfy the task-specific requirements above, shared execution protocol, and existing security and financial invariants. Use explicit types, bounded inputs and deterministic tests. Where names or paths differ, document the mapping rather than duplicating components. Do not introduce production integrations or future-phase features.

## 6. Implementation steps

1. Collect current official docs and date/version references; create capability matrix.
2. Run authorized isolated sandbox probes and cleanup; capture sanitized outputs and error cases.
3. Compare observed response semantics against P0-08 contracts; propose changes without modifying accepted interfaces silently.
4. Document commercial questions, cost scenarios, blockers and ADR-013 recommendation.

## 7. Deliverables

docs/providers/quiltt.md, plaid.md, fingoal.md, provider-comparison.md, provider-cost-model.md; sandbox evidence matrix; proposed ADR-013 and blocker register.

## 8. Security requirements

Use only test credentials in local secret store; never commit raw payloads, tokens or account identifiers. Verify endpoint environment before calls. Stop if a requested operation needs real banking access or commercial authorization.

## 9. Test scenarios

| Test ID | Scenario | Expected result | Evidence status |
|---|---|---|---|
| P0-09-TEST-001 | Review official docs for each provider | Dated, linked evidence and clear uncertainty | Pending |
| P0-09-TEST-002 | Create/connect/read synthetic sandbox accounts if available | Observed fields and scope recorded, otherwise blocked | Pending |
| P0-09-TEST-003 | Probe business accounts and enrichment if available | Coverage limits documented, no production inference | Pending |
| P0-09-TEST-004 | Verify webhook test and lifecycle cleanup if available | Observed result or explicit unavailable status | Pending |
| P0-09-TEST-005 | Compare API sign/date/cursor semantics | Contract gaps captured in mapping matrix | Pending |
| P0-09-TEST-006 | Review pricing scenario calculation | Assumptions separated from verified quoted charges | Pending |

Execute relevant existing regression checks in addition to these cases. Record exact commands and outcomes in the task report. Pending evidence is not a passing test.

## 10. Acceptance criteria

- [ ] Provider comparison and cost model documented with evidence.
- [ ] Sandbox experiments executed where authorized; each unavailable case explicitly marked blocked/not run.
- [ ] Provider profile/consent/storage questions documented and mock compatibility checked.
- [ ] ADR-013 remains proposed if technical/commercial questions unresolved.
- [ ] Any exception permitting Phase 0 demo progression is approved and recorded, not treated as provider validation.
- [ ] Task report documents actual implementation, evidence, deviations, known limitations and handoff.
- [ ] Reviewer accepts the change against the current repository revision.

## 11. Out of scope

Production bank connectivity, purchasing access, final legal opinions, full provider adapters.

## 12. Documentation and ADR updates

Provider research files; ADR-013; Phase 1 risk register. Reference official links in Phase 0 section 0.8.4 and validate at execution.

## 13. Completion report and handoff

Create `reports/P0-09_REPORT.md` using the shared template. Record implemented and deferred work, actual test results, migration considerations, security review and unresolved blockers. Do not mark completed until reviewed.

Phase 1 receives observed API capabilities, field mappings, unresolved pricing and contract questions, sandbox blockers and selection recommendation.

Do not automatically start another task.

## CR-0001 approved amendment — 2026-12-02

Authority: [approved scope](CR-0001_APPROVAL.md) and [ADR-014](../../decisions/ADR-014-tenancy.md). Original requirements/test IDs remain mandatory.

Validate white-label/embedded rights, disclosures, provider configuration/profile namespaces, customer separation, retention/delete/derived-data rights, billing/subprocessors and downstream restrictions. Separate documented/demonstrated/unknown/unsupported; no live pilot, paid commitment or implied approval. WL-22; original hard/start dependencies and sandbox gates remain.

## Maintainer-approved Phase0 scope amendment — 2026-12-04

The maintainer accepted the existing committed Sandbox result at535422e as
sufficient for this Phase0 task, explicitly deferring further provider research.
See [the acceptance and FOLLOWUP-P009-01](reports/P0-09_REPORT.md). Original
requirements/scenarios remain the research checklist; unexecuted capabilities
are not relabeled demonstrated. Complete the affected comparative, FinGoal,
business, lifecycle/webhook/refresh and commercial/data-use research before
affected Phase1 provider approval or any expanded/live/paid/customer-data use.
This scope decision does not waive tenant/consent/security/financial integrity
controls, select a production provider, authorize customer data or approve Phase1.
