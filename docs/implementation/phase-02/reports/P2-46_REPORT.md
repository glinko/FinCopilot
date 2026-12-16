# P2-46 — Apple internal sign-in

2026-12-16. In progress on codex/p2-46-apple in p225-plaid/FinCopilot.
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
