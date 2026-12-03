# P0-16 — Phase Completion Review

| Field | Value |
|---|---|
| Phase | 0 — Product & Technical Foundation |
| Status | Proposed; implementation not verified |
| Criticality | High |
| Source | [PHASE_00_FOUNDATION.md](../../phases/PHASE_00_FOUNDATION.md), sections 0.15–0.19 |
| Hard dependencies for acceptance | P0-15 |
| Start dependencies | P0-15 |
| Review required | Yes |

Follow the shared [Execution Protocol](../EXECUTION_PROTOCOL.md) and [Report Template](../IMPLEMENTATION_REPORT_TEMPLATE.md). The existing repository may differ from this specification; reconcile before implementing and do not silently weaken invariants.

## 1. Objective

Produce an evidence-based Phase 0 acceptance decision and Phase 1 handoff, not another implementation feature.

## 2. Context and dependency readiness

Read PROJECT_VISION, Phase 0, AGENTS.md (where present), relevant ADRs and accepted dependency reports. Hard dependencies must be verified before acceptance. Start dependencies permit preliminary work only; cross-cutting tasks must return for final integration review. P0-09 sandbox exceptions require explicit approval, not a fictional pass.

## 3. Pre-implementation audit

Review current commit, all P0-01–15 reports and manifest, actual CI results, ADRs, phase criteria, unresolved blockers and approved exceptions. Verify code matches reported evidence and do not assume completed status is proof.

Record base revision, baseline checks, existing implementation, gaps, reuse and proposed deviations before editing code.

## 4. Functional requirements

- Map every Phase 0 Definition of Done item and T-001–T-020 to concrete evidence, including command, exit status, revision and result. Explicitly distinguish implemented passing tests, failures, deferred later-phase tests and unavailable external experiments.
- Re-run clean bootstrap, migration, lint, unit/integration/security/E2E checks and container build as applicable; verify non-bypass DB role and no real financial data or secrets. Check README with clean clone and validate manifest dependencies.
- Review ADR-001–013 status and outstanding material decisions; ensure approved deviations reconciled with Phase 0 and future phase docs. Review security risks and financial invariants; reopen responsible tasks rather than patching unrelated features in review.
- Create Phase 0 completion report and Phase 1 handoff including canonical schema/contracts, provider findings, sandbox restrictions, commercial/legal/security gates, technical debt, test fixtures, known limitations and expected reconciliation before Phase 1.
- Separate synthetic foundation acceptance from production authorization. Any provider experiment exception must have explicit reviewer approval and reopening condition. No claims of production readiness or compliance.

## 5. Technical requirements and architecture constraints

Use the Phase 0 modular monolith and accepted ADRs; prefer existing interfaces and pinned dependencies. All changes must satisfy the task-specific requirements above, shared execution protocol, and existing security and financial invariants. Use explicit types, bounded inputs and deterministic tests. Where names or paths differ, document the mapping rather than duplicating components. Do not introduce production integrations or future-phase features.

## 6. Implementation steps

1. Collect evidence and baseline revision; build criterion/test traceability matrix.
2. Run independent clean environment verification and inspect security/financial invariants.
3. Review all deviations, ADR status and unresolved items; assign blockers to owning tasks.
4. Write phase completion report and handoff; request review; update manifest only to verified status.

## 7. Deliverables

PHASE_00_COMPLETION_REPORT.md, PHASE_01_HANDOFF.md, criterion/test matrix, accepted ADR inventory and unresolved risk register; final manifest review.

## 8. Security requirements

No waiver of critical financial or isolation checks. Protect test artifacts, scan secrets and verify synthetic-only configuration. No production credentials, data or deployments during review.

## 9. Test scenarios

| Test ID | Scenario | Expected result | Evidence status |
|---|---|---|---|
| P0-16-TEST-001 | Reproduce clean startup/migrations | Works from documented instructions | Pending |
| P0-16-TEST-002 | Run mandatory implemented Phase 0 checks | Actual pass/fail results recorded per T-ID | Pending |
| P0-16-TEST-003 | Verify 25 original DoD criteria | Each has evidence or explicit unresolved status | Pending |
| P0-16-TEST-004 | Inspect manifest hard dependencies and reports | No missing/cyclic dependencies or unsupported completion claims | Pending |
| P0-16-TEST-005 | Review provider experiment evidence and exception | No unverified result represented as validated | Pending |
| P0-16-TEST-006 | Review financial and privacy gates | No unresolved critical violations | Pending |

Execute relevant existing regression checks in addition to these cases. Record exact commands and outcomes in the task report. Pending evidence is not a passing test.

## 10. Acceptance criteria

- [ ] All original 25 Phase 0 criteria mapped to reviewable evidence.
- [ ] All mandatory implemented checks pass; deferred cases clearly labeled.
- [ ] All accepted task reports and ADR statuses consistent with reviewed revision.
- [ ] No unresolved critical security/financial defects.
- [ ] Provider limitations and any approved synthetic-only exceptions documented.
- [ ] Phase 1 handoff complete and reviewer acceptance recorded before marking completed.
- [ ] Task report documents actual implementation, evidence, deviations, known limitations and handoff.
- [ ] Reviewer accepts the change against the current repository revision.

## 11. Out of scope

Phase 1 implementation, production readiness certification, automatic merge/deploy, unrelated refactoring.

## 12. Documentation and ADR updates

Phase completion report, Phase 1 handoff, manifest and risk register; reconcile accepted ADRs and phase docs where necessary.

## 13. Completion report and handoff

Create `reports/P0-16_REPORT.md` using the shared template. Record implemented and deferred work, actual test results, migration considerations, security review and unresolved blockers. Do not mark completed until reviewed.

Phase 1 receives current commit, verified contracts, test evidence, outstanding provider/security approvals and reconciliation instructions.

Do not automatically start another task.

## CR-0001 approved amendment — 2026-12-02

Authority: [approved scope](CR-0001_APPROVAL.md) and [ADR-014](../../decisions/ADR-014-tenancy.md). Original requirements/test IDs remain mandatory.

Verify original25 DoD criteria and all applicable WL-01..28, accepted ADR-014/amendment reports, recovery and explicit CR closure, then normal phase closure and Phase1 reconciliation/authorization. No next-phase or production permission from a green graph. WL-28.
