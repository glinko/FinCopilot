# CR-0001 — Mandatory Phase 0 reconciliation at P0-07

**Status:** Proposed change workflow. Use the live repository and existing shared protocols. This is not a new phase or permission to implement multiple tasks in one invocation.

## 1. Entry and freeze

On the maintainer's request to reconcile CR-0001, perform an audit and write a candidate plan only. Verify actual branch, HEAD, working tree, worktrees, active agent claims, roadmap, phase manifest, accepted reports and ADRs. Report the actual P0-07 state; the reported checkpoint is not evidence that P0-01–06 are accepted. Preserve all uncommitted changes. No reset, clean, force-push, database reset, deployment or secret retrieval. Stop conflicting work safely; never take over a live agent's work. Record an active change gate in AGENTS and the coordination record (see entry instructions); if an agent cannot safely edit shared files, report the blocker for maintainer integration.

Pause P0-07 promotion and dispatch of affected dependents until the reconciliation and required remediation are accepted. Existing `review` is not acceptance. Do not treat all earlier tasks as automatically reopened. Preserve independent work and its historical evidence. If a new request is unrelated, use existing authorization and scheduler rules.

## 2. Evidence-first audit (no implementation)

Read the change request, architecture, strategy, proposed ADR, task amendments, roadmap impact, current instructions and every relevant task report/spec. Inspect actual source, schema, migration heads, DB roles and policies, identity mapping, middleware, routes, frontend state/cache, worker context, configuration, tests, infrastructure runbooks and CI. Do not assume names or tech stack unchanged. Inspect only authorized synthetic/test environments. Record exact test commands and results for a safe baseline; if unavailable, record not run and why. Do not claim all earlier tasks pass from a manifest flag.

For each P0-01 through P0-16, classify actual impact: `unaffected`, `compatible_reuse`, `documentation_only`, `amend_pending`, `needs_remediation`, `needs_revalidation`, or `blocked`. Categories are report labels, not manifest statuses. Record relevant paths, accepted evidence, gap, regression surface, minimum repair, migration needs, recommended owner and dependent tasks. Distinguish new requirement from pre-existing defect. Verify both direct and transitive dependencies. No blanket rewrite.

## 3. Reconciliation report and decision gate

Create `docs/implementation/phase-00/reports/CR-0001_RECONCILIATION.md` using the supplied template (or approved equivalent), plus an impact assessment for each task and phase. Propose an ADR, data migration strategy, exact dependency/status changes, updated acceptance conditions, risk register and work sequence. Show expected effort as a range only after audit, with assumptions. Identify any live data, provider contracts, scope or security blockers. Do not declare a proposal approved. Stop and request explicit maintainer approval of the revision-bound plan; do not proceed directly to code.

## 4. Integrate approved requirements and task graph

After approval, update the actual PROJECT_VISION, Phase 0 specification (especially §§0.3, 0.4, 0.7, 0.8, 0.9–0.11, 0.13, 0.15–0.18), accepted ADRs, affected task specs, README, phase planning and security documents. Follow DOCUMENTATION_LIFECYCLE. Update later phases in accordance with WHITE_LABEL_ROADMAP_IMPACT; draft proposals where scope approval is outstanding. Preserve existing approved requirements, tests and IDs. Add new tenant requirements/test IDs; do not replace previous financial tests. Record the revision and approvals in reports. Merge into the current files, never substitute a pre-development manifest or earlier snapshot.

Keep the existing manifest schema/status vocabulary. For genuinely invalidated acceptance, propose and, when authorized, transition `completed` to `reopened`, retaining original report and acceptance evidence in Git/history and in linked amendment sections. `review` with stale evidence needs correction and new review per protocol; `in_progress` P0-07 may be parked as `blocked` if prerequisites cannot be met, with recovery checkpoint. Pending tasks keep their original status unless new evidence requires a transition. Document any changed `dependencies` and `start_dependencies`; validate all IDs, file paths, cycles and completion gates. Do not manufacture approval or downgrade accepted tasks merely because downstream requirements changed.

Prefer reopening or amending existing IDs for small coherent changes. If a separate remediation task is necessary, propose a unique unused ID, dependencies, scope, test cases, reviewer and report path; update manifest only after approval and validate selectors can handle the ID. Avoid cycles: prerequisite repair must not depend on P0-07 completion; follow-on validation of integrated P0-07 may be a downstream review requirement rather than a backwards dependency. Never mark preliminary-only work complete. Record blocked dependent dispatch while revalidation is outstanding; historical acceptance remains evidence for its original scope, not the revised scope.

## 5. Recommended order (adapt to evidence)

```mermaid
flowchart TD
    A[Read-only audit and baseline] --> B[Maintainer-approved plan and ADR]
    B --> C[Amend specs and manifest safely]
    C --> D[Targeted backend / identity / workspace remediation as needed]
    C --> E[Targeted frontend / infra / CI adjustments as needed]
    D --> F[Independent acceptance of affected prerequisites]
    E --> F
    F --> G[Resume P0-07 using accepted tenant contract]
    G --> H[Financial, migration and tenant regression tests]
    H --> I[Independent P0-07 review]
    I --> J[Close gate and resume normal eligible tasks]
```

Order P0-03, P0-05, P0-06 changes according to actual dependencies (P0-04 before P0-05 if required). Shared schema/migration changes must be coordinated and serialized. For tasks whose final acceptance depends on P0-07 or later work (e.g. P0-11/14), complete only separately authorized early checks or amended scope before P0-07, not full acceptance; do not make them new hard prerequisites to P0-07. Each authorized remediation uses the normal single-task implementation, test, report, stop-at-review protocol. Cross-task changes are not authorized just because they appear in a diagram.

## 6. Migration and rollback checklist

- Discover current migration graph, existing data classification, deployment topology and authorized DB access. Stop if real/unknown customer data is present or backups/test isolation unavailable.
- Produce a schema diff and ownership mapping including ambiguous cases. Use actual existing IDs and verified permissions; do not assume a tenant from an email or company name. Obtain approval before changing persisted state.
- Create a recoverable approved synthetic backup and test restore, record baseline row counts and per-currency totals. Use a disposable representative legacy DB for upgrade rehearsal and a clean DB for fresh migration.
- Add compatible schema, backfill verified tenant ownership/memberships, validate compound FKs and uniqueness, enforce NOT NULL and RLS, then remove any obsolete transition paths only when safe. Applied migration history is immutable; no destructive reset or unsafe fallback. Coordinate app-version transition so no unscoped old code serves protected rows.
- Compare counts, stable IDs, financial totals, source revisions, allocation integrity and access matrix. Exercise failure and retry; validate recovery plan (forward repair or approved restore), including rollback limitations.
- Run the original task suites and new tenant tests with real runtime roles. Report failures and blockers honestly. No production deployment, provider usage or public DNS change by this instruction.

## 7. Acceptance and gate closure

Before P0-07 review: approved reconciled ADR and requirements, accepted prerequisite remediation, implemented tenant-aware domain, all mandatory applicable tests pass, no cross-tenant access in required test suite, documented migration and recovery evidence, no unresolved critical gaps, updated reports/manifest and downstream proposals. Independently review P0-07 against current revision; the implementing agent cannot mark it completed. When accepted, maintainer or authorized independent reviewer records gate closure evidence and permits normal dispatch. Until then `Continue development.` must select only approved eligible remediation / P0-07 when safe or report blocked. Do not silently skip to P0-08 or later phases. Do not require future white-label product functionality to close the foundational gate.
