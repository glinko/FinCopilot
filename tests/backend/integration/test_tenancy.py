import asyncio
import json
import time
from uuid import uuid4

import httpx2 as httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fincopilot_api.app import create_app
from fincopilot_api.database import create_database, session_scope
from fincopilot_api.identity import Principal
from fincopilot_api.settings import load_settings
from fincopilot_api.tenancy import (
    TenantAccessDenied,
    eligible_tenants,
    read_configuration,
    verified_tenant_transaction,
)
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import async_sessionmaker

pytestmark = pytest.mark.integration


@pytest.fixture
async def tenant_db(migration_engine):
    users = [Principal(id=uuid4(), email=None) for _ in range(3)]
    tenants = [uuid4(), uuid4()]
    with migration_engine.begin() as db:
        for user in users:
            db.execute(text("INSERT INTO app.users(id,oidc_issuer,oidc_subject) VALUES(:id,:issuer,:subject)"),
                {"id": user.id, "issuer": load_settings().oidc_issuer, "subject": "tenant-"+user.id.hex})
        for tenant, brand in zip(tenants, ["Synthetic A", "Synthetic B"]):
            db.execute(text("INSERT INTO app.tenants(id,slug,display_name) VALUES(:id,:slug,:brand)"), {"id": tenant, "slug": "qa-"+tenant.hex, "brand": brand})
            db.execute(text("INSERT INTO app.tenant_settings(tenant_id,display_name) VALUES(:id,:brand)"), {"id": tenant, "brand": brand})
        for tenant, user, role in [(tenants[0], users[0], "tenant_admin"), (tenants[1], users[0], "tenant_user"), (tenants[1], users[1], "tenant_admin")]:
            db.execute(text("INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES(:tenant,:user,:role)"), {"tenant": tenant, "user": user.id, "role": role})
    engine = create_database(load_settings())
    factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        yield factory, users, tenants
    finally:
        await engine.dispose()
        with migration_engine.begin() as db:
            for table in ["tenant_settings", "tenant_memberships"]:
                db.execute(text(f"DELETE FROM app.{table} WHERE tenant_id=ANY(CAST(:ids AS uuid[]))"), {"ids": tenants})
            db.execute(text("DELETE FROM app.tenants WHERE id=ANY(CAST(:ids AS uuid[]))"), {"ids": tenants})
            db.execute(text("DELETE FROM app.users WHERE id=ANY(CAST(:ids AS uuid[]))"), {"ids": [u.id for u in users]})


async def test_bootstrap_is_own_active_metadata_without_default_enrollment(tenant_db):
    factory, (a, b, none), (ta, tb) = tenant_db
    assert {v.id for v in (await eligible_tenants(factory, a)).items} == {ta, tb}
    assert [v.id for v in (await eligible_tenants(factory, b)).items] == [tb]
    assert (await eligible_tenants(factory, none)).items == []
    first = await eligible_tenants(factory, a, 1)
    second = await eligible_tenants(factory, a, 1, 1)
    assert first.has_more and not second.has_more and first.items[0].id != second.items[0].id
    for user, tenant in [(b, ta), (none, ta), (a, uuid4())]:
        with pytest.raises(TenantAccessDenied):
            async with verified_tenant_transaction(factory, user, tenant):
                pytest.fail("Unauthorized context")


async def test_same_identity_scope_cannot_cross_tenants_and_context_expires(tenant_db):
    factory, (a, _, _), (ta, tb) = tenant_db
    async with verified_tenant_transaction(factory, a, tb) as context:
        old = context.scope
    async with verified_tenant_transaction(factory, a, ta) as context:
        with pytest.raises(TenantAccessDenied):
            await read_configuration(context, old)
        assert (await read_configuration(context, context.scope)).brand.display_name == "Synthetic A"
        assert (await context.session.execute(text("SELECT count(*) FROM app.tenant_settings WHERE tenant_id=:id"), {"id": tb})).scalar_one() == 0
    with pytest.raises(TenantAccessDenied):
        await read_configuration(context, context.scope)


