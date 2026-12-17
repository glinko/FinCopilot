"""Isolated synthetic inbox under real tenant membership, session and database guards."""

import asyncio
from contextlib import asynccontextmanager
from uuid import uuid4

import pytest
from fincopilot_api.tenancy import verified_tenant_transaction
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_browser_tenants import browser, headers, select, session
from test_tenancy import tenant_db as tenant_db

pytestmark = pytest.mark.integration
BASE = "/api/v1/organization-invitations"


@asynccontextmanager
async def actor(db, index=0, selected=None):
    users = db[1]
    async with browser((db[0], users[index:] + users[:index], db[2])) as (_, client, _, _):
        if selected is None:
            yield client, headers(await session(client))
        else:
            tenant = db[2][selected]
            yield client, headers((await select(client, tenant)).json(), tenant)


def issue(db, index=2):
    return {
        "request_id": str(uuid4()),
        "action": "issue",
        "recipient_subject": "tenant-" + db[1][index].id.hex,
    }


def change(invitation, action):
    return {
        "request_id": str(uuid4()),
        "action": action,
        "invitation_id": invitation["invitation_id"],
        "expected_revision": invitation["revision"],
    }


async def send(admin, proof, cmd):
    result = await admin.post(BASE, headers=proof, json=cmd)
    assert result.status_code == 200
    assert "token" not in result.text and "subject" not in result.text
    return result.json()


async def inbox(client, proof):
    result = await client.get(BASE + "/inbox", headers=proof)
    assert result.status_code == 200 and result.headers["cache-control"] == "no-store"
    return result.json()["items"]


def accept(item):
    return {k: item[k] for k in ("invitation_id", "tenant_id", "token")}


def age(migration_engine, invitation, expired=False):
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.organization_invitations SET issued_at=issued_at-interval '61 seconds',expires_at=expires_at-:delta*interval '1 hour' WHERE id=:id"
            ),
            {"id": invitation["invitation_id"], "delta": 25 if expired else 0},
        )


async def test_capture_scope_csrf_no_enumeration_and_single_use(tenant_db):
    db = tenant_db
    async with (
        actor(db, 0, 0) as (admin, proof),
        actor(db, 2) as (client, recipient),
        actor(db, 1) as (wrong, bad),
    ):
        cmd = issue(db)
        assert (
            await admin.post(BASE, headers={**proof, "Origin": "https://invalid.test"}, json=cmd)
        ).status_code == 403
        assert (
            await admin.post(BASE, headers=proof, json={**cmd, "role": "tenant_admin"})
        ).status_code == 422
        offer = await send(admin, proof, cmd)
        assert await send(admin, proof, cmd) == offer
        assert (await admin.post(BASE, headers=proof, json=issue(db))).status_code == 409
        future = await send(
            admin, proof, {**cmd, "request_id": str(uuid4()), "recipient_subject": uuid4().hex}
        )
        assert future["status"] == offer["status"] == "pending"
        listing = await admin.get(BASE, headers=proof)
        assert len(listing.json()["items"]) == 2
        assert cmd["recipient_subject"] not in listing.text and "token" not in listing.text
        assert await inbox(wrong, bad) == []
        (item,) = await inbox(client, recipient)
        payload = accept(item)
        assert (await wrong.post(BASE + "/accept", headers=bad, json=payload)).status_code == 404
        assert (
            await client.post(
                BASE + "/accept", headers={**recipient, "X-CSRF-Token": "wrong"}, json=payload
            )
        ).status_code == 403
        for forged in (
            {"tenant_id": str(db[2][1])},
            {"token": "0" * 64},
            {"invitation_id": future["invitation_id"]},
        ):
            result = await client.post(
                BASE + "/accept", headers=recipient, json={**payload, **forged}
            )
            assert result.status_code == 404
        assert (
            await client.post(BASE + "/accept", headers=recipient, json=payload)
        ).status_code == 200
        assert (
            await client.post(BASE + "/accept", headers=recipient, json=payload)
        ).status_code == 404
        assert await inbox(client, recipient) == []
        tenant = db[2][0]
        current = headers((await select(client, tenant)).json(), tenant)
        assert (await client.get(BASE, headers=current)).status_code == 404
        assert (await client.get("/api/v1/workspaces", headers=current)).json()["items"] == []


