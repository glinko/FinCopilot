# P2-46 — Apple internal sign-in

Status: completed, maintainer accepted on 2026-12-16 after implementer_verified for isolated L0/L1 at 9877fde8 under the [step policy](../../STEP_ACCEPTANCE_POLICY.md). See the integration evidence below.

## Initial standalone checks

2026-12-16. Work started on codex/p2-46-apple in p225-plaid/FinCopilot.
Clean baseline b9617727, main and origin/main matched. Prior P2-45 and P2-47
acceptance recorded separately at 56da0f9f. Tested code 90746777d0b31f6b37f5e59f0fd3bc95be997600.

## Scope and evidence

Reuse [P2-39](P2-39_REPORT.md) isolation and [P2-44](P2-44_REPORT.md)
linking rules. The [adapter assessment](../../../architecture/APPLE_ADAPTER_COMPATIBILITY.md)
found no bundled Apple provider and rejected the unmodified third-party binary.
[ADR-035](../../../decisions/ADR-035-isolated-apple-broker.md) is proposed for an
owned Keycloak adapter and synthetic key custody. ADR-034 excludes Apple.

- USR-02-AC1 and R2-APPLE-01 partial. The [local provider](../../../../scripts/owned-apple.py)
  checks ES256 client proofs, expiry and rotation, one-use codes, RS256 identity,
  audience, issuer, nonce and subject continuity. Team, client and case-sensitive
  subject form the fixture identity with the issuer. First authorization, missing
  repeat attributes, changed relay, equal address and cancellation are tested.
  S256 is an additional private fixture constraint. Missing repeat email is an
  adverse case. Neither is a claim about hosted Apple.
- MR-13 partial. Two isolated Chromium contexts used distinct HTTPS sites on
  loopback. Only the Secure HttpOnly SameSite=None cookie returned on a cross-site
  form POST. Lax and Strict were absent. A second context, changed state, opaque
  origin and replay failed. Initially no-referrer caused a 403 on the expected
  success path. The positive fixture sends origin only and retains the rejection
  test. [Browser probe](../../../../apps/web/tests/apple-post.mjs) uses synthetic
  form fields independently of the Python provider. No Keycloak session was tested.
- TR-20 partial. Ephemeral keys and messages remain in process memory and private
  pipes. The [launcher](../../../../scripts/verify-apple-browser.py) emits only a
  fixed outcome. Temporary processes and listener exit after verification.
  API Dockerfile copies the fixture into the test target only. No image rebuild.
- USR-02-AC2/AC3, TR-12, TR-15, TR-19, MR-15 and remaining TR-20 require the
  actual isolated issuer, callback and single-use browser binding, BFF, enrollment,
  linking, recovery, restricted SQL, upgrade and regression checks. Prior provider
  runs remain historical. No shared configuration, schema, permissions, API or
  frontend change. Discard the fixture to roll back.
- R2-LEVEL-01. No L1 closure, phase approval, real Apple registration or deployment.
  SOCIAL-APPLE-L2 stays in Phase 3. Direct Plaid and load testing remain deferred.

## Verification

Windows PowerShell, exit 0. 129 tests, five subtests. The browser diagnostic,
Ruff, Prettier and ESLint passed.

```powershell
$env:PYTHONPATH="$PWD/apps/api/src;$PWD/packages/financial-domain/src"
& $HOME/FinCopilot/.venv/Scripts/python.exe -X utf8 -m pytest -q -p no:cacheprovider --tb=short tests/backend/unit/test_owned_apple.py tests/backend/unit/test_owned_google.py tests/backend/unit/test_owned_facebook.py tests/backend/unit/test_social_isolation.py tests/backend/unit/test_identity_broker_fixture.py tests/backend/unit/test_social_integration_boundaries.py tests/backend/unit/test_social_admission.py tests/repository/test_broker_lifecycle.py tests/repository/test_api_native_provenance.py
if($LASTEXITCODE){throw 'test failure'}
& $HOME/FinCopilot/.venv/Scripts/ruff.exe check scripts/owned-apple.py scripts/verify-apple-browser.py tests/backend/unit/test_owned_apple.py
& $HOME/FinCopilot/.venv/Scripts/ruff.exe format --check scripts/owned-apple.py scripts/verify-apple-browser.py tests/backend/unit/test_owned_apple.py
& $HOME/FinCopilot/.venv/Scripts/python.exe -X utf8 scripts/verify-apple-browser.py
cd apps/web
& .\node_modules\.bin\prettier.cmd --check tests/apple-post.mjs
& .\node_modules\.bin\eslint.cmd tests/apple-post.mjs
```

