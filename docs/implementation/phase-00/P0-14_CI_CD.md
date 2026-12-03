# P0-14 — CI/CD Pipeline

| Field | Value |
|---|---|
| Phase | 0 — Product & Technical Foundation |
| Status | Proposed; implementation not verified |
| Criticality | High |
| Source | [PHASE_00_FOUNDATION.md](../../phases/PHASE_00_FOUNDATION.md), sections 0.14–0.16 |
| Hard dependencies for acceptance | P0-01, P0-02, P0-03, P0-04, P0-05, P0-06, P0-07, P0-08, P0-10, P0-11, P0-12, P0-13 |
| Start dependencies | P0-01 |
| Review required | Yes |

Follow the shared [Execution Protocol](../EXECUTION_PROTOCOL.md) and [Report Template](../IMPLEMENTATION_REPORT_TEMPLATE.md). The existing repository may differ from this specification; reconcile before implementing and do not silently weaken invariants.

## 1. Objective

Build repeatable required checks for every change; start CI early and expand coverage as modules arrive.

## 2. Context and dependency readiness

Read PROJECT_VISION, Phase 0, AGENTS.md (where present), relevant ADRs and accepted dependency reports. Hard dependencies must be verified before acceptance. Start dependencies permit preliminary work only; cross-cutting tasks must return for final integration review. P0-09 sandbox exceptions require explicit approval, not a fictional pass.

## 3. Pre-implementation audit

Inspect existing GitHub workflows, repository permissions, branch policy, lockfiles, test targets and available runners. Do not modify branch protection or remote settings without authorization. Identify baseline checks and missing test suites.

Record base revision, baseline checks, existing implementation, gaps, reuse and proposed deviations before editing code.

## 4. Functional requirements

- Create workflows for Python lint/format/typecheck/pytest; TypeScript lint/typecheck/Vitest/build; PostgreSQL migration and integration/security/financial invariant tests using actual runtime role; Playwright smoke where available.
- Add secret scan (Gitleaks or accepted equivalent), dependency audits, container scan and Docker builds. Use pinned compatible dependencies/actions, minimal workflow permissions, bounded runtime and safe caching. Separate trusted deployment from untrusted PR checks; no production or provider secrets in CI.
- Define required check names and branch protection configuration instructions; if unable to configure remotely, report blocker instead of claiming it enabled. Avoid path filters that allow critical checks to be bypassed.
- At early stage use clearly documented partial workflow; final acceptance includes implemented Phase 0 mandatory suites. P0-15 adds integrated smoke/e2e checks to established pipeline; P0-16 verifies final CI results. Do not silently skip critical failing tests.

## 5. Technical requirements and architecture constraints

Use the Phase 0 modular monolith and accepted ADRs; prefer existing interfaces and pinned dependencies. All changes must satisfy the task-specific requirements above, shared execution protocol, and existing security and financial invariants. Use explicit types, bounded inputs and deterministic tests. Where names or paths differ, document the mapping rather than duplicating components. Do not introduce production integrations or future-phase features.

## 6. Implementation steps

1. Create initial workflow and local command parity after P0-01.
2. Add service containers, migrations and test jobs as components land.
3. Add scanners and image builds; document thresholds, finding triage and permitted exceptions.
4. Run final workflow on reviewed revision if authorized; record actual CI results and required check configuration evidence.

## 7. Deliverables

CI/security/build workflows, local check commands, scanner policies, required-check names, branch protection instructions and run evidence.

## 8. Security requirements

Least-privilege workflow tokens; do not run untrusted PR code with secrets or use production credentials. Avoid secret exposure via artifacts/logs. Pin action revisions to reviewed immutable refs where practical.

## 9. Test scenarios

| Test ID | Scenario | Expected result | Evidence status |
|---|---|---|---|
| P0-14-TEST-001 | Run local lint/typecheck/test/build equivalents | Expected checks execute with locked versions | Pending |
| P0-14-TEST-002 | Run migrations in fresh CI DB | Schema initialized; runtime role tests execute | Pending |
| P0-14-TEST-003 | Introduce temporary failing invariant test in isolated branch | Required check fails | Pending |
| P0-14-TEST-004 | Exercise secret scanner with safe synthetic test fixture | Detection behavior verified without leaking secrets | Pending |
| P0-14-TEST-005 | Run build workflow (T-017) | Successful build or actual failure recorded | Pending |
| P0-14-TEST-006 | Inspect workflow permissions and protected branch settings | Least privilege; remote settings verified or explicitly blocked | Pending |

Execute relevant existing regression checks in addition to these cases. Record exact commands and outcomes in the task report. Pending evidence is not a passing test.

## 10. Acceptance criteria

- [ ] Mandatory check workflows cover all implemented components.
- [ ] Financial/security tests run without silent skips.
- [ ] Build and scan results recorded; unresolved critical findings block acceptance.
- [ ] Remote branch protection verified if authorized, otherwise gap documented for review.
- [ ] No provider or production credentials needed for CI.
- [ ] Task report documents actual implementation, evidence, deviations, known limitations and handoff.
- [ ] Reviewer accepts the change against the current repository revision.

## 11. Out of scope

Production deployment pipeline, paid runners/services without approval, replacing existing branch policy without review.

## 12. Documentation and ADR updates

CI documentation, CONTRIBUTING.md, README check commands, security scan triage policy.

## 13. Completion report and handoff

Create `reports/P0-14_REPORT.md` using the shared template. Record implemented and deferred work, actual test results, migration considerations, security review and unresolved blockers. Do not mark completed until reviewed.

P0-15/16 receive CI check matrix, local parity commands, build evidence and remote configuration gaps.

Do not automatically start another task.

## CR-0001 approved amendment — 2026-12-02

Authority: [approved scope](CR-0001_APPROVAL.md) and [ADR-014](../../decisions/ADR-014-tenancy.md). Original requirements/test IDs remain mandatory.

Create actual pinned least-privilege CI with runtime-role PostgreSQL tenant negatives, fresh/legacy migration/recovery, cache/UI/worker regressions and original mandatory checks. No early final-acceptance backedge to P0-07, no secrets or critical path-filter bypass. WL-26.
