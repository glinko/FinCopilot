# P0-07 — Financial Domain Model

| Field | Value |
|---|---|
| Phase | 0 — Product & Technical Foundation |
| Status | Proposed; implementation not verified |
| Criticality | Critical |
| Source | [PHASE_00_FOUNDATION.md](../../phases/PHASE_00_FOUNDATION.md), sections 0.3–0.4, 0.7, 0.11 |
| Hard dependencies for acceptance | P0-03, P0-06 |
| Start dependencies | P0-03, P0-06 |
| Review required | Yes |

Follow the shared [Execution Protocol](../EXECUTION_PROTOCOL.md) and [Report Template](../IMPLEMENTATION_REPORT_TEMPLATE.md). The existing repository may differ from this specification; reconcile before implementing and do not silently weaken invariants.

## 1. Objective

Build the provider-independent financial domain with enforceable money, identity, allocation and ownership invariants.

## 2. Context and dependency readiness

Read PROJECT_VISION, Phase 0, AGENTS.md (where present), relevant ADRs and accepted dependency reports. Hard dependencies must be verified before acceptance. Start dependencies permit preliminary work only; cross-cutting tasks must return for final integration review. P0-09 sandbox exceptions require explicit approval, not a fictional pass.

## 3. Pre-implementation audit

Inspect accepted user/workspace schema, runtime roles, session boundaries, existing financial entities and Phase 1–3 contracts. Reconcile naming with Phase 0; do not implement later phases or duplicate tables.

Record base revision, baseline checks, existing implementation, gaps, reuse and proposed deviations before editing code.

## 4. Functional requirements

- Implement Money value object using signed integer minor units and explicit currency/exponent (or reviewed exact Decimal representation). Reject float input, invalid precision, unsupported currency/exponent and cross-currency arithmetic. Define debit/credit signs, rounding and API serialization safe for large integers.
- Implement accounts, connections, transactions, transaction_versions, transaction_allocations, classifications and balance_snapshots base models. Use stable UUIDs; scope external identity by provider and verified connection/account namespace; unique constraints prevent concurrent duplicate import. Unknown available balance remains null, never zero.
- Keep bank/source facts separate from purpose, category, economic type, review and tax review. Version source corrections; user classifications cannot mutate source facts. Preserve classification source and confidence only if known; no fabricated confidence. Account usage (personal/business/mixed/unknown) and ownership are independent.
- Finalize allocation sets atomically: exact sum, currency and compatible sign; reject unauthorized target workspace or partial write. Lock source transaction or use reviewed optimistic version plus DB enforcement to prevent concurrent inconsistent finalizations. A revised amount invalidates/reopens affected allocations rather than silently altering a user decision. Allocation does not grant source access.
- Create scoped repositories, FKs, unique/index constraints, migration and RLS policies; tests must use actual PostgreSQL runtime role. Document future sync_state, webhook_events, transfer_links, expense_reviews, tax_rule_versions contracts without premature implementation.

## 5. Technical requirements and architecture constraints

Use the Phase 0 modular monolith and accepted ADRs; prefer existing interfaces and pinned dependencies. All changes must satisfy the task-specific requirements above, shared execution protocol, and existing security and financial invariants. Use explicit types, bounded inputs and deterministic tests. Where names or paths differ, document the mapping rather than duplicating components. Do not introduce production integrations or future-phase features.

## 6. Implementation steps

1. Define domain types and invariants with explicit examples; record ADR-007 and agree transaction sign convention.
2. Create schema migrations, typed repositories, scoped external identity and versioned source-write path.
3. Implement allocation transaction service, classification provenance and balance semantics; ensure all application write paths honor constraints.
4. Implement PostgreSQL integration and concurrency tests; verify clean/upgrade migrations and scoped reads. Export stable contracts for P0-08 and P0-10.

## 7. Deliverables