Linux disposable checkout, exit 0. APPLE_POST_BROWSER_OK and 175 tests,
17 subtests. Includes the Windows selection plus snapshot and publisher checks.

```sh
export PATH=$HOME/.local/bin:$PATH PYTHONPATH=$PWD/apps/api/src:$PWD/packages/financial-domain/src
exec 9>>../deployment-records/backend-verification.lock
flock -w 60 9
.venv/bin/python scripts/verify-apple-browser.py
.venv/bin/python -m pytest -q -p no:cacheprovider --tb=short tests/backend/unit/test_owned_apple.py tests/backend/unit/test_owned_google.py tests/backend/unit/test_owned_facebook.py tests/backend/unit/test_social_isolation.py tests/backend/unit/test_identity_broker_fixture.py tests/backend/unit/test_social_integration_boundaries.py tests/backend/unit/test_social_admission.py tests/repository/test_broker_lifecycle.py tests/repository/test_api_native_provenance.py tests/backend/unit/test_progress_snapshot.py tests/repository/test_roadmap_publisher.py
```

[Runbook](../../../development/IDENTITY.md#apple-fixture-diagnostics-p2-46).
No change to the next phase baseline or the hosted verification requirement.

## Isolated broker integration, 2026-12-16

[ADR-035](../../../decisions/ADR-035-isolated-apple-broker.md) was approved
after the standalone checks. Reused the owned issuer, arbitrary opaque
subjects, local proof, linked-identity storage and explicit admission flow.
The unmodified external adapter remains unsuitable. The first-party adapter
was built against pinned Keycloak 26.8.2. No third-party Apple extension,
private signing key in a realm export, new application route,
migration, hosted credential or published listener was needed.

Linux amd64, isolated checkout, Chromium, real Keycloak, BFF, PostgreSQL and
Redis. The [private bridge](../../../../scripts/identity-social-server.py)
and upstream share one disposable process. The [issuer signer](../../../../infrastructure/keycloak-revocation/src/main/java/cv/rootnode/fincopilot/OwnedAppleSigner.java)
holds the EC key in JVM memory. Basic authentication is confined to the
private fixture. The handle presented to the native callback differs from
the provider code. The browser crosses two local TLS sites with a fresh
certificate and SPKI pin. Internal local HTTP and this bridge do not prove
hosted Apple domain, cookie or callback behavior.

### Revisions and outcomes

- 4eb2d0d3ebb3890b48d952e5cddffcad9f984844. Private compiler target built,
  including the three Java test drivers. Apple, Google and Facebook ran
  separately with exit 0 and clean teardown. Google and Facebook regression
  results refer to this revision. Later transport corrections are Apple-only.
- 9877fde8de058d61106052086bc4f91de8165ee1. Review found one cookie could
  overwrite a second tab and a foreign return could consume a pending state.
  Switched to transaction-bound cookies and validate before consumption.
  Two concurrent returns in reverse order were tested on loopback. Chromium
  repeated the complete Apple run, exit 0, including rejection of the same
  form in an unrelated context before the legitimate submission, replay of
  success and cancellation, and verified teardown.
- Local Windows checks passed 213 tests and five subtests. Five Node proxy
  tests, ESLint, Prettier and Ruff passed. During staging the Windows disk
  filled. The truncated issuer Dockerfile was restored before adding the
  signer test. The final Docker build and syntax checks used the restored
  file. No live stack or real provider was modified.

### Criterion map

- R2-APPLE-01, USR-02-AC1. Browser evidence includes cross_site_post,
  callback_replay_denied and relay_continuity. Cancellation, wrong nonce,
  wrong issuer, wrong audience and expiry created no session. First relay
  login, missing repeat form and changed address resolved to the same local
  identifier. Unknown issuer keys, assertion expiry and rotation were checked
  in the protocol and signer tests. No live key rollover is asserted.
- USR-02-AC2, TR-12 and MR-13. No link or merge from email alone. Wrong
  password and conflicting proof were denied. Two concurrent associations
  produced one winner. The SQL receipt found the correct pair of distinct
  associations, no stored provider tokens and three local identities without
  automatic membership.
- USR-02-AC3. Removed links stopped working. A stale unlink failed, the
  last working method was protected, local password login survived and old
  sessions failed after link and unlink. Existing [P2-42](P2-42_REPORT.md)
  and [P2-43](P2-43_REPORT.md) recovery channels are unchanged.
- TR-15. Branded login denied an unsupported method. Signed local proof
  and verified contact still required separate confirmation. Exactly one
  tenant_user enrollment was verified. The [baseline CI](https://github.com/glinko/FinCopilot/actions/runs/49862001544)
  passed 962 full PostgreSQL/worker scenarios and the hosted browser job.
  Reuse [P2-41](P2-41_REPORT.md) for scoped staff positives, denied tenant and
  actor reads, RLS, cache, exports, workers and stale tabs. No differences
  from b9617727 in apps/api/src, packages or workers. No fresh full worker
  suite claimed. Baseline CI remains red on its separate security job.
- TR-20, MR-15. [Threat model](../../../security/THREAT_MODEL.md), private
  key custody, single-run issuer assertions, log checks and local-only
  settings. Provider drift and mixed modes fail closed. No client session
  is trusted from upstream data alone. Remove only the run-owned resources
  for rollback. A new signer requires a new fixture.
- R2-LEVEL-01. L0/L1 only. TR-06 hosted Apple remains SOCIAL-APPLE-L2
  in Phase 3. No production, financial, real delivery or phase acceptance.
  Load tests and direct Plaid remain deferred.
- TR-19. The first migration command stopped before DB setup because the
  private evidence directory did not exist. Created it with mode 0700.
  On 9877fde8, the clean, recovery and privacy restore profiles passed,
  exit 0. [Restore checks](../../../../tests/backend/integration/verify_restore.py)
  compared the same synthetic owner UUID, issuer and subject, two tenant
  memberships and two workspace memberships before dump, after restore,
  after p0cr_0006 to p225_0059 migration and after repeat migration.
  Membership, presentation, management and privacy restore/revocation
  checks passed. Stopped disposable PostgreSQL produced readiness 503 and
  liveness 200. Temporary database resources were removed. Two unshared
  disposable uv build cache records from this run were reclaimed by ID.
- Linux targeted regression passed 778 tests and 17 subtests, exit 0.
  The Windows subset and Linux suite overlap.

### Reproduction

Linux, from the owned checkout with dependencies installed. Run commands
individually under the compact VM verification lock as in the runbook.
The compiler build and Google/Facebook commands ran on 4eb2d0d3.
Apple ran on both revisions. The final suite and migration ran on 9877fde8.

```sh
export PATH=$HOME/.local/bin:$PATH PYTHONPATH=$PWD/apps/api/src:$PWD/packages/financial-domain/src
sudo -n docker build -f infrastructure/keycloak-revocation/Dockerfile --target compiler --network none .
.venv/bin/python -u scripts/verify-tenant-identity.py --social-apple
.venv/bin/python -u scripts/verify-tenant-identity.py --social-google
.venv/bin/python -u scripts/verify-tenant-identity.py --social-facebook
mkdir -m 700 ../deployment-records/p246-mr2-migration
.venv/bin/python -u scripts/verify-backend.py --isolated-only --migration-checks --evidence-dir /srv/fincopilot/deployment-records/p246-mr2-migration
nice -n 15 .venv/bin/python -m pytest -q --tb=short tests/backend/unit/test_identity_enrollment_contracts.py tests/backend/unit/test_identity_capture.py tests/backend/unit/test_identity_capture_protocol.py tests/backend/unit/test_identity_capture_lifecycle.py tests/backend/unit/test_customer_enrollment_contracts.py tests/backend/unit/test_public_brand_contracts.py tests/backend/unit/test_public_brand_routes.py tests/backend/unit/test_identity.py tests/backend/unit/test_phone_capture_contract.py tests/backend/unit/test_identity_catalog_probe.py tests/backend/unit/test_branded_auth.py tests/backend/unit/test_credential_revocation_transport.py tests/backend/unit/test_revocation_fail_closed.py tests/repository/test_keycloak_revocation.py tests/backend/unit/test_identity_broker_fixture.py tests/repository/test_broker_lifecycle.py tests/backend/unit/test_social_integration_boundaries.py tests/backend/unit/test_owned_apple.py tests/backend/unit/test_identity_apple_server.py tests/backend/unit/test_owned_google.py tests/repository/test_api_native_provenance.py tests/backend/unit/test_owned_facebook.py tests/backend/unit/test_social_isolation.py tests/backend/unit/test_identity_social_server.py tests/backend/unit/test_social_admission.py tests/backend/unit/test_settings.py tests/backend/unit/test_customer_enrollment_control.py tests/backend/unit/test_customer_enrollment_config.py tests/backend/unit/test_customer_enrollment_bridge.py tests/backend/unit/test_identity_contact_proof.py tests/backend/unit/test_session_cache_lifecycle.py tests/repository/test_roadmap_publisher.py tests/backend/unit/test_progress_snapshot.py
```

Use a fresh private directory for a subsequent migration run. Windows
PowerShell checked the final code before this documentation change.

```powershell
$env:PYTHONPATH="$PWD/apps/api/src;$PWD/packages/financial-domain/src"
& $HOME/FinCopilot/.venv/Scripts/python.exe -X utf8 -m pytest -q -p no:cacheprovider --tb=short tests/backend/unit/test_owned_apple.py tests/backend/unit/test_owned_google.py tests/backend/unit/test_owned_facebook.py tests/backend/unit/test_social_isolation.py tests/backend/unit/test_identity_broker_fixture.py tests/backend/unit/test_social_integration_boundaries.py tests/backend/unit/test_social_admission.py tests/repository/test_broker_lifecycle.py tests/repository/test_api_native_provenance.py tests/backend/unit/test_identity_apple_server.py tests/backend/unit/test_identity_social_server.py tests/backend/unit/test_identity_catalog_probe.py tests/repository/test_keycloak_revocation.py
$ErrorActionPreference='Stop'
$files = @(git diff --name-only b9617727 HEAD -- "*.py")
& $HOME/FinCopilot/.venv/Scripts/ruff.exe check --no-cache $files
if($LASTEXITCODE){throw 'ruff'}
& $HOME/FinCopilot/.venv/Scripts/ruff.exe format --check --no-cache $files
if($LASTEXITCODE){throw 'format'}
$nodeFiles = @(git diff --name-only b9617727 HEAD -- "*.mjs" | ForEach-Object {$_.Replace("apps/web/","")})
Set-Location apps/web
& .\node_modules\.bin\prettier.cmd --check $nodeFiles
if($LASTEXITCODE){throw 'prettier'}
& .\node_modules\.bin\eslint.cmd $nodeFiles
if($LASTEXITCODE){throw 'eslint'}
node --test ../../tests/browser-contracts/identity-proxy.test.mjs | Select-Object -Last 8
```
