"""P2-31 actual tenant administration, source-preserving lifecycle and DB fences."""

import asyncio
import hashlib
import json
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import analytics_job_authority as job_authority
from fincopilot_api import finance, tenant_members
from fincopilot_api.database import session_scope
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_analytics_jobs import analytics_service as analytics_service
from test_analytics_jobs import attempt, enroll
from test_analytics_races import run_fenced_read
from test_finance import imported
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant
from test_staff_analysis import authorize_customer, delegate, read
from test_staff_analysis import staff_http as staff_http

pytestmark = pytest.mark.integration
MEMBER_FIELDS = {"tenant_id", "user_id", "role", "active", "version"}
AUDIT_FIELDS = {
    "id",
    "actor_id",
    "user_id",
    "previous_role",
    "role",
    "previous_active",
    "active",
    "previous_version",
    "version",
    "recorded_at",
}


@pytest.fixture
async def member_http(staff_http):
    """The inherited ledger and identities are nonce-owned synthetic resources."""
    try:
        yield staff_http
    finally:
        with staff_http.migration_engine.begin() as db:
            db.execute(
                text("DELETE FROM app.tenant_member_changes WHERE tenant_id=:tenant"),
                {"tenant": staff_http.tenant},
            )


def base(fixture):
    return "/api/v1/tenants/" + str(fixture.tenant) + "/members"


async def detail(fixture, headers, user):
    response = await fixture.client.get(base(fixture) + "/" + str(user.id), headers=headers)
    assert response.status_code == 200, response.text
    result = response.json()
    assert set(result) == MEMBER_FIELDS
    assert result["tenant_id"] == str(fixture.tenant) and result["user_id"] == str(user.id)
    return result


def mutation(member, **changes):
    return {
        "expected_version": member["version"],
        "role": member["role"],
        "active": member["active"],
        "idempotency_key": str(uuid4()),
        **changes,
    }


async def change(fixture, headers, user, body):
    return await fixture.client.post(base(fixture) + "/" + str(user.id), headers=headers, json=body)


def source_digest(fixture):
    """Only compare immutable synthetic bank/ownership/consent state, never log it."""
    result = {}
    with fixture.migration_engine.begin() as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        for table in (
            "workspaces",
            "memberships",
            "connections",
            "accounts",
            "transactions",
            "transaction_versions",
            "classifications",
            "allocation_sets",
            "transaction_allocations",
            "balance_snapshots",
            "consents",
        ):
            result[table] = db.scalar(
                text(
                    f"SELECT jsonb_agg(to_jsonb(item) ORDER BY item.id) "
                    f"FROM app.{table} item WHERE item.tenant_id=:tenant"
                ),
                {"tenant": fixture.tenant},
            )
    return hashlib.sha256(json.dumps(result, sort_keys=True, default=str).encode()).hexdigest()


def sql_payload(fixture, actor, **fields):
    with fixture.migration_engine.connect() as db:
        version = db.execute(
            text(
                "SELECT t.version,m.version FROM app.tenants t "
                "JOIN app.tenant_memberships m ON m.tenant_id=t.id "
                "WHERE t.id=:tenant AND m.user_id=:user"
            ),
            {"tenant": fixture.tenant, "user": actor.id},
        ).one()
    return {"tenant_version": version[0], "membership_version": version[1], **fields}


async def bind_raw(session, fixture, actor):
    # This is the trusted identity assignment used by existing application
    # transactions, without acquiring tenant/member SHARE locks before a writer.
    await session.execute(
        text("SELECT set_config('fincopilot.user_id',:actor,true)"), {"actor": str(actor.id)}
    )
    await session.execute(
        text("SELECT set_config('fincopilot.tenant_id',:tenant,true)"),
        {"tenant": str(fixture.tenant)},
    )


