# P2-48 — Platform organization lifecycle and first administrator

**Maintainer accepted on 2026-12-17 for isolated synthetic verification.** Shared review publication grants no operator rights.

**Completed, implementer_verified** under the [step policy](../../STEP_ACCEPTANCE_POLICY.md) at 5111ab35. The maintainer approved separate technical and incident permissions, predefined notes, private reminders and disposable history on 2026-12-16. See the final verification section below.

**Initial checkpoint.** **In progress**, isolated development and synthetic data only. Base a0381a1efe67e14c07830660ceb96fa7d5867a6f, branch `codex/p2-48-tenant-lifecycle`, p225-plaid checkout. No shared deployment or phase approval. [Release receipt](../../review-environment/P2-46_PUBLICATION.md) covers the preceding accepted version. The main branch subsequently advanced by documentation only.

## Decision and baseline

The maintainer approved both decisions on 2026-12-16 under §12 and [ADR-026](../../../decisions/ADR-026-phase-02-registration-and-tenant-management.md). The [runbook](../../../operations/PLATFORM_REGISTRY.md) defines the authority, invitation, preservation and recovery boundaries. Explicit platform lifecycle authority and an active administrator are required to restore a tenant. No return of stale tenant selection or published entry. First administrator invitations are revocable, valid for 24 hours, bound to an existing issuer and subject, single use and rechecked against the original grant. No email lookup or delivery, customer directory, password, operator self-assignment, workspace or financial authority.

The previous source had a manual P2-38 context reader and exact management grants, P2-39 immutable identity, P2-31 scoped membership and last-admin checks, P2-40 publication history and P2-41 admission. Tenant-specific management grants require active status and cannot safely restore an organization. Reuse platform grants and check exact target and revision. P2-32 contact delivery is unnecessary for existing issuer subjects. Before this change no platform tenant writer, first-admin inbox, registry or preference storage existed. Baseline projection at a0381a1e was P2-46 with 35 completed steps. Repository syntax hygiene passed for 1450 text files. The existing CI image finding is recorded separately in the release receipt.

## Implementation and evidence map

- R2-MGMT-01, TA-01 through TA-04. The separate platform router and service in apps/api use session locking, origin/CSRF, generation and management context. Registry access requires a manual platform read grant. PostgreSQL exposes only the guarded entry function. Three private tables enforce forced RLS. No change to tenant administrator access or financial APIs. The OpenAPI contract and generated client add eight paths and twelve schemas with no prior path or schema changed.
- TA-05/06/16/17. Draft creation, targeted invitation, revocation and recipient-only acceptance are separate actions. The restricted-role tests exercise conflicting IDs, duplicate requests, expiry, grant replacement, concurrent acceptance, lost target access, last-admin recovery boundaries and minimized atomic receipts. Only the administrator membership is inserted. Existing last-admin controls continue to apply.
- TA-15/18/19. Forward-only migration `p248_0060` follows `p225_0059`. Tenant and worker generations advance independently. Prior activation and paused-period worker messages both failed after recovery. Current delivery was idempotent. Tests cover retained amounts and consent, withdrawal of publication and pending offers, stale tenant selection, nonempty upgrade and repeated migration. Existing management quarantine invalidates offers through the grant trigger. A full recovery from a pre-suspension backup still needs independent later-state reconciliation with ingress closed. A schema upgrade does not prove recovery.
- TA-20, OPW-01. The isolated `/platform/` view runs outside tenant selection. It reads the authenticated inbox, gates registry and controls independently and invalidates changed snapshots. UI requests never replay writes automatically. OPD-17-AC1–AC4 use ordered private pins with current active versions. OPD-18-AC1–AC4 persist versioned conditions and rerun authorized queries. Incompatible conditions disable edits and show a warning. No result rows or grants in saved views. Component tests cover recipient isolation, real generated client requests, hidden writer controls, grant replacement and generation conflicts.

## Verification

