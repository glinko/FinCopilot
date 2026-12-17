"""Actual restricted P2-36 workflow on nonce-owned synthetic identities only."""

import asyncio
import json
from datetime import datetime, timedelta, timezone

import pytest
from fincopilot_api.database import session_scope
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_platform_management import bind, browser, browser_headers, enroll
from test_platform_tenants import call, change, rejected
from test_platform_tenants import management_db as management_db
from test_platform_tenants import portal as portal
from test_platform_tenants import registry as registry
from test_platform_tenants import tenant_db as tenant_db

pytestmark = pytest.mark.integration
PATH = "/api/v1/operations/incidents"


def grant(db, who, capability, expected=0):
    tenant = db.target if capability.startswith("finding") else None
    with db.migration_engine.begin() as conn:
        return conn.scalar(
            text("SELECT app.operations_enroll(CAST(:p AS jsonb))"),
            {
                "p": json.dumps(
                    {
                        "capability": capability,
                        "scope_kind": "tenant" if tenant else "platform",
                        "tenant_id": tenant,
                        "user_id": str(who.id),
                        "expected_revision": expected,
                    }
                )
            },
        )


@pytest.fixture
async def issue(registry):
    db = registry
    db.target = str(db.tenants[0])
    db.original = await call(db, "detail", db.reader, tenant_id=db.target)
    db.paused = await call(
        db, "suspend", db.writer, **change(db.original, confirmed=True, reason="maintenance")
    )
    try:
        grant(db, db.manager, "finding_read")
        db.write = grant(db, db.manager, "finding_write")
        yield db
    finally:
        with db.migration_engine.begin() as conn:
            params = {"actors": [u.id for u in db.users]}
            conn.execute(
                text("DELETE FROM app.incident_due WHERE actor=ANY(CAST(:actors AS uuid[]))"),
                params,
            )
            conn.execute(
                text(
                    "DELETE FROM app.incident_history WHERE actor_grant IN (SELECT id FROM app.operations_grants WHERE user_id=ANY(CAST(:actors AS uuid[])))"
                ),
                params,
            )
            conn.execute(
                text(
                    "DELETE FROM app.operations_grants WHERE user_id=ANY(CAST(:actors AS uuid[]))"
                ),
                params,
            )


async def queue(db, who=None, **params):
    async with session_scope(db.factory) as runtime, runtime.begin():
        await bind(runtime, who or db.manager)
        return await runtime.scalar(
            text("SELECT app.incident_queue(CAST(:p AS jsonb))"),
            {"p": json.dumps({"tenant_id": db.target, **params})},
        )


def request(row, action, **fields):
    return {
        "code": row["code"],
        "expected_revision": row["revision"],
        "proof": row["proof"],
        "action": action,
        **fields,
    }


def first(result):
    return result["items"][0]


def mine(result):
    return next(r["id"] for r in result["responders"] if r["me"])


async def test_exact_incident_scope_eligibility_and_private_acl(issue):
    db = issue
    for other in (db.admin, db.invitee):
        await rejected(queue(db, other), "42501")
    await rejected(queue(db, tenant_id=str(db.tenants[1])), "42501")
    await rejected(queue(db, tenant_id=None), "42501")
    grant(db, db.invitee, "finding_read")
    await rejected(queue(db, db.invitee), "42501")
    enroll(db, db.invitee)
    q = await queue(db, db.invitee)
    assert not q["can_write"] and q["responders"] == []
    await rejected(queue(db, db.invitee, **request(first(q), "acknowledge")), "42501")
    for table in ("incident_due", "incident_history"):
        async with session_scope(db.factory) as runtime, runtime.begin():
            await rejected(runtime.execute(text(f"SELECT * FROM app.{table}")), "42501")
    row = first(await queue(db))
    await rejected(queue(db, **request(row, "assign", assignee_id=str(db.invitee.id))), "42501")
    await rejected(queue(db, **request(row, "note", note="unsupported@example.invalid")), "23514")


async def test_one_revision_wins_and_source_only_can_authorize_resolution(issue):
    db = issue
    q = await queue(db)
    assert first(q)["severity"] == "critical" and first(q)["source"] == "failing"
    assert first(q) == first(await queue(db))
    cmd = request(first(q), "acknowledge")
    results = await asyncio.gather(queue(db, **cmd), queue(db, **cmd), return_exceptions=True)
    assert sum(isinstance(r, dict) for r in results) == 1
    failure = next(r for r in results if isinstance(r, DBAPIError))
    assert failure.orig.sqlstate == "40001"
    row = first(await queue(db))
    await rejected(queue(db, **request(row, "start")), "40001")
    row = first(await queue(db, **request(row, "assign", assignee_id=mine(q))))
    row = first(await queue(db, **request(row, "start")))
    row = first(await queue(db, **request(row, "note", note="investigating")))
    assert row["state"] == "in_progress" and row["revision"] == 4
    assert all(e["actor_id"] == mine(q) for e in row["history"])
    await rejected(queue(db, **request(row, "resolve")), "40001")
    restored = await call(
        db, "reactivate", db.writer, **change(db.paused, confirmed=True, reason="recovery")
    )
    await rejected(queue(db, **request(row, "resolve")), "40001")
    healthy = first(await queue(db))
    assert healthy["source"] == "healthy" and healthy["state"] == "in_progress"
    resolved = first(await queue(db, **request(healthy, "resolve")))
    assert resolved["state"] == "resolved"
    await call(db, "suspend", db.writer, **change(restored, confirmed=True, reason="security"))
    recurring = first(await queue(db))
    assert recurring["state"] == "open" and recurring["source"] == "failing"
    assert first(await queue(db, **request(recurring, "reopen")))["revision"] == 6


