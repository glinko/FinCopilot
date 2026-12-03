# P0-01 — Repository Initialization

| Field | Value |
|---|---|
| Phase | 0 — Product & Technical Foundation |
| Status | Proposed; implementation not verified |
| Criticality | Medium |
| Source | [PHASE_00_FOUNDATION.md](../../phases/PHASE_00_FOUNDATION.md), sections 0.5–0.6, 0.14–0.16 |
| Hard dependencies for acceptance | None |
| Start dependencies | None |
| Review required | Yes |

Follow the shared [Execution Protocol](../EXECUTION_PROTOCOL.md) and [Report Template](../IMPLEMENTATION_REPORT_TEMPLATE.md). The existing repository may differ from this specification; reconcile before implementing and do not silently weaken invariants.

## 1. Objective

Create a maintainable monorepo and durable documentation conventions without overwriting existing project work.

## 2. Context and dependency readiness

Read PROJECT_VISION, Phase 0, AGENTS.md (where present), relevant ADRs and accepted dependency reports. Hard dependencies must be verified before acceptance. Start dependencies permit preliminary work only; cross-cutting tasks must return for final integration review. P0-09 sandbox exceptions require explicit approval, not a fictional pass.

## 3. Pre-implementation audit

Inspect Git history, existing files, phase documents, AGENTS.md hierarchy, licensing and any existing tooling. If a repository already exists, preserve it; do not reinitialize or replace accepted files.

Record base revision, baseline checks, existing implementation, gaps, reuse and proposed deviations before editing code.

## 4. Functional requirements

- Create or reconcile apps/web, apps/api, packages/api-client, packages/ui, packages/financial-domain, workers, infrastructure, scripts, tests and docs directories. Avoid empty speculative implementations.
- Create README with product scope, setup status, task order and links; AGENTS.md with financial invariants, security rules, commands, migration rules and task protocol; SECURITY.md with reporting route and CONTRIBUTING.md with review workflow.
- Add .gitignore, .env.example with placeholders only, editor/formatting conventions, Makefile skeleton and ADR template. Establish uv/pnpm workspace conventions and lockfile ownership; pin versions only when compatible tooling is installed.
- Keep PROJECT_VISION and phase documents intact; locate implementation docs under docs/implementation. No new license or public repository visibility without owner decision.

## 5. Technical requirements and architecture constraints

Use the Phase 0 modular monolith and accepted ADRs; prefer existing interfaces and pinned dependencies. All changes must satisfy the task-specific requirements above, shared execution protocol, and existing security and financial invariants. Use explicit types, bounded inputs and deterministic tests. Where names or paths differ, document the mapping rather than duplicating components. Do not introduce production integrations or future-phase features.

## 6. Implementation steps

1. Inventory existing tree and conventions; reconcile rather than recreate.
2. Lay out missing directories and root docs; create ADR template with status, context, alternatives, decision, consequences, reconsideration.
3. Set up workspace/package conventions and initial commands; distinguish unavailable commands from working ones.
4. Check clean diff, links, ignored files and secret scan; document bootstrap handoff.

## 7. Deliverables

Repository structure and root docs; safe example configuration; ADR template; initial development conventions and task tracker links.

## 8. Security requirements

Ignore local env, credentials, dumps, token caches and generated private artifacts. Never commit sample secrets beyond clearly fake placeholders. Preserve user changes and do not push or change repo visibility.

## 9. Test scenarios

| Test ID | Scenario | Expected result | Evidence status |
|---|---|---|---|
| P0-01-TEST-001 | Fresh clone or clean checkout has readable setup instructions | All required documents and paths resolve; unavailable commands explicitly labeled | Pending |
| P0-01-TEST-002 | Place a synthetic .env file in working tree | Git ignores it; .env.example remains trackable | Pending |
| P0-01-TEST-003 | Scan tracked files for test secret pattern | No unintended credentials; scanner behavior recorded | Pending |
| P0-01-TEST-004 | Check existing project docs against baseline | No unapproved replacement or loss | Pending |

Execute relevant existing regression checks in addition to these cases. Record exact commands and outcomes in the task report. Pending evidence is not a passing test.

## 10. Acceptance criteria

- [ ] Root documents and intended monorepo structure present.
- [ ] Financial and privacy invariants explicitly included in AGENTS.md.
- [ ] Example env contains no working credentials and local secrets are ignored.
- [ ] ADR template and task/review conventions available.
- [ ] README accurately states current functionality and commands.
- [ ] Task report documents actual implementation, evidence, deviations, known limitations and handoff.
- [ ] Reviewer accepts the change against the current repository revision.

## 11. Out of scope

Implementing application features, changing license/visibility, production deployment, creating remote resources.

## 12. Documentation and ADR updates

README, AGENTS.md, SECURITY.md, CONTRIBUTING.md; ADR template; initial ADR-001 proposed.

## 13. Completion report and handoff

Create `reports/P0-01_REPORT.md` using the shared template. Record implemented and deferred work, actual test results, migration considerations, security review and unresolved blockers. Do not mark completed until reviewed.

P0-02/03/04/09/11/14 receive directory layout, tool conventions, documentation paths and known gaps.

Do not automatically start another task.

## CR-0001 approved amendment — 2026-12-02

Authority: [approved scope](CR-0001_APPROVAL.md) and [ADR-014](../../decisions/ADR-014-tenancy.md). Original requirements/test IDs remain mandatory.

Keep accepted repository/tooling and historical evidence. Maintain the persistent CR gate and authoritative documentation links; no implementation reopening.
