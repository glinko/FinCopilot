import time
from uuid import uuid4

import httpx2 as httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from fincopilot_api.database import session_scope
from fincopilot_api.identity import principal_for_identity
from fincopilot_api.settings import load_settings
from fincopilot_api.tenancy import verified_tenant_transaction as tenant_transaction
from fincopilot_api.workspace_authorization import authorize_source, resolve_scope
from fincopilot_api.workspaces import (
    WorkspaceCreate,
    WorkspacePatch,
    create_workspace,
    get_workspace,
    list_workspaces,
    patch_workspace,
)
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

pytestmark = pytest.mark.integration


@pytest.fixture
async def tenants(migration_engine):
    settings = load_settings()
    engine = create_async_engine(
        settings.database_url.get_secret_value(), pool_size=1, max_overflow=0, hide_parameters=True
    )
    factory = async_sessionmaker(engine, expire_on_commit=False)
    subjects = ["p006-" + uuid4().hex for _ in range(2)]
    users = []
    for subject in subjects:
        async with session_scope(factory) as session:
            users.append(await principal_for_identity(session, settings.oidc_issuer, subject, None))
    ta, tb = uuid4(), uuid4()
    with migration_engine.begin() as connection:
        for tenant in [ta, tb]:
            connection.execute(
                text(
                    "INSERT INTO app.tenants(id,slug,display_name) VALUES (:id,:slug,'Synthetic workspace tenant')"
                ),
                {"id": tenant, "slug": "ws-" + tenant.hex},
            )
            for user in users:
                connection.execute(
                    text(
                        "INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES (:tenant,:user,'tenant_admin')"
                    ),
                    {"tenant": tenant, "user": user.id},
                )
    try:
        yield factory, users[0], users[1], subjects, ta, tb
    finally:
        with migration_engine.begin() as connection:
            params = {"a": users[0].id, "b": users[1].id}
            for table in ["business_entities", "memberships"]:
                connection.execute(
                    text(
                        f"DELETE FROM app.{table} WHERE workspace_id IN (SELECT id FROM app.workspaces WHERE owner_user_id IN (:a,:b))"
                    ),
                    params,
                )
            connection.execute(
                text("DELETE FROM app.workspaces WHERE owner_user_id IN (:a,:b)"), params
            )
            connection.execute(
                text("DELETE FROM app.tenant_memberships WHERE user_id IN (:a,:b)"), params
            )
            connection.execute(
                text("DELETE FROM app.tenants WHERE id IN (:a,:b)"), {"a": ta, "b": tb}
            )
            connection.execute(text("DELETE FROM app.users WHERE id IN (:a,:b)"), params)
        await engine.dispose()


async def make_space(factory, user, tenant, kind="business", name="Synthetic workspace"):
    async with tenant_transaction(factory, user, tenant) as context:
        return await create_workspace(context, WorkspaceCreate(name=name, type=kind))


async def test_atomic_creation_types_businesses_and_owner_constraint(tenants):
    factory, a, b, _, ta, tb = tenants
    spaces = [
        await make_space(factory, a, ta, kind)
        for kind in ["personal", "household", "business", "business"]
    ]
    assert len({space.id for space in spaces}) == 4
    assert all(space.role == "Owner" for space in spaces)
    assert spaces[0].business is None and spaces[2].business.verification_status == "unverified"
    with pytest.raises(RuntimeError):
        async with tenant_transaction(factory, a, ta) as context:
            await create_workspace(context, WorkspaceCreate(name="Rollback", type="business"))
            raise RuntimeError("forced rollback")
    with pytest.raises(DBAPIError):
        async with tenant_transaction(factory, a, ta) as context:
            await context.session.execute(
                text(
                    "INSERT INTO app.workspaces(tenant_id,id,owner_user_id,type,name) VALUES (:tenant,:id,:user,'personal','No owner record')"
                ),
                {"tenant": ta, "id": uuid4(), "user": a.id},
            )
    async with tenant_transaction(factory, a, ta) as context:
        assert len((await list_workspaces(context, 100, 0)).items) == 4
        assert (
            await context.session.execute(text("SELECT count(*) FROM app.memberships"))
        ).scalar_one() == 4
    async with tenant_transaction(factory, b, ta) as context:
        assert (await list_workspaces(context, 100, 0)).items == []


