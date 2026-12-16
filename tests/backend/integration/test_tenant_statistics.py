"""Protected synthetic tenant statistics via real PostgreSQL and the authenticated BFF."""

import json
from uuid import uuid4

import pytest
from fincopilot_api.database import session_scope
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_platform_management import bind, browser, browser_headers, enroll
from test_platform_management import management_db as management_db
from test_platform_management import portal as portal
from test_platform_management import tenant_db as tenant_db

pytestmark = pytest.mark.integration


@pytest.fixture
async def stats(management_db):
    db = management_db
    db.actor = db.users[2]
    db.target = db.tenants[0]
    db.path = f"/api/v1/operations/tenants/{db.target}/statistics"
    try:
        yield db
    finally:
        with db.migration_engine.begin() as conn:
            conn.execute(
                text("DELETE FROM app.synthetic_statistics WHERE tenant_id=:t"), {"t": db.target}
            )
            conn.execute(
                text("DELETE FROM app.operations_grants WHERE tenant_id=:t AND user_id=:u"),
                {"t": db.target, "u": db.actor.id},
            )


def allow(db, expected=0):
    with db.migration_engine.begin() as conn:
        return conn.scalar(
            text("SELECT app.operations_enroll(CAST(:p AS jsonb))"),
            {
                "p": json.dumps(
                    {
                        "capability": "statistics_read",
                        "scope_kind": "tenant",
                        "tenant_id": str(db.target),
                        "expected_revision": expected,
                        "user_id": str(db.actor.id),
                    }
                )
            },
        )


def publish(db, samples, coverage="complete", hours=0):
    with db.migration_engine.begin() as conn:
        conn.execute(
            text(
                "SELECT app.publish_synthetic_statistics(:tenant, clock_timestamp()-:hours*interval '1 hour',:coverage,CAST(:samples AS jsonb))"
            ),
            {
                "tenant": db.target,
                "hours": hours,
                "coverage": coverage,
                "samples": json.dumps(samples),
            },
        )


def sample(**fields):
    a = {"canonical": str(uuid4()), "usage": "personal"}
    b = {"canonical": str(uuid4()), "usage": "unknown"}
    return dict(
        {
            "permitted": True,
            "client": str(uuid4()),
            "kind": "customer",
            "current": True,
            "previous": True,
            "prior": False,
            "activity": "week",
            "onboarded": True,
            "sync": "fresh",
            "outcome": "success",
            "accounts": [a, b, a],
        },
        **fields,
    )


async def read(db):
    async with session_scope(db.factory) as con, con.begin():
        await bind(con, db.actor)
        return await con.scalar(text("SELECT app.read_tenant_statistics(:t)"), {"t": db.target})


async def test_aggregate_denominators_retry_outcome_and_grant_isolation(stats):
    db = stats
    with pytest.raises(DBAPIError) as denied:
        publish(db, [sample()])
    assert denied.value.orig.sqlstate == "42501"
    enroll(db, db.actor)
    async with browser(db, db.actor) as user:
        headers = browser_headers(user.proof)
        assert (await user.client.get(db.path, headers=headers)).status_code == 404
        grant = allow(db)
        assert (await read(db))["state"] == "unavailable"
        clients = [sample() for _ in range(10)]
        ignored = [sample(kind=k) for k in ["admin", "staff", "invited", "test"]]
        publish(db, clients + clients + ignored + [sample(current=False) for _ in range(10)])
        response = await user.client.get(db.path, headers=headers)
        assert response.status_code == 200
        result = response.json()
        assert result["state"] == "ready" and result["source"] == "mock"
        assert set(result) == {"state", "metrics", "tenant_id", "as_of", "definition", "source"}
        assert result["metrics"] == dict(
            clients=10,
            previous_clients=20,
            new_clients=0,
            departed_clients=10,
            previous_new_clients=20,
            previous_departed_clients=0,
            active_7d=10,
            active_30d=10,
            connected=10,
            onboarded=10,
            fresh=10,
            success=10,
            error=0,
            cancel=0,
            accounts=20,
            personal=10,
            unknown_usage=10,
            business=0,
            mixed=0,
        )
        assert (await user.client.get(db.path + "?period=1", headers=headers)).status_code == 400
        assert (
            await user.client.get(
                db.path.replace(str(db.target), str(db.tenants[1])), headers=headers
            )
        ).status_code == 404
        assert (await user.client.get(db.path)).status_code == 404
        with db.migration_engine.begin() as conn:
            conn.execute(
                text("SELECT app.operations_revoke(CAST(:p AS jsonb))"),
                {"p": json.dumps({"grant_id": grant["grant_id"], "expected_revision": 1})},
            )
        assert (await user.client.get(db.path, headers=headers)).status_code == 404
        allow(db, 2)
        assert (await read(db))["state"] == "unavailable"
        with pytest.raises(DBAPIError) as retired:
            publish(db, clients)
        assert retired.value.orig.sqlstate == "23505"