async def test_member_directory_is_bounded_minimal_and_denies_foreign_or_nonadmin(
    member_http, second_tenant
):
    fixture = member_http
    transaction = await imported(fixture.ledger, amount=-9007199254740993)
    # Exercise the real restricted service before the HTTP error boundary. This
    # proves its current administrator context and exact first-page contract;
    # an unexpected SQL defect retains its closed SQLSTATE diagnostics rather
    # than becoming only a generic HTTP 500 assertion.
    async with tenant_transaction(fixture.ledger[0], fixture.administrator) as context:
        actual_first_page = await tenant_members.read_members(context, limit=1, offset=0)
        assert actual_first_page.tenant_id == fixture.tenant
        assert len(actual_first_page.items) == 1 and actual_first_page.has_more
        actual_first_member = await tenant_members.read_member(
            context, actual_first_page.items[0].user_id
        )
        assert actual_first_member == actual_first_page.items[0]
    headers = await fixture.login(fixture.administrator)
    seen = []
    for offset in range(4):
        response = await fixture.client.get(
            base(fixture), headers=headers, params={"limit": 1, "offset": offset}
        )
        assert response.status_code == 200, response.text
        page = response.json()
        if offset == 0:
            assert page == actual_first_page.model_dump(mode="json")
        assert set(page) == {"tenant_id", "items", "limit", "offset", "has_more"}
        assert page["tenant_id"] == str(fixture.tenant)
        assert page["limit"] == 1 and page["offset"] == offset
        assert len(page["items"]) == 1 and page["has_more"] is (offset < 3)
        assert set(page["items"][0]) == MEMBER_FIELDS
        seen.append(page["items"][0]["user_id"])
        assert str(transaction.id) not in response.text
        for forbidden in ("email", "oidc", "merchant", "amount", "workspace", "account"):
            assert forbidden not in response.text
    assert len(set(seen)) == 4
    assert set(seen) == {
        str(user.id)
        for user in (fixture.owner_a, fixture.owner_b, fixture.administrator, fixture.specialist)
    }
    assert (await detail(fixture, headers, fixture.owner_a))["role"] == "tenant_user"
    for absent in ("X-Tenant-Id", "X-Session-Generation"):
        assert (
            await fixture.client.get(
                base(fixture),
                headers={key: value for key, value in headers.items() if key != absent},
            )
        ).status_code == 404
    target = await detail(fixture, headers, fixture.specialist)
    for altered in (
        {key: value for key, value in headers.items() if key != "X-CSRF-Token"},
        {**headers, "Origin": "https://evil.example.invalid"},
    ):
        assert (
            await change(fixture, altered, fixture.specialist, mutation(target, active=False))
        ).status_code == 403
    assert await detail(fixture, headers, fixture.specialist) == target
    for params in ({"limit": 0}, {"limit": 26}, {"offset": -1}, {"offset": 10001}):
        assert (
            await fixture.client.get(base(fixture), headers=headers, params=params)
        ).status_code == 422
    empty = await fixture.client.get(base(fixture), headers=headers, params={"offset": 10000})
    assert empty.status_code == 200 and empty.json()["items"] == []
    assert empty.json()["has_more"] is False
    assert (
        await fixture.client.get(base(fixture) + "/" + str(uuid4()), headers=headers)
    ).status_code == 404
    foreign_tenant = second_tenant[1].tenant_id
    assert (
        await fixture.client.get(
            "/api/v1/tenants/" + str(foreign_tenant) + "/members",
            headers={**headers, "X-Tenant-Id": str(foreign_tenant)},
        )
    ).status_code == 404
    nonadmin = await fixture.login(fixture.specialist)
    for suffix in ("", "/" + str(fixture.owner_a.id), "/audit"):
        denied = await fixture.client.get(base(fixture) + suffix, headers=nonadmin)
        assert denied.status_code == 404 and str(fixture.owner_a.id) not in denied.text
    fixture.client.cookies.clear()
    assert (await fixture.client.get(base(fixture))).status_code == 401


