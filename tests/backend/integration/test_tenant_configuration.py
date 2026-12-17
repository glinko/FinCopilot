"""Restricted PostgreSQL P2-49 publication, policy and authority fences."""

import asyncio
import json
from uuid import uuid4

import pytest
from fincopilot_api import public_brand as brand
from fincopilot_api.database import session_scope
from fincopilot_api.platform_management import ManagementConflict
from fincopilot_api.tenancy import verified_tenant_transaction
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_platform_management import bind, browser, browser_headers, enroll, manual
from test_public_brand import auth, command, payload, read, write
from test_public_brand import management_db as management_db
from test_public_brand import portal as portal
from test_public_brand import tenant_db as tenant_db

pytestmark = pytest.mark.integration


def snapshot(mode="open_customer", dashboard=True, **fields):
    return {
        "brand": payload(
            enrollment_mode=mode, allowed_methods=["username_password"], **fields
        ).model_dump(mode="json"),
        "capabilities": {
            "customer_registration": mode != "closed",
            "dashboard_analytics": dashboard,
        },
    }


def change(view, action, **fields):
    return {
        "action": action,
        "reason": "recovery" if action == "restore" else "policy",
        "proof": view["proof"],
        "expected_revision": view["publication_revision"],
        "draft_revision": view["draft_revision"],
        "tenant_revision": view["tenant_revision"],
        "request_id": str(uuid4()),
        **fields,
    }


@pytest.fixture
async def config(management_db):
    db = management_db
    db.actor = db.users[2]
    db.target = db.tenants[0]
    db.grant = enroll(db, db.actor, capability="configuration_publish", tenant=db.target)
    return db


async def run(db, value=None, *, actor=None, tenant=None):
    async with session_scope(db.factory) as s, s.begin():
        await bind(s, actor or db.actor)
        return await s.scalar(
            text("SELECT app.tenant_configuration(:t,CAST(:p AS jsonb))"),
            {"t": tenant or db.target, "p": json.dumps(value or {})},
        )


async def denied(op, state="42501"):
    with pytest.raises(DBAPIError) as caught:
        await op
    assert caught.value.orig.sqlstate == state


async def dashboard(db):
    async with verified_tenant_transaction(db.factory, db.users[0], db.target) as context:
        return await context.session.scalar(text("SELECT app.tenant_dashboard_enabled()"))


async def publish(db, s):
    await run(db, change(await run(db), "save", snapshot=s))
    cmd = change(await run(db), "publish")
    assert await run(db, cmd) == await run(db, cmd)
    return await run(db)


async def test_private_preview_and_safe_versioned_publish_restore(config):
    db = config
    initial = await run(db)
    assert initial["current"] is None and not initial["history"] and await dashboard(db)
    preview = await run(db, change(initial, "preview", snapshot=snapshot()))
    assert preview["preview"] == snapshot() and preview["expires_at"]
    assert initial == await run(db)
    with pytest.raises(DBAPIError):
        await read(db, db.target)
    first = await publish(db, snapshot())
    assert first["current"] == snapshot() and first["draft"] is None
    public = await read(db, db.target)
    assert public.display_name == "Published Harbor" and public.policy_revision == 1
    assert not (
        {"documents", "draft", "proof", "ceiling", "capabilities"} & public.model_dump().keys()
    )
    intent = await auth(db, db.target, purpose="register")
    second = await publish(db, snapshot("closed", False, display_name="Changed"))
    assert not await dashboard(db)
    with pytest.raises(brand.BrandUnavailable):
        await auth(db, db.target, purpose="register")
    cmd = change(second, "restore", restore_revision=1)
    assert (await run(db, cmd))["revision"] == 3 and await dashboard(db)
    assert await run(db, cmd) == await run(db, cmd)
    restored = await run(db)
    assert [r["revision"] for r in restored["history"]] == [3, 2, 1]
    assert restored["current"] == first["current"]
    async with session_scope(db.factory) as s, s.begin():
        with pytest.raises(brand.BrandChanged):
            await brand.revalidate_auth_binding(s, intent)


async def test_exact_target_and_draft_conflicts(config):
    db = config
    await denied(run(db, actor=db.users[0]))
    await denied(run(db, tenant=db.tenants[1]))
    initial = await run(db)
    cmd = change(initial, "save", snapshot=snapshot())
    a, b = await asyncio.gather(run(db, cmd), run(db, cmd))
    assert a == b
    await denied(run(db, {**cmd, "reason": "branding"}), "40001")
    draft = await run(db)
    assert draft["current"] is None and draft["draft"] == snapshot()
    competing = await asyncio.gather(
        run(db, change(draft, "publish")), run(db, change(draft, "publish")), return_exceptions=True
    )
    assert sum(isinstance(v, dict) for v in competing) == 1
    loser = next(v for v in competing if isinstance(v, DBAPIError))
    assert loser.orig.sqlstate == "40001"
    with pytest.raises(ManagementConflict):
        await write(db, db.actor, db.target, command(expected=1))


async def test_ceiling_restrictions_restore_and_direct_acl(config):
    db = config
    first = await publish(db, snapshot())
    with pytest.raises(DBAPIError):
        with db.migration_engine.begin() as c:
            c.execute(
                text("INSERT INTO app.configuration_ceiling VALUES(:t,1,false,false)"),
                {"t": db.target},
            )
    closed = await publish(db, snapshot("closed", True))
    assert await dashboard(db)
    with db.migration_engine.begin() as c:
        c.execute(
            text("INSERT INTO app.configuration_ceiling VALUES(:t,1,false,false)"), {"t": db.target}
        )
    assert not await dashboard(db)
    await denied(run(db, change(closed, "restore", restore_revision=1)), "40001")
    now = await run(db)
    assert now["proof"] != first["proof"]
    await denied(run(db, change(now, "restore", restore_revision=1)))
    await denied(run(db, change(now, "save", snapshot=snapshot("closed", True))))
    await publish(db, snapshot("closed", False))
    for sql in [
        "SELECT * FROM app.configuration_journal",
        "SELECT * FROM app.configuration_ceiling",
        "SELECT app.public_brand_commit(NULL,NULL,NULL,NULL,NULL)",
    ]:
        async with session_scope(db.factory) as s, s.begin():
            await denied(s.execute(text(sql)))


