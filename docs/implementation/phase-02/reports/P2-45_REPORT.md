# P2-45 — Google internal sign-in

2026-12-16 · in_progress · codex/p2-25-plaid-integration · p225-plaid worktree.
Clean source baseline 804b8f4c. The maintainer requested concurrent
P2-45 and P2-47. [P2-39](P2-39_REPORT.md) and [P2-44](P2-44_REPORT.md)
supply the existing configuration and linking contracts. The [previous
520-test baseline](../SOCIAL_INTEGRATION_PREPARATION.md) covers neither
provider. [ADR-034](../../../decisions/ADR-034-isolated-social-brokers.md)
is a proposal for the next issuer and admission changes.

## USR-02, internal protocol only

R2-GOOGLE-01 uses a per-instance RSA key, public JWKS, S256, nonce and
a fixed callback. Tests verify signed responses, audience, issuer, expiry,
wrong nonce, minimum scopes, cancellation, distinct subjects, missing email,
domain claims, replay and concurrent exchange. These are fixture checks.
The native broker must still demonstrate rejection of the negative cases.

See [fixture](../../../../scripts/owned-google.py),
[unit cases](../../../../tests/backend/unit/test_owned_google.py)
and [shared private HTTP transport](../../../../scripts/identity-social-server.py).
One-time handles and short-lived codes stay in memory. Loopback tests use
synthetic credentials. Identical email and subject strings on the two
fixtures do not make their codes interchangeable. This does not establish
isolation of persisted links. No application, issuer, API, schema, provider
registration, deployment or hosted credentials changed. Stop the disposable
process to discard state. No database rollback required.

## Evidence and outstanding work

Windows PowerShell, repository virtual environment. The first combined
selection passed 552 tests. Adding loopback and progress checks produced
588 passes and one failure (exit 1). Windows lacks fcntl for
test_failed_sync_preserves_last_valid_snapshot_and_shows_staleness.
Two SSH attempts to the test VM timed out. Repeat on Linux. Local snapshot
generation succeeded with 32 completed and checkpoint P2-44. Ruff checks
and formatting passed (exit 0).

```powershell
$env:PYTHONPATH="$PWD/apps/api/src;$PWD/packages/financial-domain/src"
& C:/Users/admin/FinCopilot/.venv/Scripts/python.exe -X utf8 -m pytest -q --tb=short tests/backend/unit/test_identity_enrollment_contracts.py tests/backend/unit/test_identity_capture.py tests/backend/unit/test_identity_capture_protocol.py tests/backend/unit/test_identity_capture_lifecycle.py tests/backend/unit/test_customer_enrollment_contracts.py tests/backend/unit/test_public_brand_contracts.py tests/backend/unit/test_public_brand_routes.py tests/backend/unit/test_identity.py tests/backend/unit/test_phone_capture_contract.py tests/backend/unit/test_identity_catalog_probe.py tests/backend/unit/test_branded_auth.py tests/backend/unit/test_credential_revocation_transport.py tests/backend/unit/test_revocation_fail_closed.py tests/repository/test_keycloak_revocation.py tests/backend/unit/test_identity_broker_fixture.py tests/repository/test_broker_lifecycle.py tests/backend/unit/test_social_integration_boundaries.py tests/backend/unit/test_owned_google.py tests/backend/unit/test_owned_facebook.py tests/backend/unit/test_social_isolation.py tests/backend/unit/test_identity_social_server.py tests/backend/unit/test_progress_snapshot.py
& C:/Users/admin/FinCopilot/.venv/Scripts/ruff.exe check scripts/owned-google.py scripts/owned-facebook.py tests/backend/unit/test_owned_google.py tests/backend/unit/test_owned_facebook.py tests/backend/unit/test_social_isolation.py scripts/identity-social-server.py tests/backend/unit/test_identity_social_server.py
& C:/Users/admin/FinCopilot/.venv/Scripts/ruff.exe format --check scripts/owned-google.py scripts/owned-facebook.py tests/backend/unit/test_owned_google.py tests/backend/unit/test_owned_facebook.py tests/backend/unit/test_social_isolation.py scripts/identity-social-server.py tests/backend/unit/test_identity_social_server.py
```