async def test_member_changes_use_current_versions_idempotency_and_preserve_owner_facts(
    member_http,
):
    fixture = member_http
    await imported(fixture.ledger, amount=-9007199254740993)
    before = source_digest(fixture)
    headers = await fixture.login(fixture.administrator)
    original = await detail(fixture, headers, fixture.owner_a)
    owner_headers = await fixture.login(fixture.owner_a)
    body = mutation(original, role="tenant_admin")
    promoted = await change(fixture, headers, fixture.owner_a, body)
    assert promoted.status_code == 200, promoted.text
    current = promoted.json()
    assert current == {**original, "role": "tenant_admin", "version": original["version"] + 1}
    replay = await change(fixture, headers, fixture.owner_a, body)
    assert replay.status_code == 200 and replay.json() == current
    assert (
        await change(fixture, headers, fixture.owner_a, {**body, "active": False})
    ).status_code == 409
    assert (
        await change(fixture, headers, fixture.owner_a, {**body, "idempotency_key": str(uuid4())})
    ).status_code == 409
    for extra in (
        {"role": "Owner"},
        {"active": "false"},
        {"expected_version": True},
        {"delete": True},
    ):
        assert (
            await change(fixture, headers, fixture.owner_a, mutation(current, **extra))
        ).status_code == 422
    assert (await fixture.client.get(base(fixture), headers=owner_headers)).status_code in {
        404,
        409,
    }
    deactivated = await change(fixture, headers, fixture.owner_a, mutation(current, active=False))
    assert deactivated.status_code == 200, deactivated.text
    inactive = deactivated.json()
    assert inactive["active"] is False and inactive["version"] == current["version"] + 1
    restored = await change(fixture, headers, fixture.owner_a, mutation(inactive, active=True))
    assert restored.status_code == 200, restored.text
    assert restored.json()["version"] == inactive["version"] + 1
    # Reactivation increments the same membership; a browser saved before either
    # change must not regain authority merely because active is true again.
    assert (await fixture.client.get(base(fixture), headers=owner_headers)).status_code in {
        404,
        409,
    }
    assert source_digest(fixture) == before
    audit = await fixture.client.get(base(fixture) + "/audit", headers=headers)
    assert audit.status_code == 200, audit.text
    rows = audit.json()["items"]
    assert len(rows) == 3 and all(set(row) == AUDIT_FIELDS for row in rows)
    assert all(row["actor_id"] == str(fixture.administrator.id) for row in rows)
    assert all(row["user_id"] == str(fixture.owner_a.id) for row in rows)
    for forbidden in ("email", "oidc_subject", "merchant", "amount_minor", "idempotency_key"):
        assert forbidden not in audit.text
    assert source_digest(fixture) == before


async def test_last_active_administrator_cannot_demote_or_deactivate_itself(member_http):
    fixture = member_http
    headers = await fixture.login(fixture.administrator)
    original = await detail(fixture, headers, fixture.administrator)
    for updates in ({"role": "tenant_user"}, {"active": False}):
        response = await change(
            fixture, headers, fixture.administrator, mutation(original, **updates)
        )
        assert response.status_code == 422, response.text
        assert await detail(fixture, headers, fixture.administrator) == original
    audit = await fixture.client.get(base(fixture) + "/audit", headers=headers)
    assert audit.status_code == 200 and audit.json()["items"] == []


async def test_noop_receipt_is_stable_but_lost_admin_authority_precedes_replay(member_http):
    fixture = member_http
    with fixture.migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.tenant_memberships SET role='tenant_admin' WHERE tenant_id=:tenant AND user_id=:user"
            ),
            {"tenant": fixture.tenant, "user": fixture.owner_b.id},
        )
    headers = await fixture.login(fixture.administrator)
    target = await detail(fixture, headers, fixture.specialist)
    noop = mutation(target)
    for _ in range(2):
        response = await change(fixture, headers, fixture.specialist, noop)
        assert response.status_code == 200 and response.json() == target
    current_admin = await detail(fixture, headers, fixture.administrator)
    demoted = await change(
        fixture, headers, fixture.administrator, mutation(current_admin, role="tenant_user")
    )
    assert demoted.status_code == 200, demoted.text
    current_session = await fixture.client.get(
        "/api/auth/session", headers={"Cookie": headers["Cookie"]}
    )
    assert current_session.status_code == 200, current_session.text
    current_proof = current_session.json()
    assert current_proof["active_tenant"] is None
    assert current_proof["csrf_token"] != headers["X-CSRF-Token"]
    assert current_proof["session_generation"] != headers["X-Session-Generation"]
    # Self-demotion already rotated the browser CSRF/generation. This old POST
    # is refused by the outer CSRF predicate, independently of member authority.
    assert (await change(fixture, headers, fixture.specialist, noop)).status_code == 403
    # A newly selected current session passes CSRF, but lost administrator
    # authority must still be checked before the old successful noop receipt.
    fresh = await fixture.login(fixture.administrator)
    assert (await change(fixture, fresh, fixture.specialist, noop)).status_code == 404
    audit = await fixture.client.get(
        base(fixture) + "/audit", headers=await fixture.login(fixture.owner_b)
    )
    assert audit.status_code == 200, audit.text
    assert len(audit.json()["items"]) == 2
    recorded_noop = next(
        row for row in audit.json()["items"] if row["user_id"] == str(fixture.specialist.id)
    )
    assert recorded_noop["previous_version"] == recorded_noop["version"] == target["version"]