async def test_db_rejects_unsafe_snapshot_and_forged_capabilities(config):
    db = config
    start = await run(db)
    for field, invalid in [
        ("brand", {"logo_asset": "https://example.invalid/logo"}),
        ("brand", {"display_name": "<script>"}),
        ("brand", {"allowed_methods": ["google"]}),
        ("brand", {"accent_color": "#f6f8fb"}),
        ("brand", {"support_path": "javascript:alert(0)"}),
        ("capabilities", {"customer_registration": False}),
        ("capabilities", {"provider": True}),
        ("capabilities", {"dashboard_analytics": "true"}),
        ("capabilities", {"mode": "MODERN"}),
    ]:
        s = snapshot()
        s[field].update(invalid)
        await denied(run(db, change(start, "save", snapshot=s)), "23514")
    assert start == await run(db)


async def test_revocation_fences_draft_and_retry(config):
    db = config
    cmd = change(await run(db), "save", snapshot=snapshot())
    await run(db, cmd)
    stale = change(await run(db), "publish")
    manual(db, "revoke", {"grant_id": db.grant["grant_id"], "expected_revision": 1})
    await denied(run(db, cmd))
    enroll(db, db.actor, capability="configuration_publish", tenant=db.target, expected=2)
    await denied(run(db, cmd), "40001")
    await denied(run(db, stale), "40001")
    now = await run(db)
    assert now["draft"] is None
    await denied(run(db, change(now, "publish")), "40001")


async def test_http_configuration_session_and_documents(config):
    db = config
    path = f"/api/v1/platform-management/tenants/{db.target}/configuration"
    async with browser(db, db.actor) as view:
        h = browser_headers(view.proof)
        response = await view.client.get(path, headers=h)
        assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
        assert response.json()["documents"]["terms"]["version"] == 2
        cmd = change(response.json(), "save", snapshot=snapshot())
        for key, value, status in (
            ("Origin", "https://other.invalid", 403),
            ("X-CSRF-Token", "wrong", 403),
            ("X-Session-Generation", "0" * 64, 409),
        ):
            assert (
                await view.client.post(path, headers={**h, key: value}, json=cmd)
            ).status_code == status
        assert (await view.client.post(path, headers=h, json=cmd)).status_code == 200
        assert (
            await view.client.post(path, headers=h, json={**cmd, "terms": {"version": 1}})
        ).status_code == 422


async def test_live_agreement_drift_blocks_even_prepared_publish(config, monkeypatch):
    from fincopilot_api import tenant_configuration_routes as routes

    db = config
    await run(db, change(await run(db), "save", snapshot=snapshot()))
    cmd = change(await run(db), "publish")
    changed = routes.documents()
    changed.terms.digest = "0" * 64
    monkeypatch.setattr(routes, "documents", lambda: changed)
    path = f"/api/v1/platform-management/tenants/{db.target}/configuration"
    async with browser(db, db.actor) as view:
        response = await view.client.post(path, headers=browser_headers(view.proof), json=cmd)
        assert response.status_code == 503
    after = await run(db)
    assert after["current"] is None and after["draft"] == snapshot()


async def test_governed_restore_quarantine_does_not_revive_entitlements(config):
    db = config
    original = await publish(db, snapshot())
    assert await dashboard(db)
    stale = await auth(db, db.target, purpose="register")
    await run(db, change(original, "save", snapshot=snapshot("invite_only")))
    async with session_scope(db.factory) as runtime, runtime.begin():
        await denied(runtime.execute(text("SELECT app.platform_management_restore_quarantine()")))
    with db.migration_engine.begin() as conn:
        for _ in range(2):
            conn.execute(text("SELECT app.platform_management_restore_quarantine()"))
        assert (
            conn.scalar(
                text(
                    "SELECT count(*) FROM app.public_brand_publications WHERE tenant_id=:t AND recovery_withdrawal"
                ),
                {"t": db.target},
            )
            == 1
        )
    assert not await dashboard(db)
    async with verified_tenant_transaction(db.factory, db.users[0], db.tenants[1]) as other:
        assert await other.session.scalar(text("SELECT app.tenant_dashboard_enabled()"))
    await denied(run(db))
    with pytest.raises(brand.BrandUnavailable):
        await auth(db, db.target, purpose="register")
    enroll(db, db.actor, capability="configuration_publish", tenant=db.target, expected=2)
    restored = await run(db)
    assert restored["current"] is None and restored["draft"] is None
    assert restored["publication_revision"] == 2 and not any(restored["ceiling"].values())
    await denied(run(db, change(restored, "restore", restore_revision=1)))
    with db.migration_engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE app.configuration_ceiling SET revision=revision+1,customer_registration=true WHERE tenant_id=:t"
            ),
            {"t": db.target},
        )
    renewed = await publish(db, snapshot("invite_only", False))
    assert renewed["publication_revision"] == 3 and not await dashboard(db)
    async with session_scope(db.factory) as s, s.begin():
        with pytest.raises(brand.BrandChanged):
            await brand.revalidate_auth_binding(s, stale)
