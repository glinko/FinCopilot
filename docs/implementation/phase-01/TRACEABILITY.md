# Phase 1 — Requirement and test traceability

P1-01 audit baseline `bfc08ae`, 2026-12-05. Original task/test ownership retained; current compatibility and status are in the source reconciliation and extension map. No Phase 1 feature is claimed complete. Original [specification](../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) remains the requirements source. The [reconciliation](../../phases/PHASE_01_RECONCILIATION.md) maps every section1.1–1.34 and its approved CR amendment; this index assigns task/test ownership. No row is passing evidence.

## Task-to-source coverage

| Task | Source sections | Original financial tests / additional task cases |
|---|---|---|
| [P1-01](P1-01_ARCHITECTURE_AUDIT.md) | 1.1, 1.17, 1.29, 1.30, 1.34 | F1-028,F1-037 plus its task test table |
| [P1-02](P1-02_SANDBOX.md) | 1.2, 1.4, 1.25 | F1-004,F1-019,F1-020,F1-039 plus its task test table |
| [P1-03](P1-03_QUILTT_CLIENT.md) | 1.2–1.4, 1.8, 1.23 | F1-012,F1-034,F1-039 plus its task test table |
| [P1-04](P1-04_PROFILES.md) | 1.5, 1.6.3, 1.18, CR-0001 | F1-001,F1-032,F1-037 plus its task test table |
| [P1-05](P1-05_CONNECTOR.md) | 1.6, 1.20, 1.25 | F1-002,F1-032,F1-039 plus its task test table |
| [P1-06](P1-06_ACCOUNTS.md) | 1.5–1.7, 1.11.4, 1.25 | F1-003,F1-004,F1-005,F1-017,F1-032 plus its task test table |
| [P1-07](P1-07_CONNECTION_LIFECYCLE.md) | 1.7, 1.18.1, 1.23 | F1-010,F1-017,F1-030,F1-034 plus its task test table |
| [P1-08](P1-08_DATABASE.md) | 1.10, 1.17, 1.18, 1.22 | F1-014,F1-028,F1-029,F1-037 plus its task test table |
| [P1-09](P1-09_NORMALIZATION.md) | 1.10, 1.11, 1.17 | F1-014,F1-027,F1-028 plus its task test table |
| [P1-10](P1-10_WEBHOOKS.md) | 1.9, 1.22, 1.25 | F1-008,F1-009,F1-010,F1-035,F1-039 plus its task test table |
| [P1-11](P1-11_INITIAL_SYNC.md) | 1.3, 1.8, 1.23 | F1-006,F1-007,F1-012,F1-029,F1-035,F1-038 plus its task test table |
| [P1-12](P1-12_INCREMENTAL_SYNC.md) | 1.8, 1.9.3, 1.23 | F1-010,F1-011,F1-012,F1-029,F1-034,F1-035,F1-038 plus its task test table |
| [P1-13](P1-13_RECONCILIATION.md) | 1.11, 1.17, 1.22 | F1-013,F1-014,F1-015,F1-016,F1-017,F1-018,F1-038 plus its task test table |
| [P1-14](P1-14_BALANCES.md) | 1.15–1.16 | F1-027,F1-028,F1-040 plus its task test table |
| [P1-15](P1-15_FINGOAL.md) | 1.4.3, 1.12–1.13 | F1-019,F1-020,F1-022,F1-032 plus its task test table |
| [P1-16](P1-16_TAXONOMY.md) | 1.12, 1.13.4 | F1-021,F1-022,F1-025 plus its task test table |
| [P1-17](P1-17_ATTRIBUTION.md) | 1.14, 1.20.3, 1.25.2 | F1-023,F1-024,F1-025,F1-026,F1-033 plus its task test table |
| [P1-18](P1-18_EVENTS.md) | 1.9.3, 1.22 | F1-008,F1-010,F1-029,F1-031,F1-035 plus its task test table |
| [P1-19](P1-19_DATA_QUALITY.md) | 1.16, 1.19, 1.32 | F1-027,F1-028,F1-032,F1-040 plus its task test table |
| [P1-20](P1-20_API_UI.md) | 1.6–1.7, 1.20–1.21 | F1-002,F1-005,F1-022,F1-023,F1-032,F1-033,F1-037,F1-040 plus its task test table |
| [P1-21](P1-21_PRIVACY.md) | 1.18, 1.21.4, 1.25 | F1-029,F1-030,F1-031,F1-032,F1-037,F1-039 plus its task test table |
| [P1-22](P1-22_OBSERVABILITY.md) | 1.23–1.24 | F1-034,F1-035,F1-039 plus its task test table |
| [P1-23](P1-23_MANUAL_CSV.md) | 1.26 | F1-016,F1-028,F1-039 plus its task test table |
| [P1-24](P1-24_MOCK_SCENARIOS.md) | 1.28.2 | F1-008,F1-010,F1-012,F1-013,F1-014,F1-015,F1-017,F1-019,F1-029,F1-032,F1-036,F1-038 plus its task test table |
| [P1-25](P1-25_INTEGRATION_REVIEW.md) | 1.25, 1.28, 1.31 | F1-001–F1-040 plus its task test table |
| [P1-26](P1-26_COMPLETION_REVIEW.md) | 1.31–1.32, 1.34 | F1-001–F1-040 plus its task test table |