Windows PowerShell from the worktree, frozen local dependencies. Exit 0 for each of these checks on the backend and registry sources. Initial lint flagged plain internal navigation, corrected to Next Link. The component tests use synthetic HTTP responses and do not replace the browser or PostgreSQL checks.

```powershell
$env:PYTHONPATH="$PWD/apps/api/src;$PWD/packages/financial-domain/src"
$py="$HOME/FinCopilot/.venv/Scripts/python.exe"
$ruff="$HOME/FinCopilot/.venv/Scripts/ruff.exe"
$files=@(git diff --name-only a0381a1e c56899bf -- '*.py'|Where-Object {$_ -notmatch 'verify-tenant-identity'})
& $ruff check --no-cache $files
& $ruff format --check --no-cache $files
& $py -X utf8 scripts/export-openapi.py --check
pnpm --filter @fincopilot/api-client run check:generated
& $py -X utf8 -m pytest -q -p no:cacheprovider --tb=short tests/backend/unit/test_platform_tenant_routes.py tests/backend/unit/test_platform_management_routes.py tests/backend/unit/test_api.py tests/backend/unit/test_identity_enrollment_contracts.py
Set-Location apps/web
& .\node_modules\.bin\eslint.cmd src/app/platform tests/platform-registry.test.tsx
& .\node_modules\.bin\vitest.cmd run tests/platform-registry.test.tsx
& .\node_modules\.bin\tsc.cmd --noEmit --incremental false
```

90 Python cases passed in 28.78 s, six UI tests passed including pin order and unavailable filter handling. Ruff checked 13 files. Linux isolated ephemeral PostgreSQL profiles from backend-test.yaml, real restricted application, worker and analytics roles, read-only source overlay in fincopilot-api-test:dev. Initial harness omitted the worker role and one of eleven failed. Corrected fixture provisioning and reran both profiles with additional cases. Migration SHA-256 prefix ba66da982d27. Both commands exited 0, 13 passed on clean in 17.15 s and 13 on nonempty in 18.27 s. Containers removed.

```sh
export PYTHONPATH=/app/apps/api/src:/app/packages/financial-domain/src
FINCOPILOT_TEST_SCHEMA=clean python -m pytest -q --tb=short -p no:cacheprovider --maxfail=3 tests/backend/integration/test_platform_tenants.py tests/backend/integration/test_platform_tenant_migration.py
FINCOPILOT_TEST_SCHEMA=current python -m pytest -q --tb=short -p no:cacheprovider --maxfail=3 tests/backend/integration/test_platform_tenants.py tests/backend/integration/test_platform_tenant_migration.py
```

## Isolated browser check

The application revision was c56899bff580bba01eeb6514e76c30e66b5ed900 and the browser harness is f1e7306252d782a3529758994cc921a8d0603962. On Linux, Next 16.4.6 webpack standalone build passed. The first attempt failed before the browser started because read-only mount points were missing. Prepared those directories and verified HTTP 200 for both entry routes. The successful run of `python3 scripts/verify-tenant-identity.py --platform-registry` used a local in-memory launcher substituting existing isolated images b2636e001d16 and 10382374daf8 with read-only application and standalone mounts for image builds. Application file hashes matched c56899bf. The disposable Keycloak 26.8.2 JVM used `-XX:TieredStopAtLevel=1`. This proves the mounted sources, not a fresh container build.

Exit 0 with two real synthetic OIDC identities and Playwright. Confirmed registry denial before manual enrollment, keyboard draft creation, issue/revoke/reissue/accept without workspace, saved conditions, pin persistence, suspend/archive/reactivate without a stale pin and denial after management revocation. Checked desktop and 375 × 812 layout, accessible control names, keyboard focus and 44px button height. Relative luminance checks of the CSS give 12.14 to 1 body contrast, 8.52 to 1 primary button, 6.66 to 1 secondary text, 6.47 to 1 focus outline and 3.81 to 1 field border. No manual screen reader session was performed. All six temporary containers and the test build were removed. The shared portal stayed healthy.

