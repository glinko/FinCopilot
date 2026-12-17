# P2-35 — Protected tenant statistics and operations authority

**Maintainer accepted on 2026-12-17 for isolated synthetic verification.** Shared review publication grants no operator rights.

**Completed, implementer_verified** under the [step policy](../../STEP_ACCEPTANCE_POLICY.md) at 5111ab35. The maintainer approved separate technical and incident permissions, predefined notes, private reminders and disposable history on 2026-12-16. See the final verification section below.

**Initial checkpoint.** **In progress** on `codex/p235-36-48-operations`, based on b26a8437 in the p225-plaid checkout. The maintainer approved the single-tenant synthetic statistics rules on 2026-12-16 and requested clarification of the remaining technical access rules. No shared rollout, phase acceptance or grant UI. The [P2-36 decision record](P2-36_REPORT.md) describes the related unresolved choices.

## Reconciliation and scope

The baseline already provided exact P2-38 management permissions, P2-48 tenant selection and grant recovery. None authorized statistics. The P0-13/P1-22 private telemetry surface and P2-37 console remain separate. Technical monitoring authorization, incident grants and technical projections are not implemented here. SADM-TEST-01/02/03/05/08 and OPS-01 remain open for that surface. No operator authority follows from portal, staff or administration roles.

- Migration p235_0061 adds private grants protected by forced RLS. The development issuer, immutable subject, current user, instance, synthetic environment, active organization and revision must match. Only the protected migration owner may issue or revoke. Explicit tenant-level `statistics_read` is the only permitted capability. Recheck inside the locked session before and after the read. In-flight reads serialize with revocation. Restoration quarantines grants.
- Migration p235_0062 adds the protected fixture collector and one-release aggregate store. [Metric definitions](../TENANT_STATISTICS_PLAN.md) and [operator runbook](../../../operations/PLATFORM_REGISTRY.md) cover the approved scope, 24-hour limit, cleanup, release retirement and forward repair. The disposable test database must be removed before the retention deadline. There is no persistent scheduled cleanup service.
- GET `/api/v1/operations/tenants/{tenant_id}/statistics` is isolated to development/synthetic with session-generation validation, no caching, no arbitrary filters and a generated typed client. The financial model, accounting semantics, consent and ordinary registry DTOs remain unchanged. Direct Plaid, external analytics and load testing are excluded.
- STAT-01 and OPD-22/23/24 AC1–4 cover role and eligibility separation, exact retry deduplication, designation denominator including unknown, sign-in activity windows, onboarding, connection attempts and recency. STAT-02/03 and OPD-25 AC1–4 cover suppression across combined profiles, no numerical payload outside ready state, no raw table access and no implicit privilege through the registry. STAT-04 covers missing permission, grant loss, stale and retired data and restored grants. No tested threshold is proposed for real users. P2-34/50 and P2-24/51 retain downstream destination and integration checks. No change to phase planning or Phase 3 permissions.

## Verification

Windows PowerShell, local frozen dependencies. All listed final checks exited 0. The route import order was corrected after initial lint. The web checks include the P2-48 consumer. The 29 new required integration identities in ci-pytest-evidence.py were compared with actual pytest collection. No production CI run was requested.

```powershell
$env:PYTHONPATH="$PWD/apps/api/src;$PWD/packages/financial-domain/src"
$py="$HOME/FinCopilot/.venv/Scripts/python.exe"
& $py -X utf8 scripts/export-openapi.py
pnpm --filter @fincopilot/api-client run generate
& $py -X utf8 -m pytest -q -p no:cacheprovider --tb=short tests/backend/unit/test_api.py tests/backend/unit/test_platform_tenant_routes.py tests/backend/unit/test_platform_management_routes.py tests/backend/unit/test_tenant_statistics_contracts.py tests/repository/test_ci_pytest_evidence.py
Set-Location apps/web
& .\node_modules\.bin\eslint.cmd src/app/platform tests/platform-registry.mjs tests/platform-registry.test.tsx tests/tenant-statistics.test.tsx
& .\node_modules\.bin\vitest.cmd run tests/platform-registry.test.tsx tests/tenant-statistics.test.tsx
& .\node_modules\.bin\tsc.cmd --noEmit --incremental false
```

