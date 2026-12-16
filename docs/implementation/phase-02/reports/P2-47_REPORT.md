# P2-47 — Facebook internal sign-in

2026-12-16 · in_progress · codex/p2-25-plaid-integration · p225-plaid worktree.
Clean source baseline 804b8f4c. The maintainer requested concurrent
P2-45 and P2-47. [P2-39](P2-39_REPORT.md) and [P2-44](P2-44_REPORT.md)
supply the existing configuration and linking contracts. The [previous
520-test baseline](../SOCIAL_INTEGRATION_PREPARATION.md) covers neither
provider. [ADR-034](../../../decisions/ADR-034-isolated-social-brokers.md)
is a proposal for the next issuer and admission changes.

## USR-02, internal protocol only

R2-FACEBOOK-01 uses OAuth codes, app-scoped opaque subjects and a
private token inspection and profile contract. Tests cover cancellation,
partial permission, missing email, invalid app, profile mismatch, revocation,
expiry and single redemption. No ID token is synthesized. Inspection is an
internal test interface. A real broker must still enforce those checks.

See [fixture](../../../../scripts/owned-facebook.py),
[unit cases](../../../../tests/backend/unit/test_owned_facebook.py)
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
phase acceptance or hosted evidence is claimed. SOCIAL-FACEBOOK-L2
stays in Phase 3. Direct Plaid and load testing remain deferred.