async def test_delegated_roles_foreign_ids_and_raw_rls(tenants, migration_engine):
    factory, a, b, _, ta, tb = tenants
    private = await make_space(factory, a, ta, "personal", "Private A")
    business = await make_space(factory, a, ta)
    own = await make_space(factory, b, ta, "household")
    membership_id = uuid4()
    with migration_engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO app.memberships(tenant_id,id,workspace_id,user_id,role) VALUES (:tenant,:id,:workspace,:user,'Accountant')"
            ),
            {"tenant": ta, "id": membership_id, "workspace": business.id, "user": b.id},
        )
    for role in ["Admin", "Member", "Accountant", "Viewer"]:
        with migration_engine.begin() as connection:
            connection.execute(
                text(
                    "UPDATE app.memberships SET role=CAST(:role AS app.workspace_role) WHERE id=:id"
                ),
                {"role": role, "id": membership_id},
            )
        async with tenant_transaction(factory, b, ta) as context:
            assert [item.id for item in (await list_workspaces(context, 100, 0)).items] == [own.id]
            for denied in [private.id, business.id, uuid4()]:
                with pytest.raises(HTTPException) as error:
                    await get_workspace(context, denied)
                assert error.value.status_code == 404
            assert (
                await context.session.execute(
                    text("SELECT id FROM app.workspaces WHERE id=:id"), {"id": business.id}
                )
            ).all() == []
            assert (
                await context.session.execute(
                    text("SELECT id FROM app.business_entities WHERE workspace_id=:id"),
                    {"id": business.id},
                )
            ).all() == []
            assert (
                await context.session.execute(
                    text("UPDATE app.workspaces SET name='Denied' WHERE id=:id RETURNING id"),
                    {"id": business.id},
                )
            ).all() == []
            assert (
                await context.session.execute(
                    text("SELECT role FROM app.memberships WHERE id=:id"), {"id": membership_id}
                )
            ).all() == []


async def test_unified_and_source_scope_are_independent_of_attribution(tenants):
    factory, a, b, _, ta, tb = tenants
    personal = await make_space(factory, a, ta, "personal")
    business = await make_space(factory, a, ta)
    foreign = await make_space(factory, b, ta)
    async with tenant_transaction(factory, a, ta) as context:
        unified = await resolve_scope(context, "unified", None)
        assert set(unified.workspace_ids) == {personal.id, business.id}
        single = await resolve_scope(context, "workspace", [business.id])
        authorize_source(context, single, business.id)
        with pytest.raises(HTTPException):
            authorize_source(context, single, personal.id)
        authorize_source(context, unified, personal.id)
        with pytest.raises(HTTPException) as error:
            await resolve_scope(context, "unified", [business.id, foreign.id])
        assert error.value.status_code == 404


async def test_pool_context_clears_after_commit_and_rollback(tenants):
    factory, a, b, _, ta, tb = tenants
    await make_space(factory, a, ta)
    await make_space(factory, b, ta)
    async with tenant_transaction(factory, a, ta) as context:
        pid = (await context.session.execute(text("SELECT pg_backend_pid()"))).scalar_one()
        assert len((await list_workspaces(context, 100, 0)).items) == 1
    for user in [b, a, b]:
        async with session_scope(factory) as session:
            assert (await session.execute(text("SELECT pg_backend_pid()"))).scalar_one() == pid
            assert (
                await session.execute(text("SELECT app.authenticated_user_id()"))
            ).scalar_one() is None
            assert (
                await session.execute(text("SELECT count(*) FROM app.workspaces"))
            ).scalar_one() == 0
        with pytest.raises(RuntimeError):
            async with tenant_transaction(factory, user, ta) as context:
                rows = await list_workspaces(context, 100, 0)
                assert len(rows.items) == 1
                raise RuntimeError("synthetic abort")
    async with session_scope(factory) as session:
        assert (
            await session.execute(text("SELECT app.authenticated_user_id()"))
        ).scalar_one() is None


