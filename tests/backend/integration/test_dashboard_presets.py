"""P2-50 exact tenant, member and publication evidence on the restricted runtime."""

import asyncio
import json
from uuid import uuid4

import pytest
from fincopilot_api.tenancy import verified_tenant_transaction
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_browser_tenants import browser, headers, select, session
from test_tenancy import tenant_db as tenant_db

pytestmark = pytest.mark.integration
PATH = "/api/v1/dashboard-presets"


def layout(template="overview"):
    return {
        "density": "standard",
        "template": template,
        "widgets": [
            {"key": "financial_metrics", "visible": True},
            {"key": "safe_to_spend", "visible": template != "review_focus"},
            {"key": "insights", "visible": template != "cash_focus"},
        ],
    }


def request(view, action, **fields):
    return {
        "request_id": str(uuid4()),
        "proof": view["proof"],
        "expected_revision": view["revision"],
        "draft_revision": view["draft_revision"],
        "action": action,
        **fields,
    }


def navigation(view, expanded, active_tool=None):
    return {
        "schema_version": 1,
        "request_id": str(uuid4()),
        "proof": view["proof"],
        "expected_revision": view["revision"],
        "expanded": expanded,
        "active_tool": active_tool,
    }


async def run(db, p=None, nav=False, user=1, tenant=1):
    factory, users, tenants = db
    async with verified_tenant_transaction(factory, users[user], tenants[tenant]) as ctx:
        return await ctx.session.scalar(
            text("SELECT app.dashboard_contract(:nav,CAST(:p AS jsonb))"),
            {"nav": nav, "p": json.dumps(p or {})},
        )


async def denied(op, state="42501"):
    with pytest.raises(DBAPIError) as failure:
        await op
    assert failure.value.orig.sqlstate == state


async def publish(db, preset):
    view = await run(db)
    await run(db, request(view, "save", preset=preset))
    cmd = request(await run(db), "publish")
    assert await run(db, cmd) == await run(db, cmd)
    return await run(db)


async def test_tenant_only_drafts_and_synthetic_preview(tenant_db):
    db = tenant_db
    initial = await run(db)
    assert initial["effective"] == layout() and initial["can_edit"] and not initial["fallback"]
    preset = layout("custom")
    preset["widgets"].reverse()
    check = await run(db, request(initial, "preview", preset=preset))
    assert check["preview"] == preset and check["expires_at"]
    assert initial == await run(db)
    cmd = request(initial, "save", preset=preset)
    await denied(run(db, cmd, user=0))
    await denied(run(db, cmd, user=0, tenant=0), "40001")
    a, b = await asyncio.gather(run(db, cmd), run(db, cmd))
    assert a == b and a["revision"] == 0
    saved = await run(db)
    ordinary = await run(db, user=0)
    assert saved["draft"] == preset and saved["effective"] == layout()
    assert (
        ordinary["draft"] is None and ordinary["draft_revision"] == 0 and not ordinary["can_edit"]
    )
    await run(db, request(saved, "publish"))
    reader = await run(db, user=0)
    assert reader["effective"] == preset and reader["history"] == []
    assert (await run(db, user=0, tenant=0))["effective"] == layout()


async def test_publish_conflict_and_versioned_restore(tenant_db):
    db = tenant_db
    await publish(db, layout("cash_focus"))
    await run(db, request(await run(db), "save", preset=layout("review_focus")))
    view = await run(db)
    results = await asyncio.gather(
        *(run(db, request(view, "publish")) for _ in range(2)), return_exceptions=True
    )
    assert sum(isinstance(v, dict) for v in results) == 1
    assert next(v for v in results if isinstance(v, DBAPIError)).orig.sqlstate == "40001"
    current = await run(db)
    await run(db, request(current, "restore", restore_revision=1))
    restored = await run(db)
    assert restored["effective"] == layout("cash_focus")
    assert [h["revision"] for h in restored["history"]] == [3, 2, 1]
    await denied(run(db, request(current, "restore", restore_revision=1)), "40001")


async def test_acl_unknown_code_and_unreleased_widget_are_closed(tenant_db):
    db = tenant_db
    view = await run(db)
    for patch in [
        {"template": "run_sql"},
        {"mode": "MODERN"},
        {"formula": "a+b"},
        {"density": "custom"},
        {"provider": True},
        {"widgets": []},
        {"widgets": layout()["widgets"][:1] * 3},
        {"widgets": [{"key": "lending", "visible": True}, *layout()["widgets"][1:]]},
    ]:
        await denied(run(db, request(view, "save", preset={**layout(), **patch})), "23514")
    assert view == await run(db)
    for table in ["dashboard_journal", "dashboard_navigation", "dashboard_recovery"]:
        async with verified_tenant_transaction(db[0], db[1][1], db[2][1]) as ctx:
            await denied(ctx.session.execute(text(f"SELECT * FROM app.{table}")))


