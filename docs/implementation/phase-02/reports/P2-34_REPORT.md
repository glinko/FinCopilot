# P2-34 — Organization administration and staff destinations

In progress on codex/p234-organization in p225-plaid, 2026-12-17. Started at
bcadc461 after maintainer acceptance of P2-50. Separate publication branch
69f89435 also fixes a stale exported test count. P2-34 is excluded from
that release. The original working tree and unrelated edits are untouched.

## Reconciliation

The directory and minimum attributed membership changes are real P2-31
interfaces. P2-15 and ADR-027 provide staff reads. P2-35 provides protected
statistics under a separate scoped grant. P2-49 supplies branding and P2-50
the typed role catalog. Reuse their existing generated API, session and CSRF
boundaries, labels and financial engine. No new routes on the server, new
grants, external service, financial mutation or storage duration. P2-48
platform control stays separate. See the [operator guide](../../../operations/ORGANIZATION_OVERVIEW.md).

P2-32 has no authenticated staff invitation lifecycle yet. The existing
customer invitation path cannot replace it. INV-01 and TADM-TEST-04 remain
open. P2-33 has no own-organization settings writer or corresponding
settings history. TADM-TEST-06 and that part of TADM-TEST-07 remain open.
The overview marks unavailable actions, shows the current name, approved
logo and revision, and distinguishes membership activity from general
security events. P2-49 publication does not confer that authority.
Revisit TAD-01/09–17 and TAN-01–08 AC1–AC3 draft criteria at integration.
No acceptance of unsupported filters, invitation delivery, new retention,
raw statistical drill-down or unimplemented ownership fields.

## Implementation and tests

- NAV-01–08, TADM-TEST-01/02/05/07. The p234_0067 migration replaces
  the private navigation function, retaining its ACL. It enables the admin
  dashboard, member directory, eligible accounts and transactions and checks
  the dashboard ceiling before linking presets. Statistics requires an
  independent current grant for the selected tenant. Unauthorized links
  cannot open protected data via direct URLs. The bounded 32-delegation
  lookup limitation in P2-50 still applies. Downgrade restores the previous
  function, with no changes to source records or membership.
- /organization/ and /staff/{accounts,transactions,statistics}/ use the
  shared shell. Recheck scope on every result. Clear stale selection on
  navigation, access change, hidden tab or query change. Staff searches
  are paginated and require explicit dates and fields. Amounts reuse exact
  currency formatting. Only approved synthetic currencies are rendered.
- Windows checks exited 0. Ruff check and format --check on changed Python,
  pytest -q -p no:cacheprovider --tb=short tests/backend/unit/test_{api,dashboard_presets,staff_routes,recipient_analytics_routes,tenant_member_routes,tenant_statistics_contracts}.py tests/repository/test_ci_pytest_evidence.py
  passed 164 cases and 228 subtests. In apps/web, Prettier --check, ESLint
  on TS/JS, tsc --noEmit --incremental false and vitest run tests/{dashboard-catalog,dashboard-presets,staff-analysis,organization-overview,tenant-members,customer-enrollment-admin,navigation}.test.tsx
  passed (61 tests). The initial Windows command wrapper rejected a parenthesis
  in a route path. Direct Node entry points ran the same checks.
- Isolated Linux, scripts/verify-backend.py --isolated-only using the
  pinned P2-50 test runner with current sources mounted read-only, focused
  JUnit count guard. All 41 passed with zero skips (test_dashboard_presets,
  test_staff_analysis and the same five financial migration round trips as
  [P2-50](P2-50_REPORT.md)). Database failure remained bounded at readiness
  503 and liveness 200. Disposable resources were removed. Next standalone
  node_modules/.bin/next build --webpack passed. No direct Plaid or load
  test. No phase approval or Phase 3 implementation. The existing provisional
  planning and Phase 4 specification follow-up remain unchanged.
- UI-01 and TADM-TEST-09. scripts/verify-tenant-identity.py --platform-registry
  using the P2-50 isolated launcher and the freshly built standalone app
  exited 0. The first administrator navigated by keyboard from the role
  group. The overview checked four sections and active link state. At 1366,
  768, 683 (half-width approximation only), 390 and 320 CSS pixels, the
  page fit horizontally. Direct statistics access was denied without the
  independent grant. Account and transaction searches returned verified
  empty results on the new organization. Populated reads, denial, expiry
  and exact Money have SQL and component coverage. This is not a manual
  screen reader or native browser zoom certification.
- TADM-TEST-03/05/08/10 and MEM-01. Same pinned isolated launcher,
  scripts/verify-backend.py --isolated-only --migration-checks exited 0.
  Clean installation and nonempty pg_dump at0006 to p234_0067 passed
  with repeat upgrade, owner, ACL, IDs, history, currency totals, RLS and
  privacy, management, membership and presentation restore checks. A
  separate current-profile selection of test_{tenant_member_management,customer_enrollment,browser_tenants,tenant_statistics,financial_tenants,metric_recipient_readiness,spending_recipient,privacy_http_guard}.py
  passed 87/87, no skips. Both runs removed only their own resources.
- Full apps/web vitest run --maxWorkers=2 passed 693 tests across 61 files.
  Source d3908092, plus 63ffc442 carrying the same CI-only export correction
  as 69f89435. Ruff, format, scripts/export-openapi.py --check,
  pnpm --filter @fincopilot/api-client run check:generated,
  scripts/check_repository.py --syntax, git diff --check and
  python -m unittest discover -s tests/repository -p '*pytest_evidence*.py'
  (38 tests) all exited 0. Local review-sync projection remains P2-50 at 41.
  This work does not claim hosted CI for P2-34.