async def test_runtime_cannot_escalate_owner_role_type_or_delete(tenants):
    factory, a, b, _, ta, tb = tenants
    own, foreign = await make_space(factory, a, ta), await make_space(factory, b, ta)
    operations = [
        (
            "UPDATE app.workspaces SET owner_user_id=:user WHERE id=:id",
            {"id": own.id, "user": b.id},
        ),
        ("UPDATE app.workspaces SET type='personal' WHERE id=:id", {"id": own.id}),
        ("DELETE FROM app.workspaces WHERE id=:id", {"id": own.id}),
        ("UPDATE app.memberships SET role='Admin' WHERE workspace_id=:id", {"id": own.id}),
        (
            "INSERT INTO app.memberships(tenant_id,id,workspace_id,user_id,role) VALUES (:tenant,:id,:workspace,:user,'Owner')",
            {"tenant": ta, "id": uuid4(), "workspace": foreign.id, "user": a.id},
        ),
    ]
    for sql, params in operations:
        with pytest.raises(DBAPIError):
            async with tenant_transaction(factory, a, ta) as context:
                await context.session.execute(text(sql), params)
    async with tenant_transaction(factory, a, ta) as context:
        flags = (
            await context.session.execute(
                text(
                    "SELECT current_user,rolsuper,rolbypassrls FROM pg_roles WHERE rolname=current_user"
                )
            )
        ).one()
        assert tuple(flags) == ("fincopilot_app", False, False)
        assert (await get_workspace(context, own.id)).role == "Owner"
        for table in ["workspaces", "memberships", "business_entities"]:
            assert tuple(
                (
                    await context.session.execute(
                        text(
                            "SELECT relrowsecurity,relforcerowsecurity FROM pg_class WHERE oid=CAST(:table AS regclass)"
                        ),
                        {"table": "app." + table},
                    )
                ).one()
            ) == (True, True)


async def test_patch_version_is_atomic_and_rejects_stale_update(tenants):
    factory, a, _, _, ta, tb = tenants
    own = await make_space(factory, a, ta)
    async with tenant_transaction(factory, a, ta) as context:
        changed = await patch_workspace(
            context,
            own.id,
            WorkspacePatch(
                version=1,
                name="Renamed",
                business={"legal_name": "Synthetic LLC", "entity_type": "llc"},
            ),
        )
        assert changed.version == 2 and changed.business.legal_name == "Synthetic LLC"
    with pytest.raises(HTTPException) as error:
        async with tenant_transaction(factory, a, ta) as context:
            await patch_workspace(context, own.id, WorkspacePatch(version=1, name="Lost update"))
    assert error.value.status_code == 409
    async with tenant_transaction(factory, a, ta) as context:
        assert (await get_workspace(context, own.id)).name == "Renamed"


