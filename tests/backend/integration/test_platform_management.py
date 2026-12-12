"""P2-38 manual management authority on actual isolated PostgreSQL/BFF identity."""

import json
import time
from contextlib import asynccontextmanager
from types import SimpleNamespace
from uuid import uuid4

import httpx2 as httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fincopilot_api import platform_management
from fincopilot_api.app import create_app
from fincopilot_api.database import session_scope
from fincopilot_api.identity import principal_for_identity
from fincopilot_api.identity_enrollment import ManagementScope
from fincopilot_api.settings import load_migration_settings, load_settings
from fincopilot_api.tenancy import TenantAccessDenied, verified_tenant_transaction
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from test_analytics_races import run_fenced_read
from test_finance import imported
from test_finance import ledger as ledger
from test_portal import portal as portal
from test_tenancy import tenant_db as tenant_db

pytestmark = pytest.mark.integration
BASE = "/api/v1/platform-management/context"
CAPABILITIES = (
    "registry_read",
    "tenant_lifecycle",
    "first_admin_bootstrap",
    "configuration_publish",
)
CONTEXT_FIELDS = {"grant_id", "capability", "scope_kind", "tenant_id", "revision"}


@pytest.fixture
async def management_db(portal, migration_engine):
    tenant, project, _, _ = portal
    factory, users, tenants = tenant
    operator = create_async_engine(
        load_migration_settings().migration_database_url.get_secret_value(),
        hide_parameters=True,
        connect_args={
            "connect_timeout": 2,
            "options": "-c timezone=UTC -c statement_timeout=1500 -c lock_timeout=1000 -c idle_in_transaction_session_timeout=5000",
        },
    )
    try:
        yield SimpleNamespace(
            factory=factory,
            users=users,
            tenants=tenants,
            migration_engine=migration_engine,
            operator=async_sessionmaker(operator, expire_on_commit=False),
            project=project,
        )
    finally:
        await operator.dispose()
        with migration_engine.begin() as db:
            db.execute(
                text(
                    "DELETE FROM app.platform_management_grants WHERE user_id=ANY(CAST(:users AS uuid[]))"
                ),
                {"users": [user.id for user in users]},
            )


def query(capability="registry_read", *, tenant=None):
    return {
        "capability": capability,
        "scope_kind": "platform" if tenant is None else "tenant",
        "tenant_id": str(tenant) if tenant is not None else None,
    }


def manual(fixture, function, payload):
    assert function in {"enroll", "revoke"}
    with fixture.migration_engine.begin() as db:
        return db.scalar(
            text(f"SELECT app.platform_management_{function}(CAST(:value AS jsonb))"),
            {"value": json.dumps(payload)},
        )


def enroll(fixture, user, *, capability="registry_read", tenant=None, expected=0):
    return manual(
        fixture,
        "enroll",
        {
            "user_id": str(user.id),
            **query(capability, tenant=tenant),
            "expected_revision": expected,
        },
    )


@pytest.fixture
async def financial_management(management_db, ledger):
    fixture = management_db
    grant = enroll(
        fixture, fixture.users[2], capability="tenant_lifecycle", tenant=ledger[3].tenant_id
    )
    try:
        yield fixture, ledger, grant
    finally:
        # This grant targets the separately nonce-owned financial fixture. Drop
        # only its explicit test row before that fixture deletes its tenant.
        with fixture.migration_engine.begin() as db:
            db.execute(
                text("DELETE FROM app.platform_management_grants WHERE id=CAST(:id AS uuid)"),
                {"id": grant["grant_id"]},
            )


async def bind(session, user):
    await session.execute(
        text("SELECT set_config('fincopilot.user_id',:id,true)"), {"id": str(user.id)}
    )


async def read_context(fixture, user, requested):
    async with session_scope(fixture.factory) as session, session.begin():
        await bind(session, user)
        return await session.scalar(
            text("SELECT app.platform_management_context(CAST(:value AS jsonb))"),
            {"value": json.dumps(requested)},
        )


async def denied_context(fixture, user, requested, state="42501"):
    with pytest.raises(DBAPIError) as failure:
        await read_context(fixture, user, requested)
    assert failure.value.orig.sqlstate == state