## Open scope

The [assignment matrix](../TEST_ACCEPTANCE_MATRIX.md) requires actual OPW-02/03 finding assignment, progress and reminders from P2-36 plus STAT-01–04 protected projections from P2-35. Neither service existed at the initial baseline. See the follow-up below for the later statistics implementation. Do not substitute global finance counts, local mock incidents or unprotected statistics. OPD-01–16 remain drafts. P2-51 must repeat contact and operator journeys. Phase 3/4 plans are unchanged. Direct Plaid and load testing remain deferred.

## P2-35 statistics follow-up, 2026-12-16

The maintainer accepted the earlier isolated registry work. The step remains **in progress** because OPW-02/03 and OPD-19–21 await [P2-36](P2-36_REPORT.md). In branch `codex/p235-36-48-operations`, the [P2-35 backend](P2-35_REPORT.md) at 7ed2d820 and consumer at 8f96d004 implement the separately authorized mock snapshot under the approved synthetic rules. OPD-22–25 AC1–4 have a first internal consumer. Charts and tables use current explicit denominators, unknown designations, UTC observation time and fixed comparisons. No snapshot is included in registry list rows, pin storage or saved views. No numerical values are rendered for incomplete, stale, unauthorized or withheld releases.

Browser evidence, Linux amd64. Next standalone build `node_modules/.bin/next build --webpack` from apps/web, then `python3 scripts/verify-tenant-identity.py --platform-registry`, exit 0 for both. As in the initial check, the isolated launcher verified existing image IDs b2636e001d16 and 10382374daf8 and mounted the current API package and standalone Next output read-only. Disposable Keycloak used tiered compilation level 1. The only subsequent application edit was Ruff import ordering in app.py. This run verifies source mounts, not newly built Docker images.

Real Keycloak 26.8.2 and two independent test identities passed the existing registry flow with added checks. Before the exact grant the operator saw no statistics. The migration owner released one complete ten-person synthetic cohort with no external calls. The page showed the authorized comparison and an accessible personal account meter at 375 × 812. Suspend, archive and reactivate did not restore access to the old snapshot. Registry revocation hid the tenant and personal filters. Temporary test resources and generated Next output were removed. See P2-35 for the 13 web tests including withheld-state coverage. P2-24/51 still own integrated regression and phase-level evidence.

## Final verification, 2026-12-16

Integration baseline 5c9c65cd, source 5111ab35 on codex/p235-36-48-operations. Prior lifecycle and bootstrap evidence above still applies. The generated operations client and platform detail view now consume P2-36 alongside the P2-35 protected snapshot. OPD-19/20 AC1–4 and OPW-02 cover assignment, reassignment after grant loss, protected history, progress, verified resolution and recurrence. OPD-21 AC1–4 and OPW-03 cover private UTC reminders, expiry, changes, cancellation and critical visibility. See [joint database and API evidence](P2-36_REPORT.md#final-verification-2026-12-16). No new schema beyond those steps. Revert the consumer only against compatible endpoints and retain the history. P2-51 retains repeated cross-journey testing. No deployment or independent phase acceptance.

In apps/web, Prettier --check and ESLint on src/app/platform, tests/platform-registry.mjs and the following three tests passed. `vitest run tests/platform-registry.test.tsx tests/tenant-statistics.test.tsx tests/platform-findings.test.tsx` passed 20 cases. First type check and build caught loss of narrowing in a reminder callback. After correction `tsc --noEmit --incremental false` and Linux `node_modules/.bin/next build --webpack` exited 0. Linux `python scripts/verify-tenant-identity.py --platform-registry` using the same pinned image overlays documented above exited 0. Playwright verified real isolated OIDC, technical denial and enrollment, self-assignment, start, refusal of premature resolution, coded note history, reminder creation/change/cancel, activation followed by resolution, recurrence, revocation and protected statistics. The disposable identity stack was removed.