Financial domain package, canonical schema and migrations, Money and entity types, scoped repositories, allocation/classification services, invariant test suite, future contracts document.

## 8. Security requirements

No full account numbers, credentials or raw provider payloads. No source record or balance exposure via attribution. Test list/get/aggregate under non-owner DB roles. Restrict direct writes; enforce atomic integrity even with concurrent service calls.

## 9. Test scenarios

| Test ID | Scenario | Expected result | Evidence status |
|---|---|---|---|
| P0-07-TEST-001 | Import same external record twice and concurrently (T-007) | One canonical record within verified identity scope | Pending |
| P0-07-TEST-002 | Allocate -120000 USD as -90000 and -30000 (T-008) | Exact successful split | Pending |
| P0-07-TEST-003 | Attempt -90000 and -40000 (T-009) | Entire allocation operation rejected; prior state unchanged | Pending |
| P0-07-TEST-004 | Attempt parallel incompatible finalizations | At most one valid revision commits; no broken sum | Pending |
| P0-07-TEST-005 | Compute 0.10 + 0.20 in exact representation (T-010) | 30 minor units, no float accepted | Pending |
| P0-07-TEST-006 | Combine USD and EUR | Rejected absent explicit conversion | Pending |
| P0-07-TEST-007 | Edit category/purpose/allocation (T-019) | Original bank amount, date and source identity unchanged | Pending |
| P0-07-TEST-008 | Change source amount on finalized transaction | New revision and review state; old split not silently reused | Pending |
| P0-07-TEST-009 | Business member reads allocated personal transaction without grant (T-006) | Denied; no unrelated personal data | Pending |
| P0-07-TEST-010 | Read null available balance | Null remains unknown; credit limit not cash | Pending |

Execute relevant existing regression checks in addition to these cases. Record exact commands and outcomes in the task report. Pending evidence is not a passing test.

## 10. Acceptance criteria

- [ ] Canonical schema and typed money model implemented and migrated.
- [ ] Exact precision, currency and scoped identity invariants verified against PostgreSQL.
- [ ] Allocation finalization is atomic and concurrency-safe; source facts remain immutable to user edits.
- [ ] Cross-workspace attribution does not grant access and RLS tests pass.
- [ ] Classifications and revisions preserve provenance; unknown data stays unknown.
- [ ] Later-phase contracts explicitly separated from implemented functionality.
- [ ] Task report documents actual implementation, evidence, deviations, known limitations and handoff.
- [ ] Reviewer accepts the change against the current repository revision.

## 11. Out of scope

Live banking, full pending-to-posted reconciliation, cross-provider identity matching, tax eligibility, economic transfer matching, ML or analytics.

## 12. Documentation and ADR updates

ADR-007, ADR-004 update if needed, domain dictionary, ER diagram, migration and financial invariant documentation.

## 13. Completion report and handoff

Create `reports/P0-07_REPORT.md` using the shared template. Record implemented and deferred work, actual test results, migration considerations, security review and unresolved blockers. Do not mark completed until reviewed.

P0-08/10/15 receive canonical types, repositories, sign convention, allocation semantics, seed integration contracts.

Do not automatically start another task.

## CR-0001 approved amendment — 2026-12-02

Authority: [approved scope](CR-0001_APPROVAL.md) and [ADR-014](../../decisions/ADR-014-tenancy.md). Original requirements/test IDs remain mandatory.

Reuse exact Money, source/decision separation, nulls, revisions/locks and complete exact allocation sets. Add tenant-consistent lineage on8 financial tables, independent same-tenant destinations, verified provider environment/config namespace and scoped repositories plus all6 privileged writers/helpers/triggers. Append migrations after p007_0004; never rewrite applied history. No cross-tenant identity/link/grant or default tenant. Original financial tests plus applicable WL-01 through WL-20, nonempty legacy upgrade/recovery and independent revised prerequisite/P0-07 acceptance are required. Gate closure remains separate.
