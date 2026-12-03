# P0-12 — Background Workers

| Field | Value |
|---|---|
| Phase | 0 — Product & Technical Foundation |
| Status | Proposed; implementation not verified |
| Criticality | High |
| Source | [PHASE_00_FOUNDATION.md](../../phases/PHASE_00_FOUNDATION.md), sections 0.5, 0.12, 0.14 |
| Hard dependencies for acceptance | P0-02, P0-03, P0-07 |
| Start dependencies | P0-02, P0-03, P0-07 |
| Review required | Yes |

Follow the shared [Execution Protocol](../EXECUTION_PROTOCOL.md) and [Report Template](../IMPLEMENTATION_REPORT_TEMPLATE.md). The existing repository may differ from this specification; reconcile before implementing and do not silently weaken invariants.

## 1. Objective

Implement a reliable synthetic background task foundation with bounded retries and durable idempotency.

## 2. Context and dependency readiness

Read PROJECT_VISION, Phase 0, AGENTS.md (where present), relevant ADRs and accepted dependency reports. Hard dependencies must be verified before acceptance. Start dependencies permit preliminary work only; cross-cutting tasks must return for final integration review. P0-09 sandbox exceptions require explicit approval, not a fictional pass.

## 3. Pre-implementation audit

Inspect broker, DB transaction lifecycle, worker package and configuration. Confirm chosen Celery transport semantics; coordinate eventual authorization/consent integration with P0-11 without introducing a circular hard dependency.

Record base revision, baseline checks, existing implementation, gaps, reuse and proposed deviations before editing code.

## 4. Functional requirements

- Configure Celery with RabbitMQ broker and explicit queue routing, bounded task timeouts, backoff/jitter and retry classification; Redis only for cache or result use if justified. Use safe JSON serialization and reject unsafe task payloads.
- Implement sample synthetic task with durable idempotency key and atomic effect + completion record. Design for at-least-once delivery and crash after commit before acknowledgement. Never assume exactly-once message delivery.
- Define task envelope with operation ID, correlation ID, scope reference and version; no raw transaction data or credentials in messages. Worker uses its own DB session, least-privilege service identity and scoped authorization contract. P0-11 finalizes financial consent enforcement before integration demo.
- Document retryable versus terminal errors, queue health, stuck-task recovery and dead-letter/failed-task handling. Verify worker restart and duplicate delivery. No production provider jobs yet.

## 5. Technical requirements and architecture constraints

Use the Phase 0 modular monolith and accepted ADRs; prefer existing interfaces and pinned dependencies. All changes must satisfy the task-specific requirements above, shared execution protocol, and existing security and financial invariants. Use explicit types, bounded inputs and deterministic tests. Where names or paths differ, document the mapping rather than duplicating components. Do not introduce production integrations or future-phase features.

## 6. Implementation steps

1. Configure worker container/app and broker routing; implement task lifecycle and safe serialization.
2. Create sample durable idempotent task and migration if required; coordinate migration order.
3. Add retries, timeouts, failure metadata and recovery instructions.
4. Run duplicate delivery and worker failure tests; document P0-11 security integration seam.

## 7. Deliverables

Celery worker, queue config, sample task, idempotency persistence, retry policy, worker tests and runbook.

## 8. Security requirements

Use private broker, scoped credentials, no pickle, no secrets or bank payloads in messages/results. Deny unrecognized task scope and do not enable financial processing before authorization/consent checks are integrated.

## 9. Test scenarios

| Test ID | Scenario | Expected result | Evidence status |
|---|---|---|---|
| P0-12-TEST-001 | Run sample task | Durable expected synthetic effect | Pending |
| P0-12-TEST-002 | Deliver same idempotency key twice (T-015) | Exactly one business effect | Pending |
| P0-12-TEST-003 | Simulate crash after commit before acknowledgement | Redelivery does not duplicate effect | Pending |
| P0-12-TEST-004 | Simulate transient and permanent failure | Bounded retries only for transient errors | Pending |
| P0-12-TEST-005 | Restart worker with queued task | Recoverable processing; no lost committed effect | Pending |
| P0-12-TEST-006 | Submit invalid task payload | Rejected without side effect | Pending |

Execute relevant existing regression checks in addition to these cases. Record exact commands and outcomes in the task report. Pending evidence is not a passing test.

## 10. Acceptance criteria

- [ ] Worker and broker run in Compose.
- [ ] Idempotent demonstration task passes duplicate/restart tests.
- [ ] Retry/error behavior documented and tested.
- [ ] No sensitive task payloads; scoped task contract documented.
- [ ] P0-11 consent integration required before financial jobs are enabled.
- [ ] Task report documents actual implementation, evidence, deviations, known limitations and handoff.
- [ ] Reviewer accepts the change against the current repository revision.

## 11. Out of scope

Bank synchronization workers, distributed workflow engine, production SQS deployment, recurring ML jobs.

## 12. Documentation and ADR updates

ADR-012; worker configuration, retries and recovery runbook.

## 13. Completion report and handoff

Create `reports/P0-12_REPORT.md` using the shared template. Record implemented and deferred work, actual test results, migration considerations, security review and unresolved blockers. Do not mark completed until reviewed.

P0-13 receives correlation and task metrics; P0-11 receives authorization/consent hook; P0-15 receives demonstration task.

Do not automatically start another task.

## CR-0001 approved amendment — 2026-12-02

Authority: [approved scope](CR-0001_APPROVAL.md) and [ADR-014](../../decisions/ADR-014-tenancy.md). Original requirements/test IDs remain mandatory.

Require accepted P0-07 tenant contract before implementation: append P0-07 to hard/start P0-02,P0-03. Service principals verify tenant/purpose/source scope; namespace idempotency/locks/retries, clear context and recheck revocation before commit. No end-user impersonation or raw financial payloads. WL-24.
