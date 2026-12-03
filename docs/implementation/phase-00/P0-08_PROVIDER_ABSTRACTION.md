# P0-08 — Provider Abstraction

| Field | Value |
|---|---|
| Phase | 0 — Product & Technical Foundation |
| Status | Proposed; implementation not verified |
| Criticality | Critical |
| Source | [PHASE_00_FOUNDATION.md](../../phases/PHASE_00_FOUNDATION.md), sections 0.8, 0.7, 0.11 |
| Hard dependencies for acceptance | P0-07 |
| Start dependencies | P0-07 |
| Review required | Yes |

Follow the shared [Execution Protocol](../EXECUTION_PROTOCOL.md) and [Report Template](../IMPLEMENTATION_REPORT_TEMPLATE.md). The existing repository may differ from this specification; reconcile before implementing and do not silently weaken invariants.

## 1. Objective

Define typed capability-aware financial provider and enrichment interfaces with a functional Mock Provider.

## 2. Context and dependency readiness

Read PROJECT_VISION, Phase 0, AGENTS.md (where present), relevant ADRs and accepted dependency reports. Hard dependencies must be verified before acceptance. Start dependencies permit preliminary work only; cross-cutting tasks must return for final integration review. P0-09 sandbox exceptions require explicit approval, not a fictional pass.

## 3. Pre-implementation audit

Inspect canonical domain, scoped identities, future synchronization contracts and Phase 1 provisional requirements. Verify no provider-specific objects leak into domain or frontend. Coordinate with P0-09 on documented capabilities.

Record base revision, baseline checks, existing implementation, gaps, reuse and proposed deviations before editing code.

## 4. Functional requirements

- Define FinancialDataProvider and TransactionEnrichmentProvider protocols for profile creation, connection sessions, discovery, accounts, balances, sync, refresh, disconnect, deletion and enrichment where supported. Use typed requests/results/errors and capability flags for optional operations, pagination vs incremental checkpoints, history and freshness.
- Define normalized results that represent additions/modifications/removals or bounded snapshots without pretending all providers expose the same features; distinguish unknown, unsupported and temporarily unavailable. Separate provider profile, connection and workspace identity; use server-authorized context.
- Implement registry/gateway and Mock Provider with deterministic fake IDs, synthetic account/balance/transaction retrieval, simulated connection lifecycle, revocation/disconnection, explicit unsupported capability behavior and no network access.
- Define enrichment contract with provenance and optional confidence; never make ingestion depend on enrichment availability. Do not send a second enrichment request for data already enriched by an intermediary in future implementations.
- Provide contract tests shared by future adapters; no real tokens, calls or production configuration in the functional Phase 0 path.

## 5. Technical requirements and architecture constraints

Use the Phase 0 modular monolith and accepted ADRs; prefer existing interfaces and pinned dependencies. All changes must satisfy the task-specific requirements above, shared execution protocol, and existing security and financial invariants. Use explicit types, bounded inputs and deterministic tests. Where names or paths differ, document the mapping rather than duplicating components. Do not introduce production integrations or future-phase features.

## 6. Implementation steps

1. Design protocols, DTOs, error taxonomy, capabilities and checkpoint semantics.
2. Implement gateway resolution and mock adapter; connect normalized results to canonical domain via scoped service.
3. Add mock lifecycle and enrichment fixtures; exercise idempotent import using domain identity.
4. Document adapter authoring guide and deferred operations; validate contract tests.

## 7. Deliverables

Typed protocols, gateway, capability registry, mock adapter, normalized DTOs, contract tests and provider integration guide.

## 8. Security requirements

Profile IDs not accepted as authorization from client input. No credentials or raw payloads in DTOs/logs. Unsupported operations fail explicitly; mock mode cannot reach live endpoints.

## 9. Test scenarios

| Test ID | Scenario | Expected result | Evidence status |
|---|---|---|---|
| P0-08-TEST-001 | Connect/discover/sync through Mock (T-011) | Deterministic authorized normalized data | Pending |
| P0-08-TEST-002 | Invoke unsupported operation | Typed unsupported error; no false success | Pending |
| P0-08-TEST-003 | Repeat mock import | No duplicate canonical records | Pending |
| P0-08-TEST-004 | Return missing balance or enrichment | Null/pending preserved; transaction remains usable | Pending |
| P0-08-TEST-005 | Use unauthorized profile context | Denied before provider call | Pending |
| P0-08-TEST-006 | Disconnect simulated connection | Subsequent sync blocked within its scope | Pending |

Execute relevant existing regression checks in addition to these cases. Record exact commands and outcomes in the task report. Pending evidence is not a passing test.

## 10. Acceptance criteria

- [ ] Provider and enrichment contracts are typed and documented.
- [ ] Mock provider passes lifecycle and capability contract tests.
- [ ] Gateway does not expose vendor-specific raw objects to domain.
- [ ] No network access or live financial data required.
- [ ] Phase 1 integration extension points and open questions recorded.
- [ ] Task report documents actual implementation, evidence, deviations, known limitations and handoff.
- [ ] Reviewer accepts the change against the current repository revision.

## 11. Out of scope

Actual Quiltt/Plaid production adapters, webhook implementation, full synchronization and enrichment engines.

## 12. Documentation and ADR updates

ADR-006; provider abstraction and adapter contract docs.

## 13. Completion report and handoff

Create `reports/P0-08_REPORT.md` using the shared template. Record implemented and deferred work, actual test results, migration considerations, security review and unresolved blockers. Do not mark completed until reviewed.

P0-09/10/15 receive stable mock and provider contracts; Phase 1 receives adapter and checkpoint requirements.

Do not automatically start another task.

## CR-0001 approved amendment — 2026-12-02

Authority: [approved scope](CR-0001_APPROVAL.md) and [ADR-014](../../decisions/ADR-014-tenancy.md). Original requirements/test IDs remain mandatory.

Dispatch only after revised P0-07 acceptance and recorded CR closure. Reuse verified tenant/provider namespace references; extend typed gateway/Mock capabilities with independent A/B records, no credential exposure or cross-tenant deduplication. WL-21; unsupported remains honest, no network calls.
