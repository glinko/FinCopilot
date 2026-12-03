# P0-11 — Security Foundation

| Field | Value |
|---|---|
| Phase | 0 — Product & Technical Foundation |
| Status | Proposed; implementation not verified |
| Criticality | Critical |
| Source | [PHASE_00_FOUNDATION.md](../../phases/PHASE_00_FOUNDATION.md), sections 0.3–0.4, 0.11, 0.12, 0.13 |
| Hard dependencies for acceptance | P0-01, P0-02, P0-05, P0-06, P0-07, P0-08, P0-12, P0-13 |
| Start dependencies | P0-01 |
| Review required | Yes |

Follow the shared [Execution Protocol](../EXECUTION_PROTOCOL.md) and [Report Template](../IMPLEMENTATION_REPORT_TEMPLATE.md). The existing repository may differ from this specification; reconcile before implementing and do not silently weaken invariants.

## 1. Objective

Establish and verify security/privacy controls throughout Phase 0; implement consent and audit boundaries.

## 2. Context and dependency readiness

Read PROJECT_VISION, Phase 0, AGENTS.md (where present), relevant ADRs and accepted dependency reports. Hard dependencies must be verified before acceptance. Start dependencies permit preliminary work only; cross-cutting tasks must return for final integration review. P0-09 sandbox exceptions require explicit approval, not a fictional pass.

## 3. Pre-implementation audit

Start threat model immediately after P0-01. Revisit after identity, workspace/domain, mock provider, worker and observability implementations exist. Check data inventory, data flow, DB role grants, policy enforcement, cache and task paths. Record unresolved threats.

Record base revision, baseline checks, existing implementation, gaps, reuse and proposed deviations before editing code.

## 4. Functional requirements

- Create THREAT_MODEL, DATA_CLASSIFICATION, ACCESS_CONTROL, DATA_RETENTION, CONSENT_MODEL, INCIDENT_RESPONSE and COMPLIANCE_CHECKLIST documents. Identify trust boundaries and data lifecycle, including backups and future AI use; no compliance certification.
- Implement consent model with grantor, version, scope, purpose, timestamps and revocation; differentiate identity, workspace role, data access and processing purposes. Implement authorized list/revoke API and basic privacy UI integration seam. Revocation commits atomically with access denial and cache/job invalidation where applicable; re-check active consent before protected access or writes. Design concurrency guard so in-flight jobs cannot commit newly unauthorized data after revocation.
- Implement sanitized audit events for material access/control changes; include actor, action, target reference, outcome and timestamp without financial payload. Access audit records narrowly and document retention.
- Review RLS for non-bypass runtime roles, parameterized SQL, session/CSRF/CORS, least privilege, scoped secrets, backup and incident response plans. Test object/list/aggregate access, cache and worker paths. No bank passwords, full numbers, CVV, SSN, unnecessary EIN, raw payloads or financial logs.
- Record future controls: webhook signature/replay, provider revocation/deletion/export, approved AI processing, production encryption/key management. External legal and contractual review before live data; no claim of compliance based on docs alone.

## 5. Technical requirements and architecture constraints

Use the Phase 0 modular monolith and accepted ADRs; prefer existing interfaces and pinned dependencies. All changes must satisfy the task-specific requirements above, shared execution protocol, and existing security and financial invariants. Use explicit types, bounded inputs and deterministic tests. Where names or paths differ, document the mapping rather than duplicating components. Do not introduce production integrations or future-phase features.

## 6. Implementation steps

1. Start data inventory, threat model and policy matrix; issue cross-cutting requirements to other tasks.
2. Implement consent schema, service and audit events with migration coordination; integrate centralized auth.
3. Add revocation/cache/job guard and privacy API/UI seam; review secret and logging controls.
4. Execute negative access and race tests after dependent tasks mature; update risk register and security docs.

## 7. Deliverables

Security document set, consent and audit models/migrations, authorized API, revocation guards, security regression suite and risk register.

## 8. Security requirements

Fail closed for unknown permission and scope. No broad admin bypass in runtime. Review allocation-based leaks, indirect IDs, cache keys, OIDC claim validation, pooled connections, worker context and audit redaction. Production data prohibited.

## 9. Test scenarios

| Test ID | Scenario | Expected result | Evidence status |
|---|---|---|---|
| P0-11-TEST-001 | Revoke active scoped consent (T-013) | New access blocked for that scope; unrelated grants unchanged | Pending |
| P0-11-TEST-002 | Read after revocation (T-020) | Denied, including stale cached view | Pending |
| P0-11-TEST-003 | Revoke during synthetic worker write | No unauthorized post-revocation commit | Pending |
| P0-11-TEST-004 | User B guesses User A object IDs (T-005, T-006) | No rows, metadata or aggregate leakage | Pending |
| P0-11-TEST-005 | Business attribution without explicit grant | No access to personal source transaction | Pending |
| P0-11-TEST-006 | Force exceptions with fake token/amount (T-016) | No sensitive payload in logs | Pending |
| P0-11-TEST-007 | Inspect DB runtime grants and pooled context | No superuser/BYPASSRLS, no cross-principal leaks | Pending |

Execute relevant existing regression checks in addition to these cases. Record exact commands and outcomes in the task report. Pending evidence is not a passing test.

## 10. Acceptance criteria

- [ ] Required security docs and threat/risk register present.
- [ ] Consent revocation enforced in relevant API, cache and job paths.
- [ ] Audit records sanitized and scoped.
- [ ] Negative authorization and revocation race tests pass.
- [ ] Secrets and real financial data absent; production/legal requirements explicitly outstanding.
- [ ] No unresolved critical security or financial isolation defect.
- [ ] Task report documents actual implementation, evidence, deviations, known limitations and handoff.
- [ ] Reviewer accepts the change against the current repository revision.

## 11. Out of scope

Live provider deletion, full Privacy Center export, real customer onboarding, formal compliance certification or external audit.

## 12. Documentation and ADR updates

ADR-008/009/010/011; required docs/security files; security test guide.

## 13. Completion report and handoff

Create `reports/P0-11_REPORT.md` using the shared template. Record implemented and deferred work, actual test results, migration considerations, security review and unresolved blockers. Do not mark completed until reviewed.

P0-15/16 receive validated access/consent controls; Phase 1 receives privacy and production gates.

Do not automatically start another task.

## CR-0001 approved amendment — 2026-12-02

Authority: [approved scope](CR-0001_APPROVAL.md) and [ADR-014](../../decisions/ADR-014-tenancy.md). Original requirements/test IDs remain mandatory.

Extend threat/data/access/consent/retention/audit/support/offboarding controls to tenant roots and lifecycle/revocation races. Tenant membership, workspace permission and consent remain independent. Final original dependencies unchanged; preliminary bounded review is not final acceptance or a cyclic P0-07 prerequisite. WL-05/09/26 and original security invariants.