98 Python cases plus 212 subtests passed. 13 web cases passed. The UI tests include malformed withheld responses, distinct denominators and an empty denominator.

Isolated Linux PostgreSQL and Redis, existing test image 65c6a831246c with read-only current source and tests. The disposable harness used the verify-backend.py isolated-only setup and teardown. Its local diagnostic selected four files, provisioned worker and analytics roles for both profiles and required exactly 29 passing XML cases with no skips. This is a focused run, not full backend-current CI. Initial source mount permissions were corrected. An earlier 27-case run passed pytest but failed the full-suite evidence check. A malformed delimiter in the subsequent restore function failed migration and was corrected before both final runs.

```sh
# Each profile ran in a fresh owned database.
FINCOPILOT_TEST_SCHEMA=current python -m pytest -q --tb=short --maxfail=1 -p no:cacheprovider --junitxml=/tmp/ci-pytest.xml tests/backend/integration/test_operations_grants.py tests/backend/integration/test_tenant_statistics.py tests/backend/integration/test_platform_tenants.py tests/backend/integration/test_platform_tenant_migration.py
FINCOPILOT_TEST_SCHEMA=clean python -m pytest -q --tb=short --maxfail=1 -p no:cacheprovider --junitxml=/tmp/ci-pytest.xml tests/backend/integration/test_operations_grants.py tests/backend/integration/test_tenant_statistics.py tests/backend/integration/test_platform_tenants.py tests/backend/integration/test_platform_tenant_migration.py
```

Exit 0 on both, 29 passed in 25.61 s for current and 29 in 25.13 s for clean. Stopped disposable PostgreSQL yielded readiness 503 and liveness 200. Owned resources removed.

## Revision and recovery evidence

The statistics backend and generated contract are at 7ed2d820, with the [operator consumer and browser coverage](P2-48_REPORT.md) at 8f96d004. The initial focused DB and browser source overlays preceded Ruff's import ordering correction in app.py. The recovery run included that ordering fix and the extended platform_management_restore_flow.py from this report's change set.

On the isolated Linux VM the `scripts/verify-backend.py --isolated-only --migration-checks` profiles ran via the local read-only source launcher with image 65c6a831246c. The launcher substituted the image build with a verified image ID and mounted apps/api/src, packages/financial-domain/src, scripts, tests/backend and tests/evaluation. No migration, role, evidence or recovery checks were removed. Exit 0. The guarded clean, recovery and privacy-restore profiles each reported one passing case and zero skips. The older database dump restored and upgraded to p235_0062 with identifiers, currency totals, history and RLS preserved.

The extended recovery flow created a tenant, grant and ten synthetic observations, dumped before revocation and confirmed the live snapshot was retired on revoke. The old dump restored the active grant and visible values behind closed ingress. After privacy replay the grant was quarantined and metrics and timestamp were null. Membership and presentation recovery checks passed. The stopped-database check passed and the guarded harness removed its temporary containers, network and data volume. No load test, direct Plaid, live client or hosted service was used for verification.

## Final verification, 2026-12-16

On codex/p235-36-48-operations, baseline 5c9c65cd, source 5111ab35. The owner approved the remaining isolated procedure on 2026-12-16. This supersedes the initial limitation above. Migration p235_0063 extends the existing environment guard and owner enrollment functions. No old grant gains new authority. Technical status, platform incident read/write, organization finding read/write and protected statistics are distinct. The locked session and generation check are mandatory. See the [runbook](../../../operations/PLATFORM_REGISTRY.md).

SADM-TEST-01/02/05 and OPS-01 use test_operations_grants for current, revoked, wrong-instance, cross-capability and serialized grants. SADM-TEST-03/08 use test_operations_routes and the schema allowlist. GET /api/v1/operations/status reads a fixed local projection from existing telemetry. Database, cache, identity and privacy have bounded observations. An old sample becomes stale after 60 seconds. Unmeasured workers and broker remain unknown. Budget denial evidence is process-local. There is no payload, financial label, public listener or repair command. Tests for p235_0061/62 and protected statistics remain in effect. See [joint evidence](P2-36_REPORT.md#final-verification-2026-12-16) for reruns and forward repair.