## Original F1-001–040 coverage

| Original test | Primary implementation/test owner | Required verification |
|---|---|---|
| F1-001 | P1-04; P1-25 independently verifies integrated result | Authorized synthetic provider contract plus deterministic/real DB regression; actual provider limits reported |
| F1-002 | P1-05; P1-25 independently verifies integrated result | Authorized synthetic provider contract plus deterministic/real DB regression; actual provider limits reported |
| F1-003 | P1-06; P1-25 independently verifies integrated result | Authorized synthetic provider contract plus deterministic/real DB regression; actual provider limits reported |
| F1-004 | P1-06; P1-25 independently verifies integrated result | Authorized synthetic provider contract plus deterministic/real DB regression; actual provider limits reported |
| F1-005 | P1-06; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-006 | P1-11; P1-25 independently verifies integrated result | Authorized synthetic provider contract plus deterministic/real DB regression; actual provider limits reported |
| F1-007 | P1-11; P1-25 independently verifies integrated result | Authorized synthetic provider contract plus deterministic/real DB regression; actual provider limits reported |
| F1-008 | P1-10; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-009 | P1-10; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-010 | P1-12; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-011 | P1-12; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-012 | P1-11; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-013 | P1-13; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-014 | P1-13; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-015 | P1-13; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-016 | P1-13; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-017 | P1-13; P1-25 independently verifies integrated result | Authorized synthetic provider contract plus deterministic/real DB regression; actual provider limits reported |
| F1-018 | P1-13; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-019 | P1-15; P1-25 independently verifies integrated result | Authorized synthetic provider contract plus deterministic/real DB regression; actual provider limits reported |
| F1-020 | P1-15; P1-25 independently verifies integrated result | Authorized synthetic provider contract plus deterministic/real DB regression; actual provider limits reported |
| F1-021 | P1-16; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-022 | P1-16; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-023 | P1-17; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-024 | P1-17; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-025 | P1-17; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-026 | P1-17; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-027 | P1-14; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-028 | P1-09; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-029 | P1-21; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-030 | P1-07; P1-25 independently verifies integrated result | Authorized synthetic provider contract plus deterministic/real DB regression; actual provider limits reported |
| F1-031 | P1-21; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-032 | P1-04; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-033 | P1-17; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-034 | P1-12; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-035 | P1-12; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-036 | P1-24; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-037 | P1-21; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-038 | P1-13; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-039 | P1-22; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |
| F1-040 | P1-19; P1-25 independently verifies integrated result | Deterministic golden cases plus actual DB/worker/browser level appropriate to interface; no mock-only substitute for isolation/races |

All cases execute under P1-25 with exact source/commands/environment/exit codes; unresolved required external behavior stays blocked. Add signed raw-body vectors, future timestamp/replay/key rotation, partial GraphQL200 errors, bounded pagination, expired lease, stale enrichment/source revision, subset token denial, source/target grant separation, export download expiry and deletion restore anti-resurrection negatives. Each owner adds tests with implementation; P1-25 is final integrated enforcement, not permission to delay security.

The40 catalog tests do not alone cover all DoD items. P1-25/26 also audit versioned categories/events/readiness, provider rights/costs, local+external privacy stages, all15 original synthetic scenarios, source-defined load targets and complete Phase1§1.31 checklist. Load targets remain unmeasured until execution on approved isolated capacity. Optional P1-23 and direct Plaid test obligations are explicit conditional scopes; no mandatory item is silently discarded.

## Original Phase1 Definition-of-Done coverage

Each original§1.31 checklist item remains mandatory; this table maps the implementing owner. P1-25 verifies integrated evidence and P1-26 performs independent source-bound closure audit for every row. All evidence is pending.