async def test_private_reminders_change_cancel_expire_and_grant_replacement(issue):
    db = issue
    enroll(db, db.invitee)
    grant(db, db.invitee, "finding_read")
    grant(db, db.invitee, "finding_write")
    q = await queue(db)
    row = first(await queue(db, **request(first(q), "assign", assignee_id=mine(q))))

    def future(hours):
        return (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat()

    await rejected(queue(db, **request(row, "remind", due_at=future(-1))), "23514")
    stale = request(row, "remind", due_at=future(1))
    row = first(await queue(db, **stale))
    await rejected(queue(db, **stale), "40001")
    assert row["due_at"] and row["severity"] == "critical"
    assert first(await queue(db, db.invitee))["due_at"] is None
    changed = first(await queue(db, **request(row, "remind", due_at=future(2))))
    assert changed["due_at"] != row["due_at"]
    row = first(await queue(db, **request(changed, "cancel")))
    assert row["due_at"] is None
    await queue(db, **request(row, "remind", due_at=future(1)))
    with db.migration_engine.begin() as conn:
        conn.execute(
            text("UPDATE app.incident_due SET due_at=clock_timestamp() WHERE actor=:actor"),
            {"actor": db.manager.id},
        )
    row = first(await queue(db))
    assert row["due_at"] is None
    await queue(db, **request(row, "remind", due_at=future(1)))
    with db.migration_engine.begin() as conn:
        revoked = conn.scalar(
            text("SELECT app.operations_revoke(CAST(:p AS jsonb))"),
            {
                "p": json.dumps(
                    {"grant_id": db.write["grant_id"], "expected_revision": db.write["revision"]}
                )
            },
        )
    assert not (await queue(db))["can_write"]
    grant(db, db.manager, "finding_write", revoked["revision"])
    current = first(await queue(db))
    assert current["due_at"] is None and current["reassign"] and current["assignee_id"] is None
    await rejected(queue(db, **request(row, "note", note="waiting")), "40001")


async def test_http_command_csrf_revision_and_no_data_echo(issue):
    db = issue
    async with browser(db, db.manager) as view:
        h = browser_headers(view.proof)
        # Technical access is independent of finding and registry authority.
        endpoint = "/api/v1/operations/tenant"
        params = {"tenant_id": db.target}
        assert (await view.client.get(endpoint, params=params, headers=h)).status_code == 404
        grant(db, db.manager, "technical_read")
        observation = await view.client.get(endpoint, params=params, headers=h)
        assert observation.status_code == 200
        assert observation.headers["cache-control"] == "no-store"
        assert observation.json() == {
            "display_name": db.original["display_name"],
            "status": "suspended",
            "technical_condition": "failing",
        }
        foreign = {"tenant_id": str(db.tenants[1])}
        assert (await view.client.get(endpoint, params=foreign, headers=h)).status_code == 404
        assert (
            await view.client.get(endpoint, params={**params, "q": "x"}, headers=h)
        ).status_code == 400
        result = await view.client.get(PATH, params={"tenant_id": db.target}, headers=h)
        assert result.status_code == 200
        row = first(result.json())
        cmd = {"tenant_id": db.target, **request(row, "acknowledge")}
        assert (
            await view.client.post(PATH, json=cmd, headers={**h, "X-CSRF-Token": "wrong"})
        ).status_code == 403
        bad = await view.client.post(
            PATH, json={**cmd, "note": "blocked@example.invalid"}, headers=h
        )
        assert bad.status_code == 422 and "blocked@example.invalid" not in bad.text
        assert (await view.client.post(PATH, json=cmd, headers=h)).status_code == 200
        assert (await view.client.post(PATH, json=cmd, headers=h)).status_code == 409


async def test_separate_technical_quarantine_review(issue):
    db = issue
    grant(db, db.manager, "incident_read")
    grant(db, db.manager, "incident_write")
    with db.migration_engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE app.platform_management_grants SET status='quarantined',revision=revision+1 WHERE id=:id"
            ),
            {"id": db.reader["grant_id"]},
        )
    q = await queue(db, tenant_id=None)
    row = first(q)
    assert row["code"] == "restore_review" and row["source"] == "failing"
    assert db.target not in json.dumps(q) and str(db.manager.id) not in json.dumps(q)
    row = first(await queue(db, tenant_id=None, **request(row, "acknowledge")))
    await rejected(queue(db, tenant_id=None, **request(row, "resolve")), "40001")
    await rejected(queue(db), "42501")
    # A new management decision cannot make a stale incident proof valid.
    enroll(db, db.manager, expected=2)
    await rejected(queue(db, tenant_id=None, **request(row, "resolve")), "40001")
    fresh = first(await queue(db, tenant_id=None))
    assert fresh["source"] == "healthy" and fresh["state"] == "acknowledged"
    resolved = first(await queue(db, tenant_id=None, **request(fresh, "resolve")))
    assert resolved["state"] == "resolved"