async def test_resend_cooldown_replacement_cancel_expiry_and_recovery(tenant_db, migration_engine):
    db = tenant_db
    async with actor(db, 0, 0) as (admin, proof), actor(db, 2) as (client, recipient):
        original = await send(admin, proof, issue(db))
        (old,) = await inbox(client, recipient)
        retry = change(original, "resend")
        assert (await admin.post(BASE, headers=proof, json=retry)).status_code == 429
        age(migration_engine, original)
        replacement = await send(admin, proof, retry)
        assert replacement["revision"] == 2
        assert (
            await client.post(BASE + "/accept", headers=recipient, json=accept(old))
        ).status_code == 404
        (new,) = await inbox(client, recipient)
        age(migration_engine, replacement)
        with migration_engine.begin() as sql:
            sql.execute(
                text(
                    "INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES(:t,:u,'tenant_admin')"
                ),
                {"t": db[2][0], "u": db[1][1].id},
            )
        async with actor(db, 1, 0) as (other, current):
            assert (
                await other.post(BASE, headers=current, json=change(replacement, "resend"))
            ).status_code == 404
            assert (await send(other, current, change(replacement, "cancel")))[
                "status"
            ] == "cancelled"
        assert (
            await client.post(BASE + "/accept", headers=recipient, json=accept(new))
        ).status_code == 404
        next_offer = await send(admin, proof, issue(db))
        (expiring,) = await inbox(client, recipient)
        age(migration_engine, next_offer, expired=True)
        assert await inbox(client, recipient) == []
        assert (
            await client.post(BASE + "/accept", headers=recipient, json=accept(expiring))
        ).status_code == 404
        await send(admin, proof, issue(db))
        (captured,) = await inbox(client, recipient)
        with migration_engine.begin() as sql:
            sql.execute(text("SELECT app.platform_management_restore_quarantine()"))
        assert await inbox(client, recipient) == []
        assert (
            await client.post(BASE + "/accept", headers=recipient, json=accept(captured))
        ).status_code == 404


async def test_current_issuer_and_no_membership_reactivation(tenant_db, migration_engine):
    db = tenant_db
    async with actor(db, 0, 0) as (admin, proof), actor(db, 2) as (client, recipient):
        await send(admin, proof, issue(db))
        (item,) = await inbox(client, recipient)
        with migration_engine.begin() as sql:
            sql.execute(
                text(
                    "UPDATE app.tenant_memberships SET role='tenant_user' WHERE tenant_id=:t AND user_id=:u"
                ),
                {"t": db[2][0], "u": db[1][0].id},
            )
        assert await inbox(client, recipient) == []
        assert (
            await client.post(BASE + "/accept", headers=recipient, json=accept(item))
        ).status_code == 404
    async with actor(db, 1, 1) as (admin, proof), actor(db, 2) as (client, recipient):
        await send(admin, proof, issue(db))
        (captured,) = await inbox(client, recipient)
        for statement in (
            "INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES(:t,:u,'tenant_user')",
            "UPDATE app.tenant_memberships SET status='revoked' WHERE tenant_id=:t AND user_id=:u",
        ):
            with migration_engine.begin() as sql:
                sql.execute(text(statement), {"t": db[2][1], "u": db[1][2].id})
            assert await inbox(client, recipient) == []
            assert (
                await client.post(BASE + "/accept", headers=recipient, json=accept(captured))
            ).status_code == 404
    async with actor(db, 1, 1) as (admin, proof), actor(db, 0) as (client, recipient):
        await send(admin, proof, issue(db, 0))
        assert await inbox(client, recipient) == []
        with migration_engine.begin() as sql:
            sql.execute(
                text(
                    "UPDATE app.tenant_memberships SET status='revoked' WHERE tenant_id=:t AND user_id=:u"
                ),
                {"t": db[2][1], "u": db[1][0].id},
            )
        assert await inbox(client, recipient) == []


async def test_one_concurrent_recipient_and_private_tables(tenant_db):
    db = tenant_db
    async with actor(db, 0, 0) as (admin, proof), actor(db, 2) as (a, ha), actor(db, 2) as (b, hb):
        await send(admin, proof, issue(db))
        (item,) = await inbox(a, ha)

        async def confirm(client, h):
            return (await client.post(BASE + "/accept", headers=h, json=accept(item))).status_code

        assert sorted(await asyncio.gather(confirm(a, ha), confirm(b, hb))) == [200, 404]
    for query in (
        "SELECT * FROM app.organization_invitations",
        "DELETE FROM app.organization_invitation_events",
        "UPDATE app.organization_invitations SET state='accepted'",
    ):
        with pytest.raises(DBAPIError) as error:
            async with verified_tenant_transaction(db[0], db[1][0], db[2][0]) as ctx:
                await ctx.session.execute(text(query))
        assert error.value.orig.sqlstate == "42501"


async def test_rolling_organization_budget_serializes(tenant_db):
    db = tenant_db

    def fresh():
        return {**issue(db), "recipient_subject": uuid4().hex}

    async with actor(db, 0, 0) as (a, ha), actor(db, 0, 0) as (b, hb):
        for _ in range(19):
            await send(a, ha, fresh())
        result = await asyncio.gather(
            a.post(BASE, headers=ha, json=fresh()), b.post(BASE, headers=hb, json=fresh())
        )
        assert sorted(r.status_code for r in result) == [200, 429]