@asynccontextmanager
async def browser(fixture, user):
    """Real verifier/signature/session path; arbitrary role claims grant nothing."""
    settings = load_settings()
    app = create_app(settings)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = int(time.time())
    token = jwt.encode(
        {
            "iss": settings.oidc_issuer,
            "sub": "tenant-" + user.id.hex,
            "aud": "fincopilot-api",
            "azp": "fincopilot-bff",
            "typ": "Bearer",
            "jti": uuid4().hex,
            "iat": now,
            "exp": now + 300,
            "roles": ["platform_admin", "platform_manager", "technical_operator", "tenant_admin"],
            "capability": "registry_read",
        },
        key,
        algorithm="RS256",
        headers={"kid": "p238-management"},
    )
    async with app.router.lifespan_context(app):
        app.state.oidc.keys = {
            "p238-management": jwt.PyJWK.from_json(
                jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key())
            )
        }
        app.state.oidc.expires = time.monotonic() + 300
        cookie, _ = await app.state.sessions_store.create(token, await app.state.oidc.access(token))
        try:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url=settings.app_origin
            ) as client:
                client.cookies.set("fc_session", cookie)
                initial = await client.get("/api/auth/session")
                assert initial.status_code == 200, initial.text
                yield SimpleNamespace(
                    app=app, client=client, cookie=cookie, token=token, proof=initial.json()
                )
        finally:
            await app.state.cache.delete(app.state.sessions_store.key("session", cookie))


def browser_headers(proof):
    return {
        "Origin": load_settings().app_origin,
        "X-CSRF-Token": proof["csrf_token"],
        "X-Session-Generation": proof["session_generation"],
    }


def api_query(requested):
    return {key: value for key, value in requested.items() if value is not None}


async def test_explicit_management_grant_has_real_app_and_browser_positive_without_enrollment(
    management_db,
):
    fixture = management_db
    user = fixture.users[2]  # canonical existing principal, no tenant memberships
    with fixture.migration_engine.connect() as db:
        before = db.execute(
            text("SELECT id,oidc_issuer,oidc_subject,email FROM app.users WHERE id=:id"),
            {"id": user.id},
        ).one()
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.tenant_memberships WHERE user_id=:id"),
                {"id": user.id},
            )
            == 0
        )
    async with session_scope(fixture.factory) as session:
        same = await principal_for_identity(session, before[1], before[2], None)
    assert same.id == user.id
    grants = {
        capability: enroll(fixture, user, capability=capability) for capability in CAPABILITIES
    }
    for capability, grant in grants.items():
        actual = await read_context(fixture, user, query(capability))
        assert set(actual) == CONTEXT_FIELDS
        assert actual == {"grant_id": grant["grant_id"], **query(capability), "revision": 1}
    async with session_scope(fixture.factory) as session, session.begin():
        async with platform_management.management_context(
            session, user, ManagementScope.model_validate(query())
        ) as verified:
            assert platform_management.read_context(verified).grant_id.hex == grants[
                "registry_read"
            ]["grant_id"].replace("-", "")
    with pytest.raises(platform_management.ManagementDenied):
        platform_management.read_context(verified)
    async with browser(fixture, user) as current:
        assert current.proof["active_tenant"] is None
        headers = browser_headers(current.proof)
        response = await current.client.get(BASE, headers=headers, params=api_query(query()))
        assert response.status_code == 200, response.text
        assert response.json() == {
            "grant_id": grants["registry_read"]["grant_id"],
            **query(),
            "revision": 1,
        }
        assert response.headers["cache-control"] == "no-store"
        for forbidden in ("oidc", "user_id", "email", "account", "workspace", "token", "instance"):
            assert forbidden not in response.text
        assert (await current.client.get(BASE, params=api_query(query()))).status_code == 404
        rotated = await current.client.post(
            "/api/auth/tenant",
            headers=headers,
            json={"tenant_id": None, "session_generation": current.proof["session_generation"]},
        )
        assert rotated.status_code == 200, rotated.text
        assert (
            await current.client.get(BASE, headers=headers, params=api_query(query()))
        ).status_code == 409
        fresh = rotated.json()
        assert fresh["session_generation"] != current.proof["session_generation"]
        assert (
            await current.client.get(
                BASE, headers=browser_headers(fresh), params=api_query(query())
            )
        ).status_code == 200
        current.client.cookies.clear()
        assert (
            await current.client.get(
                BASE,
                headers={**browser_headers(fresh), "Authorization": "Bearer " + current.token},
                params=api_query(query()),
            )
        ).status_code == 401
    with fixture.migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT id,oidc_issuer,oidc_subject,email FROM app.users WHERE id=:id"),
                {"id": user.id},
            ).one()
            == before
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.tenant_memberships WHERE user_id=:id"),
                {"id": user.id},
            )
            == 0
        )