MR-13 is partial. Rerun TR-12, TR-15, TR-20, TR-22 and MR-15 with
the real isolated issuer, BFF, browser, enrollment and storage checks.
Verify cancellation, explicit linking, repeat sign-in, safe recovery,
revocation, method binding and tenant isolation. No L1 completion,
phase acceptance or hosted evidence is claimed. SOCIAL-GOOGLE-L2
stays in Phase 3. Direct Plaid and load testing remain deferred.

## ADR-034 approval and integration update, 2026-12-16

The maintainer approved [ADR-034](../../../decisions/ADR-034-isolated-social-brokers.md).
Baseline 93b9e353. Implementation af8aa940bfecc10a92b84e2d3e01a970e8e19649.
Status remains in_progress pending owned Linux evidence.

The native OIDC path selects an owned Google issuer and client, fixed private JWKS and token endpoints, nonce, S256 and signed ID token validation. The browser checks cancellation, issuer, audience, nonce, expiry, domain and email collision cases.

The shared broker keeps opaque IDs and pins the provider per run. The
[admission tests](../../../../tests/backend/unit/test_social_admission.py)
exercise the ASGI callback, signed credentials, one-time encrypted state,
contact and confirmation requirements and changed policy. Transport,
database and workspace operations use test doubles. The
[browser checks](../../../../apps/web/tests/broker-lifecycle.mjs)
and [verifier](../../../../scripts/verify-tenant-identity.py)
include a separate branded login, denial without signed local proof,
explicit join, database receipt and guarded teardown. No migration,
public method, hosted configuration, tenant authority or deployment changed.

Windows regression, exit 0. 657 passed, 30 skipped for POSIX file ownership,
permissions and locking. Counts are shared across P2-45 and P2-47.
Ruff check and formatting, Node syntax, ESLint, Prettier and git diff checks
passed. The Java sources and drivers compiled with Temurin 21.0.13.1+2
and Keycloak 26.8.2 distribution jars using the
[build recipe](../../../../infrastructure/keycloak-revocation/Dockerfile)
with Windows classpath separators. OwnedRevocationTest and PhoneChallengesTest
exited 0. Neither driver tests real social callbacks. Transient build files
filled the disk and were removed. The interrupted browser edit was recovered,
compared and linted again.

```powershell
$env:PYTHONPATH="$PWD/apps/api/src;$PWD/packages/financial-domain/src"
& C:/Users/admin/FinCopilot/.venv/Scripts/python.exe -X utf8 -m pytest -q --tb=short tests/backend/unit/test_identity_enrollment_contracts.py tests/backend/unit/test_identity_capture.py tests/backend/unit/test_identity_capture_protocol.py tests/backend/unit/test_identity_capture_lifecycle.py tests/backend/unit/test_customer_enrollment_contracts.py tests/backend/unit/test_public_brand_contracts.py tests/backend/unit/test_public_brand_routes.py tests/backend/unit/test_identity.py tests/backend/unit/test_phone_capture_contract.py tests/backend/unit/test_identity_catalog_probe.py tests/backend/unit/test_branded_auth.py tests/backend/unit/test_credential_revocation_transport.py tests/backend/unit/test_revocation_fail_closed.py tests/repository/test_keycloak_revocation.py tests/backend/unit/test_identity_broker_fixture.py tests/repository/test_broker_lifecycle.py tests/backend/unit/test_social_integration_boundaries.py tests/backend/unit/test_owned_google.py tests/backend/unit/test_owned_facebook.py tests/backend/unit/test_social_isolation.py tests/backend/unit/test_identity_social_server.py tests/backend/unit/test_social_admission.py tests/backend/unit/test_settings.py tests/backend/unit/test_customer_enrollment_control.py tests/backend/unit/test_customer_enrollment_config.py tests/backend/unit/test_customer_enrollment_bridge.py tests/backend/unit/test_identity_contact_proof.py tests/backend/unit/test_session_cache_lifecycle.py -rs
node --check apps/web/tests/broker-lifecycle.mjs
```

SSH to the owned test VM timed out again. No deployment, browser E2E,
live PostgreSQL, Linux snapshot retry or real provider call in this pass.
Follow the [isolated verification runbook](../../../development/IDENTITY.md#isolated-social-login-checks-p2-45-and-p2-47)
and rerun Linux-only checks before closing the step. No waiver.