async def test_actual_http_auth_csrf_validation_and_cross_user_metadata(tenants, monkeypatch):
    factory, a, b, subjects, ta, tb = tenants
    own, foreign = await make_space(factory, a, ta), await make_space(factory, b, ta)
    settings = load_settings()
    from fincopilot_api.app import create_app

    app = create_app(settings)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = int(time.time())
    token_id = uuid4().hex
    token = jwt.encode(
        {
            "iss": settings.oidc_issuer,
            "sub": subjects[0],
            "aud": "fincopilot-api",
            "azp": "fincopilot-bff",
            "typ": "Bearer",
            "jti": token_id,
            "iat": now,
            "exp": now + 300,
        },
        key,
        algorithm="RS256",
        headers={"kid": "test"},
    )
    async with app.router.lifespan_context(app):
        app.state.oidc.keys = {
            "test": jwt.PyJWK.from_json(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
        }
        app.state.oidc.expires = time.monotonic() + 300
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url=settings.app_origin
        ) as client:
            assert (await client.get("/api/v1/workspaces")).status_code == 401
            headers = {"Authorization": "Bearer " + token}
            assert (
                await client.get(
                    "/api/v1/workspaces",
                    headers={**headers, "X-Tenant-Id": str(ta), "X-Session-Generation": "f" * 64},
                )
            ).status_code == 401
            cookie, _ = await app.state.sessions_store.create(
                token, await app.state.oidc.access(token)
            )
            client.cookies.set("fc_session", cookie)
            initial = (await client.get("/api/auth/session")).json()
            selected = await client.post(
                "/api/auth/tenant",
                headers={"Origin": settings.app_origin, "X-CSRF-Token": initial["csrf_token"]},
                json={"tenant_id": str(ta), "session_generation": initial["session_generation"]},
            )
            assert selected.status_code == 200
            active = selected.json()
            headers = {
                "X-Tenant-Id": str(ta),
                "X-Session-Generation": active["session_generation"],
                "Origin": settings.app_origin,
                "X-CSRF-Token": active["csrf_token"],
            }
            response = await client.get("/api/v1/workspaces", headers=headers)
            assert [item["id"] for item in response.json()["items"]] == [str(own.id)]
            for workspace_id in [foreign.id, uuid4()]:
                denied = await client.get(
                    "/api/v1/workspaces/" + str(workspace_id), headers=headers
                )
                assert denied.status_code == 404 and foreign.name not in denied.text
                assert (
                    await client.patch(
                        "/api/v1/workspaces/" + str(workspace_id),
                        headers=headers,
                        json={"version": 1, "name": "Denied"},
                    )
                ).status_code == 404
            assert (
                await client.get(
                    "/api/v1/workspaces/scope",
                    headers=headers,
                    params=[
                        ("mode", "unified"),
                        ("workspace_id", str(own.id)),
                        ("workspace_id", str(foreign.id)),
                    ],
                )
            ).status_code == 404
            for extra in [{"role": "Owner"}, {"owner_user_id": str(b.id)}, {"type": "unified"}]:
                assert (
                    await client.post(
                        "/api/v1/workspaces",
                        headers=headers,
                        json={"name": "Test", "type": "personal", **extra},
                    )
                ).status_code == 422
            assert (
                await client.post(
                    "/api/v1/workspaces", json={"name": "No CSRF", "type": "personal"}
                )
            ).status_code == 403
            session = (await client.get("/api/auth/session")).json()
            assert (
                await client.post(
                    "/api/v1/workspaces",
                    headers={**headers, "X-CSRF-Token": session["csrf_token"]},
                    json={"name": "CSRF authorized", "type": "household"},
                )
            ).status_code == 201
            pair = {
                "personal": {"name": "Synthetic personal", "type": "personal"},
                "business": {"name": "Synthetic business", "type": "business"},
            }
            assert (await client.post("/api/v1/workspaces/pair", json=pair)).status_code == 403
            before = (await client.get("/api/v1/workspaces", headers=headers)).json()["items"]
            assert (
                await client.post(
                    "/api/v1/workspaces/pair",
                    headers=headers,
                    json={**pair, "business": {**pair["business"], "type": "personal"}},
                )
            ).status_code == 422
            assert (await client.get("/api/v1/workspaces", headers=headers)).json()[
                "items"
            ] == before
            created = await client.post("/api/v1/workspaces/pair", headers=headers, json=pair)
            assert created.status_code == 201
            assert [item["type"] for item in created.json()] == ["personal", "business"]
            assert all(
                item["tenant_id"] == str(ta) and item["role"] == "Owner" for item in created.json()
            )
            listed = (await client.get("/api/v1/workspaces", headers=headers)).json()["items"]
            assert {item["id"] for item in created.json()} <= {item["id"] for item in listed}
            from fincopilot_api import workspace_routes

            original = workspace_routes.create_workspace
            calls = 0

            async def fail_second(context, value):
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise RuntimeError("synthetic second workspace failure")
                return await original(context, value)

            with monkeypatch.context() as patch:
                patch.setattr(workspace_routes, "create_workspace", fail_second)
                failure = await client.post(
                    "/api/v1/workspaces/pair",
                    headers=headers,
                    json={
                        "personal": {"name": "Rollback personal", "type": "personal"},
                        "business": {"name": "Rollback business", "type": "business"},
                    },
                )
                assert failure.status_code == 500
            assert (await client.get("/api/v1/workspaces", headers=headers)).json()[
                "items"
            ] == listed
            await app.state.sessions_store.logout(
                cookie, await app.state.sessions_store.get("session", cookie)
            )
            await app.state.cache.delete(app.state.sessions_store.key("revoked", token_id))


