# P0-13 — Observability

| Field | Value |
|---|---|
| Phase | 0 — Product & Technical Foundation |
| Status | Proposed; implementation not verified |
| Criticality | Medium |
| Source | [PHASE_00_FOUNDATION.md](../../phases/PHASE_00_FOUNDATION.md), sections 0.11, 0.13–0.14 |
| Hard dependencies for acceptance | P0-03, P0-12 |
| Start dependencies | P0-03, P0-12 |
| Review required | Yes |

Follow the shared [Execution Protocol](../EXECUTION_PROTOCOL.md) and [Report Template](../IMPLEMENTATION_REPORT_TEMPLATE.md). The existing repository may differ from this specification; reconcile before implementing and do not silently weaken invariants.

## 1. Objective

Provide actionable technical monitoring without exposing financial or identity data.

## 2. Context and dependency readiness

Read PROJECT_VISION, Phase 0, AGENTS.md (where present), relevant ADRs and accepted dependency reports. Hard dependencies must be verified before acceptance. Start dependencies permit preliminary work only; cross-cutting tasks must return for final integration review. P0-09 sandbox exceptions require explicit approval, not a fictional pass.

## 3. Pre-implementation audit

Review existing API and worker logging, health checks, exception paths, tracing exporters, metrics and external telemetry settings. Determine approved local monitoring endpoints and redaction strategy.

Record base revision, baseline checks, existing implementation, gaps, reuse and proposed deviations before editing code.

## 4. Functional requirements

- Implement structured allowlisted logs with timestamp, service, severity, request/correlation ID, operation and sanitized error code. Propagate correlation across API and worker. No request/response bodies, bank facts, credentials, tokens or sensitive identity data.
- Expose bounded-cardinality counters and latency histograms for requests, errors, task execution and health; no user/account/merchant identifiers as labels. Use OpenTelemetry instrumentation or compatible approved local setup; disable payload capture and unapproved external export.
- Provide local Prometheus/Grafana configuration or documented compatible metric collection with basic service/worker health and latency dashboards. Keep monitoring endpoints private and avoid production telemetry setup.
- Test redaction in normal and failure paths, including third-party exception messages; document alerts for service readiness, worker backlog and recurring failures as development targets, not contractual SLAs.

## 5. Technical requirements and architecture constraints

Use the Phase 0 modular monolith and accepted ADRs; prefer existing interfaces and pinned dependencies. All changes must satisfy the task-specific requirements above, shared execution protocol, and existing security and financial invariants. Use explicit types, bounded inputs and deterministic tests. Where names or paths differ, document the mapping rather than duplicating components. Do not introduce production integrations or future-phase features.

## 6. Implementation steps

1. Define telemetry field allowlist and redaction tests before enabling instrumentation.
2. Add structured API/worker logging and correlation propagation.
3. Add metrics and local dashboard/config; wire health and worker failure signals.
4. Inject fake secrets and financial fields into exception paths; inspect logs/traces/labels and fix leakage.

## 7. Deliverables

Logging/tracing/metrics modules, local monitoring config, dashboard or reproducible dashboard definition, redaction tests and runbook.

## 8. Security requirements

No sensitive telemetry or high-cardinality personal identifiers. Disable automatic body/header capture; protect metrics and dashboards. Avoid unapproved SaaS telemetry destinations.

## 9. Test scenarios

| Test ID | Scenario | Expected result | Evidence status |
|---|---|---|---|
| P0-13-TEST-001 | Send request and queue sample task | Correlation trace can be followed without personal data | Pending |
| P0-13-TEST-002 | Trigger error containing synthetic secret and transaction fields (T-016) | Values absent from logs/traces/metrics | Pending |
| P0-13-TEST-003 | Stop dependency or worker | Readiness/health signals reflect failure | Pending |
| P0-13-TEST-004 | Generate multiple synthetic users | Metric label set remains bounded | Pending |
| P0-13-TEST-005 | Inspect monitoring endpoints | Not exposed to public network | Pending |

Execute relevant existing regression checks in addition to these cases. Record exact commands and outcomes in the task report. Pending evidence is not a passing test.

## 10. Acceptance criteria

- [ ] Structured sanitized logging and correlation work across API/worker.
- [ ] Metrics and local monitoring view available.
- [ ] Redaction regression tests pass.
- [ ] No sensitive labels, external telemetry or public monitoring endpoints.
- [ ] Task report documents actual implementation, evidence, deviations, known limitations and handoff.
- [ ] Reviewer accepts the change against the current repository revision.

## 11. Out of scope

Production SLA enforcement, financial dashboards, external APM rollout, bank provider monitoring.

## 12. Documentation and ADR updates

Observability runbook, telemetry allowlist, update threat model with P0-11.

## 13. Completion report and handoff

Create `reports/P0-13_REPORT.md` using the shared template. Record implemented and deferred work, actual test results, migration considerations, security review and unresolved blockers. Do not mark completed until reviewed.

P0-11/15/16 receive telemetry evidence and health monitoring; Phase 1 can extend provider metrics.

Do not automatically start another task.

## CR-0001 approved amendment — 2026-12-02

Authority: [approved scope](CR-0001_APPROVAL.md) and [ADR-014](../../decisions/ADR-014-tenancy.md). Original requirements/test IDs remain mandatory.

Scope audit/log access and correlation metadata, redact all financial/identity/secrets, bound metric cardinality and prevent tenant/customer labels. Future usage metering is not a financial-data permission. Preserve P0-03/P0-12 dependencies. WL-25.