async def test_signup_tenant_portal_and_claimed_operator_roles_do_not_create_management_grants(
    management_db,
):
    fixture = management_db
    # First actor is a real tenant and portal administrator. Third actor has no
    # memberships. Both receive signed role-like claims in the genuine verifier.
    for user in (fixture.users[0], fixture.users[2]):
        await denied_context(fixture, user, query())
        async with browser(fixture, user) as current:
            denied = await current.client.get(
                BASE, headers=browser_headers(current.proof), params=api_query(query())
            )
            assert denied.status_code == 404 and "grant_id" not in denied.text
    with fixture.migration_engine.connect() as db:
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.platform_management_grants WHERE user_id=ANY(CAST(:users AS uuid[]))"
                ),
                {"users": [user.id for user in fixture.users]},
            )
            == 0
        )


async def test_management_grants_match_exact_capability_and_scope_without_wildcards(management_db):
    fixture = management_db
    user = fixture.users[2]
    tenant, other = fixture.tenants
    grant = enroll(fixture, user, capability="tenant_lifecycle", tenant=tenant)
    requested = query("tenant_lifecycle", tenant=tenant)
    assert await read_context(fixture, user, requested) == {
        "grant_id": grant["grant_id"],
        **requested,
        "revision": 1,
    }
    for wrong in (
        query("tenant_lifecycle", tenant=other),
        query("tenant_lifecycle"),
        query("registry_read", tenant=tenant),
        query("configuration_publish", tenant=tenant),
    ):
        await denied_context(fixture, user, wrong)
    global_grant = enroll(fixture, user)
    assert (await read_context(fixture, user, query()))["grant_id"] == global_grant["grant_id"]
    await denied_context(fixture, user, query(tenant=tenant))
    with pytest.raises(TenantAccessDenied):
        async with verified_tenant_transaction(fixture.factory, user, tenant):
            pytest.fail("Management scope became tenant membership")


async def test_manual_management_receipts_are_versioned_and_application_cannot_self_grant(
    management_db,
):
    fixture = management_db
    user = fixture.users[2]
    grant = enroll(fixture, user)
    with pytest.raises(DBAPIError) as stale:
        enroll(fixture, user)
    assert stale.value.orig.sqlstate == "40001"
    for function, payload in (
        ("enroll", {"user_id": str(user.id), **query(), "expected_revision": 1}),
        ("revoke", {"grant_id": grant["grant_id"], "expected_revision": 1}),
    ):
        with pytest.raises(DBAPIError) as denied:
            async with session_scope(fixture.factory) as session, session.begin():
                await bind(session, user)
                await session.scalar(
                    text(f"SELECT app.platform_management_{function}(CAST(:value AS jsonb))"),
                    {"value": json.dumps(payload)},
                )
        assert denied.value.orig.sqlstate == "42501"
    with pytest.raises(DBAPIError) as direct:
        async with session_scope(fixture.factory) as session, session.begin():
            await bind(session, user)
            await session.execute(
                text(
                    "UPDATE app.platform_management_grants SET status='active' WHERE id=CAST(:id AS uuid)"
                ),
                {"id": grant["grant_id"]},
            )
    assert direct.value.orig.sqlstate == "42501"
    async with session_scope(fixture.factory) as session, session.begin():
        await bind(session, user)
        assert (
            await session.scalar(
                text(
                    "SELECT has_table_privilege(current_user,'app.platform_management_grants','SELECT')"
                )
            )
            is False
        )
        for role in ("fincopilot_app", "fincopilot_worker", "fincopilot_analytics"):
            for function in ("platform_management_enroll", "platform_management_revoke"):
                assert (
                    await session.scalar(
                        text("SELECT has_function_privilege(:role,:function,'EXECUTE')"),
                        {"role": role, "function": "app." + function + "(jsonb)"},
                    )
                    is False
                )
        policy = (
            await session.execute(
                text(
                    "SELECT relrowsecurity,relforcerowsecurity FROM pg_class WHERE oid='app.platform_management_grants'::regclass"
                )
            )
        ).one()
        assert tuple(policy) == (True, True)
    with pytest.raises(DBAPIError) as changed:
        with fixture.migration_engine.begin() as db:
            db.execute(
                text(
                    "UPDATE app.platform_management_grants SET user_id=:user WHERE id=CAST(:id AS uuid)"
                ),
                {"user": fixture.users[0].id, "id": grant["grant_id"]},
            )
    assert changed.value.orig.sqlstate == "23514"


