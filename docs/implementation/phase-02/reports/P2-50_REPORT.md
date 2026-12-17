# P2-50 — Dashboard catalog and personal navigation

**Maintainer accepted on 2026-12-17** for the isolated scope.

**Completed, implementer_verified** under the [step policy](../../STEP_ACCEPTANCE_POLICY.md) at 994736db on codex/p250-dashboard-presets in p225-plaid, 2026-12-17.
Maintainer accepted P2-37/49 at 80b67760 (recorded b3cddd37) and assigned
P2-50 in parallel with a separate CI investigation (7b3aa8f1). Initial
evidence and the release gap are in [P2-49](P2-49_REPORT.md). The failing
hosted run targeted aa73afd1, before this step. No phase acceptance, deployment,
direct Plaid or load testing. The rolling plan remains provisional pending
confirmation of the mandatory denominator. No Phase 3 or 4 contract change.

## Reconciliation and criteria

Reuse ADR-014/025/026, the P2-49 entitlement and management restore boundary,
P2-15 staff eligibility, P2-26 global preference and P2-27 shared presentation.
The private catalog, revision journal and personal navigation were missing.
The typed UI and routes use generated contracts. All 149 existing OpenAPI
paths and 289 existing schema definitions are semantically unchanged. Two
paths and nine definitions added. See [runbook](../../../operations/DASHBOARD_PRESETS.md).

- TA-12, TAD-06-AC1–AC3. Catalog v1 bounds three widget keys, named and
  custom layouts, density and visibility in the API, SQL and client. Only a
  verified current own-tenant administrator may edit. Preview is synthetic,
  expires in five minutes and writes nothing. Only the original author with
  the same membership can publish the saved draft. Tests cover concurrent
  changes, retry receipts, stale generation, invalid input and history.
- TA-13, TR-22, R2-PRESET-01, USR-17-AC1–AC3. Today reorders existing
  components without copying calculations or storing mode in the organization.
  Global preference, existing/new user defaults and financial authorization
  remain independent. Tests check exact money, stale revisions, disabled
  analytics, hidden sections, active filters and fallback after regrant.
- TA-18. p250_0066 adds private RLS tables and constrained functions. Restore
  chains the existing management quarantine and rotates the generation.
  The renderer discards stale work on scope changes. No new queue or public
  cache. Forward repair or protected recovery only. Storage is limited to
  the isolated synthetic stack. No production retention decision.
- NAV-01–08, TAD-03/12/17 and TAN-01/02/05 (draft AC1–AC3, catalog portion).
  The server filters role groups, the client pins destinations. Only members
  and preset management are routable. P2-34 owns actual staff dashboard
  destinations. No platform tools or new financial grants. For specialists
  the bounded search covers the first 32 active delegation rows, with up to
  100 account IDs each. A later eligible role could be omitted. Direct access
  still requires independent authorization. Revisit paging in P2-34.
- TA-20 and TR-18. Semantic buttons, focus, accessible names, independent
  expansion, active path and mobile layout. Retain existing brand tokens and
  contrast checks. No claim of a manual assistive technology audit. P2-51
  retains cross-feature readiness and P2-52 retains independent closure.

## Verification

Successful checks below exited 0. Windows used the shared Python environment
with apps/api/src and packages/financial-domain/src on PYTHONPATH.

- python -m pytest -q -p no:cacheprovider --tb=short tests/backend/unit/test_api.py tests/backend/unit/test_dashboard_presets.py tests/repository/test_ci_pytest_evidence.py
- In apps/web, Prettier --check, ESLint on changed source and tests (CSS
  outside the ESLint configuration), tsc --noEmit --incremental false.
  vitest run tests/{dashboard-catalog,dashboard-presets,today-analytics,publication,branded-continue,branded-entry,platform-registry}.test.tsx passed 88 cases.
- Linux isolated VM as in P2-49. Used pinned local test images with read-only
  source overlays and ephemeral services. scripts/verify-backend.py
  --isolated-only --migration-checks passed clean, nonempty at0006 pg_dump
  upgrade, idempotence, ACL, exact totals and privacy/management/presentation
  restore. PostgreSQL loss returned readiness 503 and liveness 200.
  Six focused test_dashboard_presets.py cases passed with no skips.
- A concurrent staging attempt picked up a stale hook file and failed to
  compile. Serialized extraction and checked the hook hash before the
  successful node_modules/.bin/next build --webpack. A database verification
  launch refused the occupied lock and was rerun after release.

- The Python command passed 58 cases and 228 subtests. Additional
  vitest run tests/{navigation,presentation-mode,presentation,today-overview}.test.tsx tests/today-request-budget.test.ts
  passed 55 cases. API generation checks use python scripts/export-openapi.py
  --check and pnpm --filter @fincopilot/api-client run check:generated.
- scripts/verify-tenant-identity.py --platform-registry using the P2-49
  isolated launcher, local Keycloak 26.8.2 and Chromium passed. The actual
  first administrator selected the newly provisioned organization, validated
  the compact cash layout at 375px with Enter, published two drafts, restored
  revision 1 as 3, reloaded and verified template and density. At desktop
  width the administrator collapsed the group with Enter, reloaded and
  expanded with Space. No synthetic money was inserted in the new tenant.
  Widget ordering with populated financial responses is covered by component
  tests. The browser run removed its disposable identity resources.
- TA-10/11. scripts/verify-backend.py --isolated-only with focused selection
  and exact JUnit count guard ran 32 cases each on current and clean databases,
  zero skips. Included test_dashboard_presets, test_tenant_configuration,
  test_platform_tenants, test_staff_analysis::test_personal_navigation_tracks_current_delegation_only
  and the five head-sensitive financial regression cases changed at 994736db
  (analytics authority, races, contribution source, economic contributions,
  transfer matching). This checks unknown capabilities, no provider activation,
  revocation within the existing session and preserved financial functions.
  The full CI evidence guard now requires all seven new scenarios.
  Temporary services and generated standalone build removed.
- Ruff check and format --check on changed Python files, git diff --check,
  scripts/check_repository.py --syntax and the review-sync.py local projection
  check cover the final handoff. No hosted CI rerun. See the separate
  [build investigation](../../../security/P0-14_WEB_BASE_REMEDIATION.md).