async def test_same_actor_two_tenants_scopes_counts_objects_and_mutations(tenants):
    from fincopilot_api.tenancy import TenantAccessDenied

    factory, a, b, _, ta, tb = tenants
    left = await make_space(factory, a, ta, "personal", "Only tenant A")
    right = await make_space(factory, a, tb, "business", "Only tenant B")
    private_b = await make_space(factory, b, tb, "personal", "Another owner's private data")
    async with tenant_transaction(factory, a, ta) as context:
        scope_a = await resolve_scope(context, "unified", None)
        assert scope_a.workspace_ids == (left.id,)
        assert [w.id for w in (await list_workspaces(context, 1, 0)).items] == [left.id]
        assert not (await list_workspaces(context, 1, 0)).has_more
        for foreign in (right, private_b):
            with pytest.raises(HTTPException):
                await get_workspace(context, foreign.id)
            with pytest.raises(HTTPException):
                await patch_workspace(
                    context, foreign.id, WorkspacePatch(version=1, name="Forbidden")
                )
        with pytest.raises(HTTPException):
            await resolve_scope(context, "unified", [left.id, right.id])
    async with tenant_transaction(factory, a, tb) as context:
        assert [w.id for w in (await list_workspaces(context, 100, 0)).items] == [right.id]
        with pytest.raises(TenantAccessDenied):
            authorize_source(context, scope_a, left.id)
    with pytest.raises(TenantAccessDenied):
        await list_workspaces(context, 100, 0)


async def test_compound_foreign_keys_immutable_roots_and_no_implicit_enrollment(
    tenants, migration_engine
):
    factory, a, b, _, ta, tb = tenants
    own = await make_space(factory, a, ta)
    other = await make_space(factory, a, tb)
    # Trusted fixture writes prove constraints independently from service/RLS.
    for sql, params in [
        (
            "INSERT INTO app.memberships(tenant_id,id,workspace_id,user_id,role) VALUES (:tenant,:id,:workspace,:user,'Viewer')",
            {"tenant": tb, "id": uuid4(), "workspace": own.id, "user": b.id},
        ),
        (
            "INSERT INTO app.business_entities(tenant_id,id,workspace_id) VALUES (:tenant,:id,:workspace)",
            {"tenant": ta, "id": uuid4(), "workspace": other.id},
        ),
        ("UPDATE app.workspaces SET tenant_id=:tenant WHERE id=:id", {"tenant": tb, "id": own.id}),
        (
            "UPDATE app.memberships SET tenant_id=:tenant WHERE workspace_id=:id",
            {"tenant": tb, "id": own.id},
        ),
        (
            "UPDATE app.business_entities SET tenant_id=:tenant WHERE workspace_id=:id",
            {"tenant": tb, "id": own.id},
        ),
    ]:
        with pytest.raises(DBAPIError):
            with migration_engine.begin() as db:
                db.execute(text(sql), params)
    with migration_engine.begin() as db:
        orphan = uuid4()
        db.execute(
            text(
                "INSERT INTO app.users(id,oidc_issuer,oidc_subject) VALUES (:id,'https://unrelated.invalid',:subject)"
            ),
            {"id": orphan, "subject": orphan.hex},
        )
    try:
        with pytest.raises(DBAPIError):
            with migration_engine.begin() as db:
                db.execute(
                    text(
                        "INSERT INTO app.memberships(tenant_id,id,workspace_id,user_id,role) VALUES (:tenant,:id,:workspace,:user,'Viewer')"
                    ),
                    {"tenant": ta, "id": uuid4(), "workspace": own.id, "user": orphan},
                )
    finally:
        with migration_engine.begin() as db:
            db.execute(text("DELETE FROM app.users WHERE id=:id"), {"id": orphan})