async def test_real_runtime_rls_context_grants_and_no_admin_write_bypass(tenant_db):
    factory, (a, b, _), (ta, _) = tenant_db
    async with session_scope(factory) as session:
        async with session.begin():
            assert (await session.execute(text("SELECT count(*) FROM app.tenants"))).scalar_one() == 0
            await session.execute(text("SELECT set_config('fincopilot.user_id',:id,true)"), {"id": str(a.id)})
            for invalid in ["", "malformed-tenant", str(uuid4())]:
                await session.execute(text("SELECT set_config('fincopilot.tenant_id',:id,true)"), {"id": invalid})
                assert (await session.execute(text("SELECT count(*) FROM app.tenant_settings"))).scalar_one() == 0
            await session.execute(text("SELECT set_config('fincopilot.tenant_id',:id,true),set_config('fincopilot.user_id','malformed-actor',true)"), {"id": str(ta)})
            assert (await session.execute(text("SELECT count(*) FROM app.tenants"))).scalar_one() == 0
            assert (await session.execute(text("SELECT count(*) FROM app.tenant_settings"))).scalar_one() == 0
            for table in ["tenants", "tenant_memberships", "tenant_settings"]:
                privileges = (await session.execute(text("SELECT has_table_privilege(current_user,:table,'INSERT'),has_table_privilege(current_user,:table,'UPDATE'),has_table_privilege(current_user,:table,'DELETE'),relrowsecurity,relforcerowsecurity,pg_get_userbyid(relowner)=current_user FROM pg_class WHERE oid=CAST(:table AS regclass)"), {"table": "app."+table})).one()
                assert tuple(privileges) == (False, False, False, True, True, False)
            assert not (await session.execute(text("SELECT has_function_privilege(current_user,'app.tenant_version_update()','EXECUTE')"))).scalar_one()
    async with verified_tenant_transaction(factory, a, ta) as context:
        assert context.scope.role == "tenant_admin"
        assert (await context.session.execute(text("SELECT count(*) FROM app.workspaces"))).scalar_one() == 0
        assert (await context.session.execute(text("SELECT count(*) FROM app.transactions"))).scalar_one() == 0
    for query in ["UPDATE app.tenant_settings SET display_name='Escalated'", "DELETE FROM app.tenant_memberships"]:
        with pytest.raises(DBAPIError):
            async with verified_tenant_transaction(factory, a, ta) as context:
                await context.session.execute(text(query))
    async with verified_tenant_transaction(factory, b, tenant_db[2][1]) as context:
        assert (await context.session.execute(text("SELECT count(*) FROM app.tenant_memberships WHERE user_id<>:id"), {"id": b.id})).scalar_one() == 0


async def test_lifecycle_rechecks_and_stale_membership_generation(tenant_db, migration_engine):
    factory, (a, _, _), (ta, tb) = tenant_db
    async with verified_tenant_transaction(factory, a, ta) as context:
        old = context.scope
    with migration_engine.begin() as db:
        db.execute(text("UPDATE app.tenant_memberships SET status='revoked' WHERE tenant_id=:id AND user_id=:user"), {"id": ta, "user": a.id})
    with pytest.raises(TenantAccessDenied):
        async with verified_tenant_transaction(factory, a, ta):
            pytest.fail("Revoked membership")
    with migration_engine.begin() as db:
        db.execute(text("UPDATE app.tenant_memberships SET status='active' WHERE tenant_id=:id AND user_id=:user"), {"id": ta, "user": a.id})
        db.execute(text("UPDATE app.tenants SET status='suspended' WHERE id=:id"), {"id": tb})
    async with verified_tenant_transaction(factory, a, ta) as context:
        assert context.scope.membership_version == old.membership_version+2
        with pytest.raises(TenantAccessDenied):
            context.require_scope(old)
    assert [v.id for v in (await eligible_tenants(factory, a)).items] == [ta]
    with pytest.raises(TenantAccessDenied):
        async with verified_tenant_transaction(factory, a, tb):
            pytest.fail("Suspended tenant")


async def test_membership_verification_holds_locks_until_transaction_finishes(tenant_db, migration_engine):
    factory, (a, _, _), (ta, _) = tenant_db
    async with verified_tenant_transaction(factory, a, ta) as context:
        for statement in ["UPDATE app.tenant_memberships SET status='revoked' WHERE tenant_id=:id AND user_id=:user", "UPDATE app.tenants SET status='suspended' WHERE id=:id"]:
            with pytest.raises(DBAPIError) as failed:
                with migration_engine.begin() as db:
                    db.execute(text("SET LOCAL lock_timeout='100ms'"))
                    db.execute(text(statement), {"id": ta, "user": a.id})
            assert getattr(failed.value.orig, "sqlstate", None) == "55P03"
        assert (await read_configuration(context, context.scope)).brand.display_name == "Synthetic A"
    with migration_engine.begin() as db:
        db.execute(text("UPDATE app.tenant_memberships SET status='revoked' WHERE tenant_id=:id AND user_id=:user"), {"id": ta, "user": a.id})
    with pytest.raises(TenantAccessDenied):
        async with verified_tenant_transaction(factory, a, ta):
            pytest.fail("Revocation must be effective after commit")


