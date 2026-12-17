"""Real restricted-role checks for isolated private branding and history."""

import asyncio
import json

import pytest
from fincopilot_api.organization_settings import OrganizationSettingsChange, execute
from fincopilot_api.tenancy import verified_tenant_transaction
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_browser_tenants import browser, headers, select, session
from test_tenancy import tenant_db as tenant_db

pytestmark = pytest.mark.integration
PATH = "/api/v1/organization-settings"
ACTIVITY = "/api/v1/organization-activity"


def context(db, user=1, tenant=1):
    return verified_tenant_transaction(db[0], db[1][user], db[2][tenant])


async def read(db, **kwargs):
    async with context(db, **kwargs) as ctx:
        return await execute(ctx)


def command(view, name="Oak & Pine"):
    return OrganizationSettingsChange(
        expected_version=view.settings_version,
        proof=view.proof,
        display_name=name,
        logo_asset="orbit",
    )


async def save(db, change, **kwargs):
    async with context(db, **kwargs) as ctx:
        return await execute(ctx, change)


async def history(db, offset=0, **kwargs):
    async with context(db, **kwargs) as ctx:
        return await execute(ctx, offset=offset)


async def denied(operation, code="42501"):
    with pytest.raises(DBAPIError) as failed:
        await operation
    assert failed.value.orig.sqlstate == code


async def test_private_name_revision_noop_and_minimum_attribution(tenant_db):
    db = tenant_db
    first = await read(db)
    updated = await save(db, command(first))
    assert (updated.display_name, updated.logo_asset) == ("Oak & Pine", "orbit")
    assert updated.settings_version == first.settings_version + 1
    assert await save(db, command(updated)) == updated
    page = await history(db)
    assert page.next_offset is None
    (event,) = page.items
    assert event.action == "settings.update"
    assert event.revision == updated.settings_version
    assert event.fields == ["display_name", "logo_asset"]
    assert event.actor_id == db[1][1].id
    assert set(event.model_dump()) == {"action", "fields", "actor_id", "revision", "recorded_at"}
    assert "Oak" not in page.model_dump_json() and updated.proof not in page.model_dump_json()
    assert not (await history(db, user=0, tenant=0)).items
    async with context(db) as ctx:
        row = (
            await ctx.session.execute(
                text(
                    "SELECT t.display_name,s.features,s.accent_color FROM app.tenants t JOIN app.tenant_settings s ON t.id=s.tenant_id WHERE t.id=:id"
                ),
                {"id": updated.tenant_id},
            )
        ).one()
        assert tuple(row) == ("Synthetic B", {}, "#245cbd")


async def test_concurrent_edit_has_single_winner_and_rollback_keeps_journal_atomic(tenant_db):
    db = tenant_db
    original = await read(db)
    with pytest.raises(RuntimeError, match="rollback"):
        async with context(db) as ctx:
            await execute(ctx, command(original))
            raise RuntimeError("rollback")
    assert await read(db) == original and not (await history(db)).items
    result = await asyncio.gather(
        *(save(db, command(original, s)) for s in ("First", "Second")), return_exceptions=True
    )
    assert sum(isinstance(r, DBAPIError) and r.orig.sqlstate == "40001" for r in result) == 1
    assert await read(db) in result
    assert len((await history(db)).items) == 1


async def test_admin_scope_rejects_member_cross_tenant_and_stale_regrant(
    tenant_db, migration_engine
):
    db = tenant_db
    old = command(await read(db))
    await denied(read(db, user=0))
    await denied(history(db, user=0))
    await denied(save(db, old, user=0))
    await denied(save(db, old, user=0, tenant=0), "40001")
    for role in ("tenant_user", "tenant_admin"):
        with migration_engine.begin() as conn:
            conn.execute(
                text("UPDATE app.tenant_memberships SET role=:r WHERE tenant_id=:t AND user_id=:u"),
                {"r": role, "t": db[2][1], "u": db[1][1].id},
            )
        if role == "tenant_user":
            await denied(history(db))
            await denied(save(db, old))
    await denied(save(db, old), "40001")
    assert not (await history(db)).items


async def test_direct_writer_and_unsafe_payloads_cannot_change_brand(tenant_db):
    db = tenant_db
    view = await read(db)

    async def direct(sql, params=None):
        async with context(db) as ctx:
            await ctx.session.execute(text(sql), params or {})

    for sql in [
        "SELECT * FROM app.organization_setting_events",
        "DELETE FROM app.organization_setting_events",
        "UPDATE app.tenant_settings SET display_name='Unexpected'",
    ]:
        await denied(direct(sql))
    for extra in [
        {"features": {}},
        {"display_name": "<style>"},
        {"logo_asset": "https://example.invalid"},
        {"display_name": "a.org"},
        {"display_name": "javascript:alert(1)"},
        {"actor_id": "other"},
    ]:
        body = {"tenant_version": 1, "membership_version": 1, **command(view).model_dump(), **extra}
        await denied(
            direct(
                "SELECT app.organization_admin(CAST(:command AS jsonb),NULL)",
                {"command": json.dumps(body)},
            ),
            "23514",
        )
    assert await read(db) == view


async def test_activity_order_and_bounded_pagination(tenant_db):
    db = tenant_db
    async with context(db) as ctx:
        view = await execute(ctx)
        for n in range(26):
            view = await execute(ctx, command(view, f"Name {n}"))
    page = await history(db)
    assert len(page.items) == 25 and page.next_offset == 25
    more = await history(db, page.next_offset)
    assert more.next_offset is None
    assert [item.revision for item in page.items + more.items] == list(range(27, 1, -1))
    await denied(history(db, -1), "23514")


async def test_settings_http_browser_authority_and_stale_commands(tenant_db):
    target = tenant_db[2][0]
    async with browser(tenant_db) as (_, client, _, _):
        assert (await select(client, target)).status_code == 200
        h = headers(await session(client), target)
        for path in (PATH, ACTIVITY):
            assert (
                await client.get(path, headers={**h, "X-Session-Generation": "0" * 64})
            ).status_code == 409
            result = await client.get(path, headers=h)
            assert result.status_code == 200 and result.headers["cache-control"] == "no-store"
        cmd = command(await read(tenant_db, user=0, tenant=0)).model_dump()
        for key, value, code in [
            ("Origin", "https://other.invalid", 403),
            ("X-CSRF-Token", "bad", 403),
            ("X-Session-Generation", "0" * 64, 409),
        ]:
            assert (
                await client.post(PATH, headers={**h, key: value}, json=cmd)
            ).status_code == code
        assert (await client.post(PATH, headers=h, json={**cmd, "features": {}})).status_code == 422
        assert (await client.post(PATH, headers=h, json=cmd)).status_code == 200
        assert (await client.post(PATH, headers=h, json=cmd)).status_code == 409
        assert (await client.get(ACTIVITY + "?offset=0&offset=1", headers=h)).status_code == 400
        assert len((await client.get(ACTIVITY + "?offset=0", headers=h)).json()["items"]) == 1
