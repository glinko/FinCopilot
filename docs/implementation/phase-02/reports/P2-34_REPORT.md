# P2-34 — Organization administration and staff destinations

**Maintainer accepted on 2026-12-17** for the isolated synthetic scope.

**Completed, implementer_verified** under the [step policy](../../STEP_ACCEPTANCE_POLICY.md) at 0a2412f8 on codex/p234-organization in p225-plaid, 2026-12-17. Started at
bcadc461 after maintainer acceptance of P2-50. Separate publication branch
69f89435 also fixes a stale exported test count. P2-34 is excluded from
that release. The original working tree and unrelated edits are untouched.

## Initial reconciliation before the P2-32 and P2-33 scope extension

The directory and minimum attributed membership changes are real P2-31
interfaces. P2-15 and ADR-027 provide staff reads. P2-35 provides protected
statistics under a separate scoped grant. P2-49 supplies branding and P2-50
the typed role catalog. Reuse their existing generated API, session and CSRF
boundaries, labels and financial engine. No new routes on the server, new
grants, external service, financial mutation or storage duration. P2-48
platform control stays separate. See the [operator guide](../../../operations/ORGANIZATION_OVERVIEW.md).

At this point P2-32 had no authenticated staff invitation lifecycle yet. The existing
customer invitation path cannot replace it. INV-01 and TADM-TEST-04 remain
open. P2-33 had no own-organization settings writer or corresponding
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

## Integrated verification

The initial gaps above describe the baseline at e3423570. The maintainer
added [P2-32](P2-32_REPORT.md) and [P2-33](P2-33_REPORT.md) to this
isolated run. [ADR-036](../../../decisions/ADR-036-isolated-organization-administration.md)
records the two decisions. The overview now links real invitation management,
inbox, versioned internal settings and minimal activity. NAV-01–08 and draft
TAD-01/09–17 and TAN-01–08 AC1–AC3 are covered to the extent described
above and in the two linked reports. Customer enrollment, personal finances,
private organization identity and published content retain separate authority.
[Shared publication](../../review-environment/P2-50_PUBLICATION.md) stops at
69f89435. No hosted CI or shared deployment of these three tasks.

- Implementation 86c3cea3 with test-only browser adjustment e3a64a21.
  Windows, exit 0. The 164-case command above passed again, plus
  `python -m pytest -q -p no:cacheprovider --tb=short tests/backend/unit/test_organization_settings.py tests/backend/unit/test_organization_invitations.py tests/repository/test_pytest_evidence_export.py`
  (70 passed, 19 subtests). An initial split shell command invoked a test
  outside the intended interpreter. The explicit virtual environment rerun
  passed. Evidence discovery passed 38 tests including overlapping cases.
  Ruff, schema, generated client and repository checks above passed.
- In apps/web, ESLint on changed scripts and components, Prettier on changed
  frontend files, tsc --noEmit --incremental false and
  vitest run --maxWorkers=2 passed, 706 tests across 63 files. Settings
  tests include denial, foreign history, unchanged and unsafe names,
  conflict reload, session change before submit and a confirmed write.
  The isolated Next.js webpack build passed. The browser harness lint and
  formatting checks also passed after the test-only adjustment.
- The initial 404 on acceptance was reproduced on PostgreSQL and in Chromium.
  After the migration correction all 11 new database cases passed with zero
  skips. The second browser run reached membership selection. Its helper
  assumed the registry label and the edited internal name always matched.
  The revised check asserts both distinct labels and the exact active tenant.
  A cross-review added separate checks of another administrator's cancel
  and resend rights and direct acceptance after membership changes.
- Isolated Linux, exit 0. Reused the pinned disposable runner and
  read-only sources described above. scripts/verify-backend.py --isolated-only
  current JUnit profile, all 139 passed with zero skips. This combines the
  41 and 87 selections above with test_organization_invitations.py and
  test_organization_settings.py, including both cross-review additions.
  The initial 11 are included in 139. The same launcher with
  --migration-checks passed clean, nonempty recovery and privacy restore
  (one case per profile), pg_dump at0006 to p233_0069 with repeat upgrade,
  exact currency totals, stable IDs, ACL and RLS. Full management, membership,
  presentation and privacy restore checks passed through verification.
  Stopped database readiness 503 and liveness 200. Disposable stores removed.
- scripts/verify-tenant-identity.py --platform-registry passed with
  the mounted Next standalone build, API source, Chromium and disposable
  Keycloak/PostgreSQL/Redis. Verified internal settings revision 1 to 2,
  unchanged public revision 3, issuance, cancellation, fresh issuance,
  recipient acceptance at 320px, exact tenant choice, denied administrator
  view, empty inbox and attributed activity. Existing registry lifecycle,
  protected statistics and revocation remained green. No external login
  provider or SMTP service. This does not certify real email delivery.

### Cross-workspace regression

The additional full financial browser run caught two background 503s
despite passing the visible workflows. A rerun with allowlisted operation
categories isolated dashboard navigation. Temporary category-only diagnostics
on the owned stack confirmed a failed privacy admission during P2-17.
Another run saw a Unified revision conflict under contention. The isolated
runner also had a busy lock and one startup rejection due to temporary file
permissions. Both were corrected before retry. No time limits were changed.

Stop the shell's periodic request after a verified empty menu. Refocus,
return, remount or scope change checks again. The first new role may thus
require refocusing. Keep polling populated menus for revocation, including
after a role appears on focus. Keep direct URL checks, privacy admission,
transaction guards and all unexpected HTTP failure assertions. No new
exceptions to privacy quarantine. The timer regression verifies empty,
granted and revoked states.

Final UI revision 0a2412f8. ESLint, TypeScript, full web vitest (707/707)
and the standalone webpack build passed. The default
`scripts/verify-tenant-identity.py` run with that build exited 0 with no
unexpected API errors. Verified OIDC/PKCE, registration, A/B switching,
CSRF and foreign tenant denial, workspace selection, exact amounts and
missing balances, recipient revocation, multi-business Unified, demo reset,
presentation, public brands, directory, last-admin protection, stale roles,
customer transparency, logout and real Redis expiry. Temporary diagnostic
instrumentation was removed before this run. No backend changes after
the joint PostgreSQL and migration runs.
The full --platform-registry browser run repeated on 0a2412f8 also exited
0. Both runs removed their own disposable resources. P2-51 should reuse
these flows. Direct Plaid, load tests and independent phase review remain
separate.
Final Ruff and format checks on the 21 changed Python files, OpenAPI and
TypeScript generation checks, syntax scan and diff check passed. Safe YAML
validation found 52 unique steps with valid references and an acyclic graph.
Local review-sync generated checkpoint P2-34 with 44 completed, seven pending
and P2-25 in progress. No automatic publication of the new working branch.