@pytest.mark.parametrize(
    "change",
    [
        {"activity": "month"},
        {"previous": False},
        {"accounts": []},
        {"outcome": "cancel"},
        {"sync": "late"},
    ],
)
async def test_full_profile_prevents_secondary_and_neighbor_disclosure(stats, change):
    allow(stats)
    rows = [sample() for _ in range(20)]
    rows[-1].update(change)
    publish(stats, rows)
    result = await read(stats)
    assert result["state"] == "suppressed" and result["metrics"] is None
    with pytest.raises(DBAPIError):
        publish(stats, rows[:-1])


@pytest.mark.parametrize(
    "coverage,hours,state",
    [
        ("complete", 7, "stale"),
        ("partial", 0, "partial"),
        ("unknown", 0, "unknown"),
        ("complete", 0, "suppressed"),
    ],
)
async def test_status_never_substitutes_zero(stats, coverage, hours, state):
    allow(stats)
    publish(stats, [sample() for _ in range(9)], coverage, hours)
    result = await read(stats)
    assert result["state"] == state and result["metrics"] is None


async def test_no_raw_data_or_source_permission_bypass(stats):
    allow(stats)
    for bad in [
        sample(permitted=False),
        sample(amount=100),
        sample(merchant="fixture"),
        sample(accounts=[{"canonical": str(uuid4()), "usage": "guessed"}]),
    ]:
        with pytest.raises(DBAPIError) as denied:
            publish(stats, [bad])
        assert denied.value.orig.sqlstate == "23514"
    for query in [
        "SELECT * FROM app.synthetic_statistics",
        "SELECT app.publish_synthetic_statistics(NULL,NULL,NULL,NULL)",
        "SELECT app.retire_synthetic_statistics(NULL)",
        "SELECT app.expire_synthetic_statistics()",
    ]:
        with pytest.raises(DBAPIError) as blocked:
            async with session_scope(stats.factory) as con, con.begin():
                await bind(con, stats.actor)
                await con.execute(text(query))
        assert blocked.value.orig.sqlstate == "42501"
    publish(stats, [sample() for _ in range(10)])
    with stats.migration_engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE app.synthetic_statistics SET as_of=clock_timestamp()-interval '25 hours' WHERE tenant_id=:t"
            ),
            {"t": stats.target},
        )
    assert (await read(stats))["state"] == "unavailable"
    with stats.migration_engine.begin() as conn:
        assert conn.scalar(
            text(
                "SELECT metrics IS NULL AND as_of IS NULL FROM app.synthetic_statistics WHERE tenant_id=:t"
            ),
            {"t": stats.target},
        )


async def test_cleanup_without_read_and_orphan_restore(stats):
    allow(stats)
    publish(stats, [sample() for _ in range(10)])
    with stats.migration_engine.connect() as conn:
        # Roll back the recovery simulation so unrelated fixtures are untouched.
        tx = conn.begin()
        try:
            conn.execute(
                text("DELETE FROM app.operations_grants WHERE tenant_id=:t AND user_id=:u"),
                {"t": stats.target, "u": stats.actor.id},
            )
            assert conn.scalar(
                text("SELECT metrics IS NOT NULL FROM app.synthetic_statistics WHERE tenant_id=:t"),
                {"t": stats.target},
            )
            conn.execute(text("SELECT app.platform_management_restore_quarantine()"))
            assert conn.scalar(
                text(
                    "SELECT metrics IS NULL AND as_of IS NULL FROM app.synthetic_statistics WHERE tenant_id=:t"
                ),
                {"t": stats.target},
            )
        finally:
            tx.rollback()
    with stats.migration_engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE app.synthetic_statistics SET as_of=clock_timestamp()-interval '25 hours' WHERE tenant_id=:t"
            ),
            {"t": stats.target},
        )
        conn.execute(text("SELECT app.expire_synthetic_statistics()"))
        assert conn.scalar(
            text(
                "SELECT metrics IS NULL AND as_of IS NULL FROM app.synthetic_statistics WHERE tenant_id=:t"
            ),
            {"t": stats.target},
        )