async def test_navigation_personal_scope_and_disabled_tools(tenant_db):
    db = tenant_db
    admin = await run(db, nav=True)
    assert admin["expanded"] == ["tenant_admin"]
    assert [t["key"] for t in admin["tools"] if t["available"]] == [
        "admin_dashboard",
        "members",
        "dashboard_presets",
        "account_dashboard",
        "transaction_dashboard",
    ]
    assert len(admin["tools"]) == 6 and admin["tools"][0]["key"] == "admin_dashboard"
    ordinary = await run(db, nav=True, user=0)
    assert ordinary["expanded"] == ordinary["tools"] == []
    await denied(run(db, navigation(ordinary, ["tenant_admin"]), True, user=0), "23514")
    await denied(
        run(db, navigation(admin, ["tenant_admin"], "statistics_dashboard"), True), "23514"
    )
    cmd = navigation(admin, ["account_reviewer", "transaction_analyst"], "members")
    result = await run(db, cmd, True)
    assert result["expanded"] == cmd["expanded"] and result["active_tool"] == "members"
    assert await run(db, cmd, True) == result == await run(db, nav=True)
    assert await run(db, nav=True, user=0) == ordinary
    await denied(run(db, navigation(admin, []), True), "40001")
    await denied(run(db, {**cmd, "schema_version": 2}, True), "23514")


async def test_capability_loss_regrant_and_recovery_cannot_revive_layout(
    tenant_db, migration_engine
):
    db = tenant_db
    published = await publish(db, layout("cash_focus"))
    nav = await run(db, nav=True)
    await run(db, navigation(nav, ["transaction_analyst"], "members"), True)
    target = db[2][1]
    with migration_engine.begin() as conn:
        conn.execute(
            text("INSERT INTO app.configuration_ceiling VALUES(:t,1,true,false)"), {"t": target}
        )
    off_nav = await run(db, nav=True)
    assert not next(t["available"] for t in off_nav["tools"] if t["key"] == "dashboard_presets")
    await denied(run(db, navigation(off_nav, [], "dashboard_presets"), True), "23514")
    off = await run(db)
    assert off["fallback"] and off["effective"] is None and not off["analytics_enabled"]
    await denied(run(db, request(off, "save", preset=layout())))
    with migration_engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE app.configuration_ceiling SET revision=revision+1,dashboard_analytics=true WHERE tenant_id=:t"
            ),
            {"t": target},
        )
    again = await run(db)
    assert again["effective"] == layout() and again["fallback"] and again["history"] == []
    assert (await run(db, nav=True))["active_tool"] is None
    await denied(run(db, request(again, "restore", restore_revision=1)))
    await denied(run(db, request(published, "save", preset=layout())), "40001")
    await publish(db, layout("review_focus"))
    with migration_engine.begin() as conn:
        conn.execute(text("SELECT app.platform_management_restore_quarantine()"))
        conn.execute(text("SELECT app.platform_management_restore_quarantine()"))
    recovered = await run(db)
    assert recovered["effective"] is None and recovered["history"] == []


async def test_browser_generation_selector_and_csrf(tenant_db):
    target = tenant_db[2][0]
    async with browser(tenant_db) as (_, client, _, _):
        assert (await select(client, target)).status_code == 200
        h = headers(await session(client), target)
        for path in [PATH, PATH + "/navigation"]:
            stale = {**h, "X-Session-Generation": "0" * 64}
            assert (await client.get(path, headers=stale)).status_code == 409
            response = await client.get(path, headers=h)
            assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
            view = response.json()
            cmd = request(view, "save", preset=layout()) if path == PATH else navigation(view, [])
            for key, value, status in [
                ("Origin", "https://other.invalid", 403),
                ("X-CSRF-Token", "invalid", 403),
                ("X-Session-Generation", "0" * 64, 409),
            ]:
                assert (
                    await client.post(path, json=cmd, headers={**h, key: value})
                ).status_code == status
            assert (await client.post(path, json=cmd, headers=h)).status_code == 200


async def test_exact_tenant_statistics_navigation_cannot_survive_revocation(
    tenant_db, migration_engine
):
    db = tenant_db
    actor = db[1][0].id
    tenant = db[2][1]

    async def tools():
        return await run(db, nav=True, user=0)

    assert (await tools())["tools"] == []
    other = await run(db, nav=True, user=0, tenant=0)
    try:
        with migration_engine.begin() as conn:
            receipt = conn.scalar(
                text("SELECT app.operations_enroll(CAST(:scope AS jsonb))"),
                {
                    "scope": json.dumps(
                        {
                            "capability": "statistics_read",
                            "scope_kind": "tenant",
                            "tenant_id": str(tenant),
                            "user_id": str(actor),
                            "expected_revision": 0,
                        }
                    )
                },
            )
        scoped = await tools()
        assert scoped["tools"] == [
            {"profile": "statistics_analyst", "key": "statistics_dashboard", "available": True}
        ]
        assert await run(db, nav=True, user=0, tenant=0) == other
        await denied(
            run(db, navigation(scoped, [], "transaction_dashboard"), True, user=0), "23514"
        )
        saved = await run(
            db, navigation(scoped, ["statistics_analyst"], "statistics_dashboard"), True, user=0
        )
        assert saved["active_tool"] == "statistics_dashboard"
        with migration_engine.begin() as conn:
            conn.execute(
                text("SELECT app.operations_revoke(CAST(:scope AS jsonb))"),
                {"scope": json.dumps({"grant_id": receipt["grant_id"], "expected_revision": 1})},
            )
        revoked = await tools()
        assert revoked["expanded"] == revoked["tools"] == [] and revoked["active_tool"] is None
        await denied(run(db, navigation(saved, [], "statistics_dashboard"), True, user=0), "23514")
    finally:
        with migration_engine.begin() as conn:
            conn.execute(
                text("DELETE FROM app.operations_grants WHERE tenant_id=:t AND user_id=:u"),
                {"t": tenant, "u": actor},
            )