async def test_actual_management_read_holds_revoke_fence_until_transaction_finishes(management_db):
    fixture = management_db
    user = fixture.users[2]
    grant = enroll(fixture, user)

    async def reader(captured, entered, release):
        async with session_scope(fixture.factory) as session, session.begin():
            captured["reader_pid"] = await session.scalar(text("SELECT pg_backend_pid()"))
            async with platform_management.management_context(
                session, user, ManagementScope.model_validate(query())
            ) as verified:
                captured["context"] = verified
                assert str(platform_management.read_context(verified).grant_id) == grant["grant_id"]
                entered.set()
                await release.wait()

    async def revoker(captured, attempting):
        async with fixture.operator() as session, session.begin():
            captured["waiting_pid"] = await session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            captured["revoked"] = await session.scalar(
                text("SELECT app.platform_management_revoke(CAST(:value AS jsonb))"),
                {"value": json.dumps({"grant_id": grant["grant_id"], "expected_revision": 1})},
            )

    captured = await run_fenced_read(reader, revoker, fixture.migration_engine)
    assert captured["revoked"] == {
        "grant_id": grant["grant_id"],
        "revision": 2,
        "status": "revoked",
    }
    with pytest.raises(platform_management.ManagementDenied):
        platform_management.read_context(captured["context"])
    await denied_context(fixture, user, query())


async def test_revocation_and_restore_quarantine_require_new_manual_current_decision(management_db):
    fixture = management_db
    user = fixture.users[2]
    original = enroll(fixture, user)
    old = await read_context(fixture, user, query())
    revoked = manual(fixture, "revoke", {"grant_id": original["grant_id"], "expected_revision": 1})
    assert revoked["revision"] == 2 and revoked["status"] == "revoked"
    await denied_context(fixture, user, query())
    fresh = enroll(fixture, user, expected=2)
    assert fresh == {"grant_id": original["grant_id"], "revision": 3, "status": "active"}
    assert (await read_context(fixture, user, query()))["revision"] != old["revision"]
    with fixture.migration_engine.begin() as db:
        db.execute(text("SELECT app.platform_management_restore_quarantine()"))
    await denied_context(fixture, user, query())
    with fixture.migration_engine.connect() as db:
        state = db.execute(
            text(
                "SELECT id,status,revision FROM app.platform_management_grants WHERE id=CAST(:id AS uuid)"
            ),
            {"id": original["grant_id"]},
        ).one()
    assert (str(state[0]), state[1], state[2]) == (original["grant_id"], "quarantined", 4)
    with pytest.raises(DBAPIError) as stale:
        enroll(fixture, user, expected=3)
    assert stale.value.orig.sqlstate == "40001"
    activated = enroll(fixture, user, expected=4)
    assert activated == {"grant_id": original["grant_id"], "revision": 5, "status": "active"}
    assert (await read_context(fixture, user, query()))["revision"] == 5