| Original acceptance obligation (paraphrased) | Primary owner |
|---|---|
| Phase0 architecture reviewed/preserved or explicitly superseded | P1-01 |
| Quiltt Sandbox configured | P1-02 |
| FinGoal enabled and verified for required sandbox use | P1-15 |
| Provider Gateway implemented | P1-03 |
| Provider Profile mapping implemented | P1-04 |
| Bank Connector functional in authorized test environment | P1-05 |
| Personal account scenarios supported | P1-06 |
| Business account scenarios verified with limitations | P1-06 |
| Mixed-use designation | P1-06 |
| Account/workspace access grants | P1-06 |
| Connection state machine | P1-07 |
| Reconnect/disconnect | P1-07 |
| Initial sync | P1-11 |
| Historical backfill | P1-11 |
| Incremental sync | P1-12 |
| Documented webhook signature verification | P1-10 |
| Idempotent webhook processing | P1-10 |
| Durable inbox/outbox and crash recovery | P1-18 |
| Canonical financial transaction model | P1-09 |
| Exact monetary precision/currency integrity | P1-09 |
| Pending→posted reconciliation | P1-13 |
| Corrections and verified removals | P1-13 |
| Duplicate detection | P1-13 |
| Account identity reconciliation | P1-13 |
| Correct balance snapshots | P1-14 |
| Verified FinGoal fields in internal model | P1-15 |
| Versioned category mappings | P1-16 |
| Confirmed user classifications preserved | P1-16 |
| Personal/business allocations | P1-17 |
| Freshness monitoring | P1-19 |
| Analytics Readiness contract | P1-19 |
| Account management UI | P1-20 |
| Transaction browser | P1-20 |
| Revocation prevents unauthorized processing/late commits | P1-21 |
| Protected financial export | P1-21 |
| Verified local/external deletion stages | P1-21 |
| Cross-workspace/limited expense disclosure negatives | P1-17 |
| Provider usage/cost tracking | P1-22 |
| Operational monitoring | P1-22 |
| Required Mock failure scenarios | P1-24 |
| Mandatory financial integration evidence at required levels | P1-25 |
| Provider restrictions/commercial terms recorded | P1-02 |
| Phase2 handoff | P1-26 |

Original Sandbox Ready versus Production Ready gates and all handoff artifacts in§1.32 are retained in P1-26. P0-09's existing unknown provider/commercial items are inputs, not accepted exceptions. The proposal does not remove a mandatory requirement to compensate for unavailable entitlement or data rights.


P1-14 scoped evidence: [balance contract and golden cases](../../architecture/BALANCE_SYNCHRONIZATION.md)
and [verified report](reports/P1-14_REPORT.md). F1-027/F1-028 cover exact amounts,
unknowns and verified account semantics; F1-040 covers qualified provider time,
authorized history/current selection and independent confirmed source provenance.
Actual restricted PostgreSQL/HTTP, replay/concurrency/revocation and migration
checks complement synthetic wire tests. Integrated Phase1/Phase2 acceptance and
new live upstream capability verification remain separate.

## P1-16 implementation evidence

F1-021/022/025: [report](reports/P1-16_REPORT.md), pure taxonomy unit cases and
restricted PostgreSQL category cases cover exact unknown/mapping releases, late
observations, protected confirmations, source revision and Owner conflict repair.
Reconciliation regression additionally protects manual decisions on shadows.
These are internal synthetic checks; no browser/provider capability is inferred.

## Proposed history/synchronization coverage — PLAN-P1-HISTORY-001

These are proposed follow-ups from the [source plan](HISTORY_STORAGE_SYNC_IMPROVEMENT_PLAN.md),
not new task IDs, executed checks or changes to closed acceptance criteria.
Detailed scenarios/readiness remain in HIST sections4–10 of that plan.

| Section | Existing scope / owner steps | Planned verification / decision coverage |
|---|---|---|
| HIST-01 | P1-03/10/12 | Selected-version filter/timezone/page/range/correction/removal evidence and actual chain storage/use rights; unsupported/unknown remains explicit. |
| HIST-02 | P1-12 follow-up; P1-03/10/13 | Exact equivalence to full-reference reconciliation; old corrections/date changes, pending→posted, explicit removals, duplicate/reordered/lost wakeups, changing pages, commit crashes and consent/route races; no inferred deletion. |
| HIST-03 | P1-19/20 | Zero provider calls for local history, outage-tolerant authorized reads, scoped denial and distinct local/source freshness/gaps/job status. |
| HIST-04 | P1-15 follow-up; P1-19/22 | Repeated unchanged history has no new send/effect; bank/canonical/schema/route revisions fence reuse, stale results rejected, bank facts and confirmed classification retained. |
| HIST-05 | P1-21/25 | Actual at-rest/in-transit/key-custody evidence, protected restore/DB-loss and negative tenant/source access; RPO/RTO/infrastructure decisions remain open. |
| HIST-06 | P1-21 | Reviewed retention matrix, scoped ordered erasure/export, partial external failure, queue effects and restore-time revocation/deletion suppression before service. |
| HIST-07 | P1-22; compatible sync follow-ups | All ancillary request/retry/schema/inventory/enrichment/refresh counts; identical1/24-month/10,000-record synthetic before/after baseline; estimate versus invoice and budget/cadence decisions. |

P1-25 must assess adopted changes against real DB/broker and financial/security
obligations, without presenting these planned scenarios as passes. P1-26 performs
independent phase acceptance and carries unresolved rights/privacy/readiness to
Phase2/3. [Integration report](reports/HISTORY_STORAGE_SYNC_PLANNING_REPORT.md).

## P1-17 source evidence

F1-023–026/033: [P1-17 report](reports/P1-17_REPORT.md) and
[attribution/disclosure contract](../../architecture/ATTRIBUTION_DISCLOSURE.md)
bind exact mixed allocations, independent Owner purpose/rejection history, uncertain
transfers and explicit limited grants. Test claims/status are only in the report;
proposed HIST scenarios remain proposals, not executed evidence or new phase gates.