@pytest.mark.parametrize("operation", ["demote", "deactivate"])
async def test_two_administrators_cannot_concurrently_remove_the_last_role(member_http, operation):
    fixture = member_http
    with fixture.migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.tenant_memberships SET role='tenant_admin' WHERE tenant_id=:tenant AND user_id=:user"
            ),
            {"tenant": fixture.tenant, "user": fixture.owner_b.id},
        )
    actors = (fixture.administrator, fixture.owner_b)
    headers = [await fixture.login(actor) for actor in actors]
    originals = [await detail(fixture, header, actor) for header, actor in zip(headers, actors)]
    ready, release = asyncio.Queue(), asyncio.Event()

    async def remove(index):
        ready.put_nowait(index)
        await release.wait()
        updates = {"role": "tenant_user"} if operation == "demote" else {"active": False}
        return await change(
            fixture, headers[index], actors[index], mutation(originals[index], **updates)
        )

    tasks = [asyncio.create_task(remove(index)) for index in range(2)]
    try:
        await asyncio.wait_for(ready.get(), 3)
        await asyncio.wait_for(ready.get(), 3)
    finally:
        release.set()
    responses = await asyncio.wait_for(asyncio.gather(*tasks), 5)
    assert sorted(response.status_code for response in responses) == [200, 422]
    with fixture.migration_engine.connect() as db:
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.tenant_memberships WHERE tenant_id=:tenant AND role='tenant_admin' AND status='active'"
                ),
                {"tenant": fixture.tenant},
            )
            == 1
        )
    winner = next(index for index, response in enumerate(responses) if response.status_code == 200)
    assert (await fixture.client.get(base(fixture), headers=headers[winner])).status_code in {
        404,
        409,
    }