async def test_management_capability_never_grants_financial_tenant_or_source_access(
    financial_management,
):
    fixture, ledger, grant = financial_management
    user = fixture.users[2]
    transaction = await imported(ledger, amount=-9007199254740993)
    assert (
        await read_context(fixture, user, query("tenant_lifecycle", tenant=ledger[3].tenant_id))
    )["grant_id"] == grant["grant_id"]
    with pytest.raises(TenantAccessDenied):
        async with verified_tenant_transaction(ledger[0], user, ledger[3].tenant_id):
            pytest.fail("Platform manager acquired customer tenant context")
    async with session_scope(fixture.factory) as session, session.begin():
        await bind(session, user)
        await session.execute(
            text("SELECT set_config('fincopilot.tenant_id',:tenant,true)"),
            {"tenant": str(ledger[3].tenant_id)},
        )
        for table in ("workspaces", "accounts", "transactions", "consents"):
            assert await session.scalar(text(f"SELECT count(*) FROM app.{table}")) == 0
    async with browser(fixture, user) as current:
        response = await current.client.get(
            "/api/v1/transactions/" + str(transaction.id),
            headers={**browser_headers(current.proof), "X-Tenant-Id": str(ledger[3].tenant_id)},
            params={"mode": "unified"},
        )
        assert response.status_code == 404 and str(transaction.id) not in response.text
    with fixture.migration_engine.connect() as db:
        assert (
            db.scalar(
                text("SELECT owner_user_id FROM app.workspaces WHERE id=:id"), {"id": ledger[3].id}
            )
            == ledger[1].id
        )
        assert (
            db.scalar(
                text(
                    "SELECT amount_minor FROM app.transaction_versions WHERE transaction_id=:id AND revision=1"
                ),
                {"id": transaction.id},
            )
            == -9007199254740993
        )


async def test_manual_management_inputs_cannot_override_identity_environment_or_scope(
    management_db,
):
    fixture = management_db
    user = fixture.users[2]
    valid = {"user_id": str(user.id), **query(), "expected_revision": 0}
    for changed in (
        {"environment": "production"},
        {"instance_id": "a" * 32},
        {"oidc_issuer": "https://untrusted.invalid"},
        {"oidc_subject": "other-identity"},
        {"capability": "financial_read"},
        {"scope_kind": "platform", "tenant_id": str(fixture.tenants[0])},
        {"scope_kind": "tenant", "tenant_id": None},
        {"expected_revision": True},
    ):
        with pytest.raises(DBAPIError) as invalid:
            manual(fixture, "enroll", {**valid, **changed})
        assert invalid.value.orig.sqlstate == "23514"
    with fixture.migration_engine.connect() as db:
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.platform_management_grants WHERE user_id=:id"),
                {"id": user.id},
            )
            == 0
        )


async def test_restored_wrong_instance_or_canonical_subject_never_matches_current_management_actor(
    management_db,
):
    fixture = management_db
    user = fixture.users[2]
    original = enroll(fixture, user)
    wrong_instance = "0" * 32 if load_settings().instance_id != "0" * 32 else "1" * 32
    with fixture.migration_engine.begin() as db:
        for capability, instance, subject in (
            ("configuration_publish", wrong_instance, "tenant-" + user.id.hex),
            ("first_admin_bootstrap", load_settings().instance_id, "stale-" + uuid4().hex),
        ):
            # A guarded operator-only stale-row fixture models a restored grant;
            # production/manual enrollment never accepts caller-selected captures.
            db.execute(
                text(
                    "INSERT INTO app.platform_management_grants(id,user_id,oidc_issuer,oidc_subject,environment,instance_id,capability,scope_kind,tenant_id,revision,status) "
                    "SELECT :id,user_id,oidc_issuer,:subject,environment,:instance,:capability,scope_kind,tenant_id,revision,status "
                    "FROM app.platform_management_grants WHERE id=CAST(:original AS uuid)"
                ),
                {
                    "id": uuid4(),
                    "subject": subject,
                    "instance": instance,
                    "capability": capability,
                    "original": original["grant_id"],
                },
            )
    await denied_context(fixture, user, query("configuration_publish"))
    await denied_context(fixture, user, query("first_admin_bootstrap"))
    assert (await read_context(fixture, user, query()))["grant_id"] == original["grant_id"]
    with pytest.raises(DBAPIError) as immutable:
        with fixture.migration_engine.begin() as db:
            db.execute(
                text(
                    "UPDATE app.platform_management_grants SET instance_id=:instance WHERE id=CAST(:id AS uuid)"
                ),
                {"instance": wrong_instance, "id": original["grant_id"]},
            )
    assert immutable.value.orig.sqlstate == "23514"