async def test_pool_reuse_commit_rollback_nested_and_concurrent_contexts(tenant_db):
    _, (a, _, _), (ta, tb) = tenant_db
    # A dedicated one-connection pool proves physical reuse, not just equal results.
    from sqlalchemy.ext.asyncio import create_async_engine
    single = create_async_engine(load_settings().database_url.get_secret_value(), pool_size=1, max_overflow=0, hide_parameters=True)
    one = async_sessionmaker(single, expire_on_commit=False)
    pids = []
    try:
        for tenant in [ta, tb]:
            with pytest.raises(RuntimeError):
                async with verified_tenant_transaction(one, a, tenant) as context:
                    pids.append((await context.session.execute(text("SELECT pg_backend_pid()"))).scalar_one())
                    with pytest.raises(ValueError):
                        async with context.session.begin_nested():
                            raise ValueError("Nested rollback")
                    assert (await read_configuration(context, context.scope)).tenant_id == tenant
                    raise RuntimeError("Outer rollback")
        async def read(tenant):
            async with verified_tenant_transaction(one, a, tenant) as context:
                pids.append((await context.session.execute(text("SELECT pg_backend_pid()"))).scalar_one())
                return (await read_configuration(context, context.scope)).tenant_id
        assert await asyncio.gather(read(ta), read(tb)) == [ta, tb]
        async with single.connect() as db:
            assert (await db.execute(text("SELECT current_setting('fincopilot.user_id',true),current_setting('fincopilot.tenant_id',true)"))).one() == ("", "")
            assert (await db.execute(text("SELECT count(*) FROM app.tenant_settings"))).scalar_one() == 0
        assert len(set(pids)) == 1
    finally:
        await single.dispose()


async def test_database_config_validation_and_immutable_membership_identity(tenant_db, migration_engine):
    _, (a, _, _), (ta, tb) = tenant_db
    for statement, params in [
        ("UPDATE app.tenant_settings SET features=CAST(:value AS jsonb) WHERE tenant_id=:id", {"id": ta, "value": json.dumps({"lending": True})}),
        ("UPDATE app.tenant_settings SET accent_color='url(bad)' WHERE tenant_id=:id", {"id": ta}),
        ("UPDATE app.tenant_memberships SET tenant_id=:other WHERE tenant_id=:id AND user_id=:user", {"other": uuid4(), "id": ta, "user": a.id}),
        ("INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES(:id,:user,'tenant_admin')", {"id": tb, "user": a.id}),
    ]:
        with pytest.raises(DBAPIError):
            with migration_engine.begin() as db:
                db.execute(text(statement), params)


async def test_authenticated_metadata_http_no_enrollment_or_mutation(tenant_db):
    _, (a, b, none), (ta, tb) = tenant_db
    settings = load_settings()
    app = create_app(settings)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = int(time.time())
    def token(user):
        return jwt.encode({"iss": settings.oidc_issuer, "sub": "tenant-"+user.id.hex, "aud": "fincopilot-api", "azp": "fincopilot-bff", "typ": "Bearer", "jti": uuid4().hex, "iat": now, "exp": now+300}, key, algorithm="RS256", headers={"kid": "tenant-test"})
    async with app.router.lifespan_context(app):
        app.state.oidc.keys = {"tenant-test": jwt.PyJWK.from_json(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))}
        app.state.oidc.expires = time.monotonic()+300
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=settings.app_origin) as client:
            path = "/api/v1/tenants/"+str(ta)+"/settings"
            assert (await client.get(path)).status_code == 401
            async def choose(user, tenant):
                client.cookies.clear()
                access = token(user)
                cookie, _ = await app.state.sessions_store.create(access, await app.state.oidc.access(access))
                client.cookies.set("fc_session", cookie)
                session = (await client.get("/api/auth/session")).json()
                response = await client.post("/api/auth/tenant", headers={"Origin": settings.app_origin, "X-CSRF-Token": session["csrf_token"]}, json={"tenant_id": str(tenant), "session_generation": session["session_generation"]})
                assert response.status_code == 200
                selected = response.json()
                return {"X-Tenant-Id": str(tenant), "X-Session-Generation": selected["session_generation"]}
            assert (await client.get(path, headers={"Authorization": "Bearer "+token(a)})).status_code == 401
            headers = await choose(a, ta)
            response = await client.get(path, headers=headers)
            assert response.status_code == 200 and response.json()["brand"]["accent_color"] == "#245cbd"
            assert "oidc" not in response.text and "secret" not in response.text
            assert len((await client.get("/api/v1/tenants")).json()["items"]) == 2
            denied = await choose(b, tb)
            assert (await client.get(path, headers=denied)).status_code == 404
            assert (await client.get("/api/v1/tenants/"+str(tb)+"/settings", headers=denied)).status_code == 200
            client.cookies.clear()
            empty = {"Authorization": "Bearer "+token(none)}
            assert (await client.get("/api/v1/tenants", headers=empty)).json()["items"] == []
            assert (await client.post("/api/v1/tenants", headers=empty, json={"role": "tenant_admin"})).status_code == 405