async def test_legacy_financial_paths_are_unavailable_at_current_runtime_role(
    tenants, migration_engine
):
    factory, a, _, _, ta, tb = tenants
    own = await make_space(factory, a, ta)
    async with tenant_transaction(factory, a, ta) as context:
        assert (
            await context.session.execute(
                text("SELECT to_regprocedure('app.finance_connection(uuid,text)') IS NULL")
            )
        ).scalar_one()
        assert not (
            await context.session.execute(
                text(
                    "SELECT has_function_privilege(current_user,'app.finance_require_owner(uuid)','EXECUTE')"
                )
            )
        ).scalar_one()
    with pytest.raises(DBAPIError):
        async with tenant_transaction(factory, a, ta) as context:
            await context.session.execute(
                text("SELECT app.finance_connection(:ws,'blocked')"), {"ws": own.id}
            )
    # A global user GUC alone cannot reveal workspace/derived finance metadata.
    async with session_scope(factory) as db:
        async with db.begin():
            await db.execute(
                text("SELECT set_config('fincopilot.user_id',:user,true)"), {"user": str(a.id)}
            )
            for table in [
                "workspaces",
                "memberships",
                "business_entities",
                "connections",
                "accounts",
                "transactions",
                "transaction_versions",
                "allocation_sets",
                "transaction_allocations",
                "classifications",
                "balance_snapshots",
            ]:
                assert (
                    await db.execute(text(f"SELECT count(*) FROM app.{table}"))
                ).scalar_one() == 0


async def test_membership_revocation_serializes_with_workspace_write(tenants, migration_engine):
    import asyncio

    factory, a, _, _, ta, _ = tenants
    entered, release = asyncio.Event(), asyncio.Event()

    async def writer():
        async with tenant_transaction(factory, a, ta) as context:
            entered.set()
            await release.wait()
            await create_workspace(
                context, WorkspaceCreate(name="Ordered before revocation", type="personal")
            )

    def revoke():
        with migration_engine.begin() as db:
            db.execute(
                text(
                    "UPDATE app.tenant_memberships SET status='revoked' WHERE tenant_id=:tenant AND user_id=:user"
                ),
                {"tenant": ta, "user": a.id},
            )

    task = asyncio.create_task(writer())
    await asyncio.wait_for(entered.wait(), 3)
    revocation = asyncio.create_task(asyncio.to_thread(revoke))
    try:
        await asyncio.sleep(0.1)
        assert not revocation.done()
    finally:
        release.set()
    await asyncio.wait_for(task, 5)
    await asyncio.wait_for(revocation, 5)
    from fincopilot_api.tenancy import TenantAccessDenied

    with pytest.raises(TenantAccessDenied):
        async with tenant_transaction(factory, a, ta):
            pytest.fail("Revoked member obtained workspace context")