async def test_member_deactivation_serializes_with_real_owner_read_and_preserves_source(
    member_http,
):
    fixture = member_http
    transaction = await imported(fixture.ledger)
    before = source_digest(fixture)
    headers = await fixture.login(fixture.administrator)
    owner_headers = await fixture.login(fixture.owner_a)
    target = await detail(fixture, headers, fixture.owner_a)
    payload = sql_payload(
        fixture,
        fixture.administrator,
        user_id=str(fixture.owner_a.id),
        **mutation(target, active=False),
    )

    async def reader(captured, entered, release):
        async with tenant_transaction(fixture.ledger[0], fixture.owner_a) as context:
            captured["reader_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            scope = await resolve_scope(context, "workspace", [fixture.ledger[3].id])
            assert (
                await finance.get_transaction(context, scope, transaction.id)
            ).facts == transaction.facts
            entered.set()
            await release.wait()

    async def revoker(captured, attempting):
        async with session_scope(fixture.ledger[0]) as session, session.begin():
            await bind_raw(session, fixture, fixture.administrator)
            captured["waiting_pid"] = await session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            captured["result"] = await session.scalar(
                text("SELECT app.tenant_members_change(CAST(:value AS jsonb))"),
                {"value": json.dumps(payload)},
            )

    result = await run_fenced_read(reader, revoker, fixture.migration_engine)
    assert result["result"]["active"] is False
    assert source_digest(fixture) == before
    assert (
        await fixture.client.get(
            "/api/v1/transactions/" + str(transaction.id),
            headers=owner_headers,
            params={"mode": "unified"},
        )
    ).status_code in {404, 409}


async def test_member_sql_writers_and_audit_refuse_unbound_stale_or_direct_access(member_http):
    fixture = member_http
    factory = fixture.ledger[0]
    payload = sql_payload(fixture, fixture.administrator, limit=25, offset=0)
    for function in ("tenant_members_read", "tenant_members_audit"):
        with pytest.raises(DBAPIError) as denied:
            async with session_scope(factory) as session, session.begin():
                await session.scalar(
                    text(f"SELECT app.{function}(CAST(:value AS jsonb))"),
                    {"value": json.dumps(payload)},
                )
        assert denied.value.orig.sqlstate == "42501"
        with pytest.raises(DBAPIError) as stale:
            async with session_scope(factory) as session, session.begin():
                await bind_raw(session, fixture, fixture.administrator)
                await session.scalar(
                    text(f"SELECT app.{function}(CAST(:value AS jsonb))"),
                    {
                        "value": json.dumps(
                            {**payload, "membership_version": payload["membership_version"] + 1}
                        )
                    },
                )
        assert stale.value.orig.sqlstate in {"40001", "42501"}
    with pytest.raises(DBAPIError) as direct:
        async with session_scope(factory) as session, session.begin():
            await bind_raw(session, fixture, fixture.administrator)
            await session.execute(
                text(
                    "UPDATE app.tenant_memberships SET role='tenant_admin' WHERE tenant_id=:tenant AND user_id=:user"
                ),
                {"tenant": fixture.tenant, "user": fixture.specialist.id},
            )
    assert direct.value.orig.sqlstate == "42501"
    async with session_scope(factory) as session, session.begin():
        assert (
            await session.scalar(
                text(
                    "SELECT has_table_privilege(current_user,'app.tenant_member_changes','SELECT')"
                )
            )
            is False
        )
        assert (
            await session.scalar(
                text(
                    "SELECT has_table_privilege(current_user,'app.tenant_member_changes','UPDATE')"
                )
            )
            is False
        )
        for role in ("fincopilot_worker", "fincopilot_analytics"):
            for function in (
                "tenant_members_read",
                "tenant_members_change",
                "tenant_members_audit",
            ):
                assert (
                    await session.scalar(
                        text("SELECT has_function_privilege(:role,:function,'EXECUTE')"),
                        {"role": role, "function": "app." + function + "(jsonb)"},
                    )
                    is False
                )


async def test_reactivation_does_not_restore_old_staff_or_claimed_job_authority(
    member_http, analytics_service
):
    fixture = member_http
    transaction = await imported(fixture.ledger)
    await authorize_customer(fixture, fixture.owner_a, fixture.ledger[3])
    _, delegated = await delegate(fixture)
    assert delegated.status_code == 200, delegated.text
    specialist_headers = await fixture.login(fixture.specialist)
    assert (
        await read(fixture, specialist_headers, object_id=str(transaction.id))
    ).status_code == 200
    enrollment = await enroll(fixture.ledger, analytics_service)
    job, claimed = await attempt(analytics_service, enrollment)
    before = source_digest(fixture)
    headers = await fixture.login(fixture.administrator)
    for user in (fixture.specialist, fixture.owner_a):
        member = await detail(fixture, headers, user)
        removed = await change(fixture, headers, user, mutation(member, active=False))
        assert removed.status_code == 200, removed.text
        restored = await change(fixture, headers, user, mutation(removed.json(), active=True))
        assert restored.status_code == 200, restored.text
    assert (await read(fixture, specialist_headers, object_id=str(transaction.id))).status_code in {
        404,
        409,
    }
    assert (
        await read(fixture, await fixture.login(fixture.specialist), object_id=str(transaction.id))
    ).status_code == 404
    with pytest.raises(FinancialAccessDenied):
        await job_authority.schedule(
            analytics_service.factory,
            analytics_service.principal_id,
            enrollment.grant_id,
            uuid4(),
            enrollment.policy_key,
        )
    with pytest.raises(FinancialAccessDenied):
        async with job_authority.analytics_job_transaction(
            analytics_service.factory,
            analytics_service.principal_id,
            enrollment.grant_id,
            job.job_id,
            claimed.claim_id,
        ):
            pytest.fail(
                "Old claimed job regained financial authority after membership reactivation"
            )
    owner = await fixture.client.get(
        "/api/v1/transactions/" + str(transaction.id),
        headers=await fixture.login(fixture.owner_a),
        params={"mode": "unified"},
    )
    assert owner.status_code == 200, owner.text
    assert owner.json()["id"] == str(transaction.id)
    assert source_digest(fixture) == before
