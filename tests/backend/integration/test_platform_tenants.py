"""P2-48: actual restricted runtime, privilege boundaries and one-use bootstrap."""

import asyncio
import json
import os
import secrets
from uuid import UUID, uuid4

import pytest
from fincopilot_api.database import session_scope
from fincopilot_api.settings import load_settings
from fincopilot_api.tenancy import TenantAccessDenied, eligible_tenants, verified_tenant_transaction
from fincopilot_api.worker.contracts import Envelope, WorkerConfig
from fincopilot_api.worker.store import TerminalFailure, execute
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_browser_tenants import headers, select, session
from test_finance import imported
from test_finance import ledger as ledger
from test_platform_management import bind, browser, browser_headers, enroll, manual
from test_platform_management import management_db as management_db
from test_platform_management import portal as portal
from test_platform_management import tenant_db as tenant_db
from test_public_brand import command, read, write

pytestmark = pytest.mark.integration
BASE = "/api/v1/platform-management/tenants"
TENANT_FIELDS = {
    "tenant_id",
    "slug",
    "display_name",
    "status",
    "revision",
    "bootstrap_id",
    "bootstrap_expires_at",
    "has_admin",
}
PRIVATE = ("platform_tenant_commands", "platform_admin_bootstraps", "platform_registry_preferences")


@pytest.fixture
async def registry(management_db):
    db = management_db
    db.admin, db.invitee, db.manager = db.users
    db.slug = "p248-" + uuid4().hex
    db.reader = enroll(db, db.manager)
    db.writer = enroll(db, db.manager, capability="tenant_lifecycle")
    db.issuer = enroll(db, db.manager, capability="first_admin_bootstrap")
    try:
        yield db
    finally:
        with db.migration_engine.begin() as conn:
            # Only this fixture's nonce-owned rows. The base fixture owns its original tenants.
            users = {"users": [user.id for user in db.users]}
            for table, key in zip(PRIVATE, ("actor_id", "actor_id", "user_id"), strict=True):
                conn.execute(
                    text(f"DELETE FROM app.{table} WHERE {key}=ANY(CAST(:users AS uuid[]))"), users
                )
            for table in ("tenant_memberships", "tenant_settings"):
                conn.execute(
                    text(
                        f"DELETE FROM app.{table} WHERE tenant_id IN (SELECT id FROM app.tenants WHERE slug=:slug)"
                    ),
                    {"slug": db.slug},
                )
            conn.execute(text("DELETE FROM app.tenants WHERE slug=:slug"), {"slug": db.slug})


def grant_fields(grant):
    return {"grant_id": grant["grant_id"], "grant_revision": grant["revision"]}


async def call(db, action, grant=None, *, actor=None, **values):
    payload = {"action": action, **(grant_fields(grant) if grant else {}), **values}
    async with session_scope(db.factory) as runtime, runtime.begin():
        await bind(runtime, actor or db.manager)
        return await runtime.scalar(
            text("SELECT app.platform_tenants(CAST(:payload AS jsonb))"),
            {"payload": json.dumps(payload)},
        )


async def rejected(operation, *states):
    with pytest.raises(DBAPIError) as denied:
        await operation
    assert denied.value.orig.sqlstate in states


def create_payload(db):
    return {"request_id": str(uuid4()), "slug": db.slug, "display_name": "Synthetic Registry"}


async def draft(db):
    row = await call(db, "create", db.writer, **create_payload(db))
    assert set(row) == TENANT_FIELDS
    assert row["status"] == "draft" and not row["has_admin"] and row["bootstrap_id"] is None
    return row


def change(row, **fields):
    return {
        "tenant_id": row["tenant_id"],
        "expected_revision": row["revision"],
        "request_id": str(uuid4()),
        **fields,
    }


def invitation(db, row):
    return change(row, recipient_subject="tenant-" + db.invitee.id.hex)


def acceptance(row):
    return {"invitation_id": row["bootstrap_id"], "request_id": str(uuid4()), "confirmed": True}


async def test_registry_exact_authority_replay_minimization_and_private_storage(registry):
    db = registry
    body = create_payload(db)
    tenant_grant = enroll(db, db.admin, capability="tenant_lifecycle", tenant=db.tenants[0])
    await rejected(call(db, "create", db.reader, **body), "42501")
    await rejected(call(db, "create", tenant_grant, actor=db.admin, **body), "42501")
    await rejected(call(db, "create", db.writer, actor=db.admin, **body), "42501")
    await rejected(call(db, "create", db.writer, **body, role="tenant_admin"), "23514")
    row = await call(db, "create", db.writer, **body)
    assert await call(db, "create", db.writer, **body) == row
    await rejected(call(db, "create", db.writer, **{**body, "display_name": "Changed"}), "40001")
    assert set(row) == TENANT_FIELDS and row["status"] == "draft"
    page = await call(db, "list", db.reader, q=db.slug, status="draft", sort="name", offset=0)
    assert page == {"items": [row], "next_offset": None}
    assert await call(db, "detail", db.reader, tenant_id=row["tenant_id"]) == row
    assert not (await eligible_tenants(db.factory, db.manager)).items
    with db.migration_engine.connect() as conn:
        for table in ("tenant_memberships", "workspaces", "public_brand_heads"):
            assert (
                conn.scalar(
                    text(f"SELECT count(*) FROM app.{table} WHERE tenant_id=:id"),
                    {"id": UUID(row["tenant_id"])},
                )
                == 0
            )
    async with session_scope(db.factory) as runtime, runtime.begin():
        for table in PRIVATE:
            policy = (
                await runtime.execute(
                    text(
                        "SELECT relrowsecurity,relforcerowsecurity,has_table_privilege(oid,'SELECT,UPDATE,INSERT,DELETE') "
                        "FROM pg_class WHERE oid=to_regclass(:name)"
                    ),
                    {"name": "app." + table},
                )
            ).one()
            assert tuple(policy) == (True, True, False)
        for role in ("fincopilot_worker", "fincopilot_analytics"):
            assert (
                await runtime.scalar(
                    text(
                        "SELECT has_function_privilege(:role,'app.platform_tenants(jsonb)','EXECUTE')"
                    ),
                    {"role": role},
                )
                is False
            )


async def test_invite_is_recipient_bound_revocable_and_expires_after_one_day(registry):
    db = registry
    row = await draft(db)
    args = invitation(db, row)
    issued = await call(db, "issue", db.issuer, **args)
    assert await call(db, "issue", db.issuer, **args) == issued
    pending = (await call(db, "inbox", actor=db.invitee))["items"]
    assert len(pending) == 1 and pending[0]["invitation_id"] == issued["bootstrap_id"]
    assert set(pending[0]) == {"invitation_id", "tenant_id", "display_name", "expires_at"}
    assert not (await call(db, "inbox", actor=db.admin))["items"]
    await rejected(call(db, "accept", actor=db.admin, **acceptance(issued)), "42501")
    revoked = await call(
        db, "revoke", db.issuer, **change(issued, invitation_id=issued["bootstrap_id"])
    )
    assert revoked["bootstrap_id"] is None
    await rejected(call(db, "accept", actor=db.invitee, **acceptance(issued)), "42501", "40001")
    second = await call(db, "issue", db.issuer, **invitation(db, revoked))
    assert issued["bootstrap_id"] != second["bootstrap_id"]
    with db.migration_engine.begin() as conn:
        assert (
            conn.scalar(
                text(
                    "UPDATE app.platform_admin_bootstraps SET issued_at=issued_at-interval '25 hours',"
                    "expires_at=expires_at-interval '25 hours' WHERE id=:id "
                    "RETURNING expires_at-issued_at=interval '24 hours'"
                ),
                {"id": UUID(second["bootstrap_id"])},
            )
            is True
        )
    assert not (await call(db, "inbox", actor=db.invitee))["items"]
    await rejected(call(db, "accept", actor=db.invitee, **acceptance(second)), "42501", "40001")


async def test_revoked_then_reissued_management_grant_cannot_revive_invitation(registry):
    db = registry
    row = await draft(db)
    issued = await call(db, "issue", db.issuer, **invitation(db, row))
    cancelled = manual(
        db,
        "revoke",
        {"grant_id": db.issuer["grant_id"], "expected_revision": db.issuer["revision"]},
    )
    enroll(db, db.manager, capability="first_admin_bootstrap", expected=cancelled["revision"])
    assert not (await call(db, "inbox", actor=db.invitee))["items"]
    await rejected(call(db, "accept", actor=db.invitee, **acceptance(issued)), "42501", "40001")
    with db.migration_engine.connect() as conn:
        assert (
            conn.scalar(
                text("SELECT count(*) FROM app.tenant_memberships WHERE tenant_id=:id"),
                {"id": UUID(row["tenant_id"])},
            )
            == 0
        )


async def test_concurrent_confirmations_create_one_admin_without_financial_grants(registry):
    db = registry
    row = await draft(db)
    issued = await call(db, "issue", db.issuer, **invitation(db, row))
    attempts = [acceptance(issued), acceptance(issued)]
    results = await asyncio.gather(
        *(call(db, "accept", actor=db.invitee, **item) for item in attempts), return_exceptions=True
    )
    assert sum(isinstance(result, dict) for result in results) == 1
    win = next(i for i, result in enumerate(results) if isinstance(result, dict))
    denied = results[1 - win]
    assert isinstance(denied, DBAPIError) and denied.orig.sqlstate in {"42501", "40001"}
    active = results[win]
    assert active["has_admin"] and active["status"] == "active"
    assert active["bootstrap_id"] is None and active["revision"] > issued["revision"]
    await rejected(call(db, "issue", db.issuer, **invitation(db, active)), "40001", "42501")
    tenant = UUID(active["tenant_id"])
    async with verified_tenant_transaction(db.factory, db.invitee, tenant) as ctx:
        assert ctx.scope.role == "tenant_admin"
    with db.migration_engine.connect() as conn:
        assert conn.execute(
            text("SELECT user_id,role,status FROM app.tenant_memberships WHERE tenant_id=:id"),
            {"id": tenant},
        ).all() == [(db.invitee.id, "tenant_admin", "active")]
        assert (
            conn.scalar(
                text("SELECT count(*) FROM app.workspaces WHERE tenant_id=:id"), {"id": tenant}
            )
            == 0
        )
        assert conn.execute(
            text(
                "SELECT actor_id,request_id,result_revision FROM app.platform_tenant_commands "
                "WHERE action='accept' AND tenant_id=:id"
            ),
            {"id": tenant},
        ).all() == [(db.invitee.id, UUID(attempts[win]["request_id"]), active["revision"])]


async def test_lifecycle_preserves_membership_but_cannot_restore_session_or_publication(registry):
    db = registry
    tenant = db.tenants[0]
    enroll(db, db.manager, capability="configuration_publish", tenant=tenant)
    await write(db, db.manager, tenant, command())
    assert (await read(db, tenant)).revision == 1
    current = await call(db, "detail", db.reader, tenant_id=str(tenant))
    async with browser(db, db.admin) as current_browser:
        client = current_browser.client
        choice = await select(client, tenant, current_browser.proof)
        assert choice.status_code == 200
        active = choice.json()
        change_args = change(current, confirmed=True, reason="security")
        paused = await call(db, "suspend", db.writer, **change_args)
        assert paused["status"] == "suspended" and paused["revision"] > current["revision"]
        with pytest.raises(TenantAccessDenied):
            async with verified_tenant_transaction(db.factory, db.admin, tenant):
                pytest.fail("Suspended tenant entered")
        await rejected(
            call(db, "archive", db.writer, **change(current, confirmed=True, reason="maintenance")),
            "40001",
        )
        archived = await call(
            db, "archive", db.writer, **change(paused, confirmed=True, reason="customer_request")
        )
        assert archived["status"] == "archived"
        restored = await call(
            db, "reactivate", db.writer, **change(archived, confirmed=True, reason="recovery")
        )
        assert restored["status"] == "active" and restored["revision"] > archived["revision"]
        # This tab never observed suspension. Generation must still rotate.
        fresh = await session(client)
        assert (
            fresh["active_tenant"] is None
            and fresh["session_generation"] != active["session_generation"]
        )
        assert (
            await client.get(f"/api/v1/tenants/{tenant}/settings", headers=headers(active, tenant))
        ).status_code == 409
        assert (await select(client, tenant, fresh)).status_code == 200
    await rejected(read(db, tenant), "42501")
    with db.migration_engine.connect() as conn:
        audit = conn.execute(
            text(
                "SELECT action,reason,actor_id,grant_revision FROM app.platform_tenant_commands "
                "WHERE tenant_id=:id ORDER BY result_revision"
            ),
            {"id": tenant},
        ).all()
        assert audit == [
            (action, reason, db.manager.id, db.writer["revision"])
            for action, reason in (
                ("suspend", "security"),
                ("archive", "customer_request"),
                ("reactivate", "recovery"),
            )
        ]


async def test_preferences_are_personal_and_never_restore_a_stale_pin_or_widen_a_filter(registry):
    db = registry
    other = enroll(db, db.admin)
    row = await call(db, "detail", db.reader, tenant_id=str(db.tenants[0]))
    view = {
        "name": "Only active",
        "q": "Synthetic",
        "status": "active",
        "sort": "name",
        "schema_version": 1,
    }
    values = {
        "request_id": str(uuid4()),
        "expected_revision": 0,
        "pinned_tenant_ids": [str(t) for t in reversed(db.tenants)],
        "saved_views": [view],
    }
    saved = await call(db, "save_preferences", db.reader, **values)
    assert saved["revision"] == 1 and saved["pinned_tenant_ids"] == values["pinned_tenant_ids"]
    assert saved["saved_views"] == [view]
    foreign = await call(db, "preferences", other, actor=db.admin)
    assert foreign["pinned_tenant_ids"] == foreign["saved_views"] == []
    await rejected(
        call(db, "save_preferences", db.reader, **{**values, "request_id": str(uuid4())}), "40001"
    )
    paused = await call(
        db, "suspend", db.writer, **change(row, confirmed=True, reason="maintenance")
    )
    await call(db, "reactivate", db.writer, **change(paused, confirmed=True, reason="recovery"))
    visible = await call(db, "preferences", db.reader)
    assert visible["pinned_tenant_ids"] == [str(db.tenants[1])] and visible["saved_views"] == [view]
    with db.migration_engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE app.platform_registry_preferences SET saved_views=jsonb_set(saved_views,'{0,schema_version}','2'::jsonb) WHERE user_id=:id"
            ),
            {"id": db.manager.id},
        )
    unavailable = await call(db, "preferences", db.reader)
    assert unavailable["incompatible_views"] == 1 and unavailable["saved_views"] == []
    await rejected(
        call(
            db,
            "save_preferences",
            db.reader,
            **{
                **values,
                "request_id": str(uuid4()),
                "expected_revision": unavailable["revision"],
                "pinned_tenant_ids": [],
            },
        ),
        "40001",
    )


async def test_registry_http_requires_browser_authority_and_current_write_proof(registry):
    db = registry
    body = create_payload(db)
    async with browser(db, db.admin) as admin:
        denied = await admin.client.post(BASE, headers=browser_headers(admin.proof), json=body)
        assert denied.status_code == 404
    async with browser(db, db.manager) as operator:
        client = operator.client
        proof = browser_headers(operator.proof)
        for name, value, expected in [
            ("Origin", "https://outside.invalid", 403),
            ("X-CSRF-Token", "0" * 64, 403),
            ("X-Session-Generation", "0" * 64, 409),
        ]:
            response = await client.post(BASE, headers={**proof, name: value}, json=body)
            assert response.status_code == expected
        assert (
            await client.post(BASE, headers=proof, json={**body, "user_id": str(db.manager.id)})
        ).status_code == 422
        created = await client.post(BASE, headers=proof, json=body)
        assert created.status_code == 200
        row = created.json()
        assert row["slug"] == db.slug and row["status"] == "draft"
        assert (await client.get(BASE + "/" + row["tenant_id"], headers=proof)).json() == row
        assert (await client.post(BASE, headers=proof, json=body)).json() == row
        manual(
            db,
            "revoke",
            {"grant_id": db.writer["grant_id"], "expected_revision": db.writer["revision"]},
        )
        assert (await client.post(BASE, headers=proof, json=body)).status_code == 404


async def test_suspension_preserves_real_source_amount_and_consent_without_finance_access(
    ledger, registry
):
    db = registry
    tenant = ledger[3].tenant_id
    transaction = await imported(ledger, amount=-9007199254740993)
    row = await call(db, "detail", db.reader, tenant_id=str(tenant))

    def facts():
        with db.migration_engine.connect() as conn:
            amount = conn.scalar(
                text(
                    "SELECT amount_minor FROM app.transaction_versions WHERE transaction_id=:id AND revision=1"
                ),
                {"id": transaction.id},
            )
            consents = conn.execute(
                text("SELECT * FROM app.consents WHERE workspace_id=:id ORDER BY id"),
                {"id": ledger[3].id},
            ).all()
            return amount, consents

    before = facts()
    assert before[0] == -9007199254740993 and before[1]
    await call(db, "suspend", db.writer, **change(row, confirmed=True, reason="security"))
    assert facts() == before
    for actor in (db.manager, ledger[1]):
        with pytest.raises(TenantAccessDenied):
            async with verified_tenant_transaction(db.factory, actor, tenant):
                pytest.fail("Inactive tenant opened")
        async with session_scope(db.factory) as runtime, runtime.begin():
            await bind(runtime, actor)
            await runtime.execute(
                text("SELECT set_config('fincopilot.tenant_id',:id,true)"), {"id": str(tenant)}
            )
            for table in ("workspaces", "accounts", "transactions", "consents"):
                assert await runtime.scalar(text(f"SELECT count(*) FROM app.{table}")) == 0


async def test_first_admin_http_inbox_needs_exact_identity_and_explicit_confirmation(registry):
    db = registry
    row = await draft(db)
    issue_path = BASE + "/" + row["tenant_id"] + "/bootstrap"
    inbox_path = "/api/v1/platform-management/bootstrap"
    request = invitation(db, row)
    request.pop("tenant_id")
    async with browser(db, db.manager) as operator:
        response = await operator.client.post(
            issue_path, headers=browser_headers(operator.proof), json=request
        )
        assert response.status_code == 200
        assert request["recipient_subject"] not in response.text
        invitation_id = response.json()["bootstrap_id"]
        assert invitation_id is not None

    target = inbox_path + "/" + invitation_id + "/accept"
    body = {"confirmed": True, "request_id": str(uuid4())}
    async with browser(db, db.admin) as wrong:
        proof = browser_headers(wrong.proof)
        assert (await wrong.client.get(inbox_path, headers=proof)).json() == {"items": []}
        assert (await wrong.client.post(target, headers=proof, json=body)).status_code == 404
    async with browser(db, db.invitee) as recipient:
        proof = browser_headers(recipient.proof)
        inbox = await recipient.client.get(inbox_path, headers=proof)
        assert inbox.status_code == 200
        assert len(inbox.json()["items"]) == 1
        assert inbox.json()["items"][0]["invitation_id"] == invitation_id
        assert request["recipient_subject"] not in inbox.text
        rejected_response = await recipient.client.post(
            target, headers=proof, json={**body, "confirmed": False}
        )
        assert rejected_response.status_code == 422
        confirmed = await recipient.client.post(target, headers=proof, json=body)
        assert confirmed.status_code == 200
        assert confirmed.json()["tenant_id"] == row["tenant_id"]
        assert confirmed.json()["status"] == "active"
        assert (await recipient.client.get(inbox_path, headers=proof)).json() == {"items": []}
        assert (await session(recipient.client))["active_tenant"] is None
        assert (await recipient.client.get(BASE, headers=proof)).status_code == 404
        membership = await recipient.client.get("/api/v1/tenants")
        assert membership.status_code == 200
        assert [
            (t["id"], t["role"]) for t in membership.json()["items"] if t["id"] == row["tenant_id"]
        ] == [(row["tenant_id"], "tenant_admin")]


async def test_registry_paging_stable_for_same_display_name_and_literal_search(registry):
    db = registry
    ids = sorted(uuid4() for _ in range(26))
    with db.migration_engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO app.tenants(id,slug,display_name) VALUES (:id,:slug,'Synthetic page')"
            ),
            [{"id": key, "slug": db.slug + "-" + str(index)} for index, key in enumerate(ids)],
        )
    try:
        filters = {"q": db.slug, "status": "active", "sort": "name"}
        first = await call(db, "list", db.reader, **filters, offset=0)
        assert first["next_offset"] == 25 and len(first["items"]) == 25
        second = await call(db, "list", db.reader, **filters, offset=first["next_offset"])
        assert second["next_offset"] is None and len(second["items"]) == 1
        assert [UUID(t["tenant_id"]) for t in first["items"] + second["items"]] == ids
        literal = await call(db, "list", db.reader, **{**filters, "q": db.slug + "%"}, offset=0)
        assert literal == {"items": [], "next_offset": None}
        await rejected(call(db, "list", db.reader, **filters, offset=-1), "23514")
    finally:
        with db.migration_engine.begin() as conn:
            conn.execute(
                text("DELETE FROM app.tenants WHERE id=ANY(CAST(:ids AS uuid[]))"), {"ids": ids}
            )


async def test_archive_cancels_pending_bootstrap_and_cannot_reactivate_without_admin(registry):
    db = registry
    row = await draft(db)
    for subject in ("tenant-" + db.manager.id.hex, "tenant-" + uuid4().hex):
        await rejected(
            call(db, "issue", db.issuer, **change(row, recipient_subject=subject)), "42501"
        )
    issued = await call(db, "issue", db.issuer, **invitation(db, row))
    # Registry-only operators can inspect this draft but cannot recover the invitation.
    reader = enroll(db, db.admin)
    hidden = await call(db, "detail", reader, actor=db.admin, tenant_id=row["tenant_id"])
    assert hidden["bootstrap_id"] is None and hidden["bootstrap_expires_at"] is None
    archived = await call(
        db, "archive", db.writer, **change(issued, confirmed=True, reason="customer_request")
    )
    assert archived["status"] == "archived" and archived["bootstrap_id"] is None
    assert not (await call(db, "inbox", actor=db.invitee))["items"]
    await rejected(call(db, "accept", actor=db.invitee, **acceptance(issued)), "42501")
    await rejected(
        call(db, "reactivate", db.writer, **change(archived, confirmed=True, reason="recovery")),
        "40001",
    )


async def test_reactivated_tenant_rejects_worker_deliveries_from_both_previous_generations(
    ledger, registry
):
    db = registry
    factory, owner, _, workspace, *_ = ledger
    tenant = workspace.tenant_id
    worker = WorkerConfig(
        "amqp://fincopilot:" + secrets.token_hex(32) + "@localhost:5672/fincopilot_demo",
        os.environ.get("FINCOPILOT_SCENARIO_WORKER_DATABASE_URL")
        or os.environ["FINCOPILOT_WORKER_DATABASE_URL"],
        uuid4(),
        load_settings().instance_id,
    )
    scope = uuid4()
    with db.migration_engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE app.tenant_memberships SET role='tenant_admin' WHERE tenant_id=:tenant AND user_id=:owner"
            ),
            {"tenant": tenant, "owner": owner.id},
        )
        conn.execute(
            text(
                "INSERT INTO worker.principals(id,tenant_id,db_role) VALUES (:id,:tenant,'fincopilot_worker')"
            ),
            {"id": worker.principal_id, "tenant": tenant},
        )
        conn.execute(
            text(
                "INSERT INTO worker.scopes(id,tenant_id,principal_id,source_workspace_id,owner_user_id,"
                "purpose,expires_at,consent_id,consent_revision) VALUES (:scope,:tenant,:principal,:workspace,"
                ":owner,'synthetic_demo',clock_timestamp()+interval '1 hour',:consent,:revision)"
            ),
            {
                "scope": scope,
                "tenant": tenant,
                "principal": worker.principal_id,
                "workspace": workspace.id,
                "owner": owner.id,
                "consent": factory.kw["info"]["worker_consent_id"],
                "revision": factory.kw["info"]["worker_consent_revision"],
            },
        )

    def delivery():
        with db.migration_engine.connect() as conn:
            version = conn.scalar(
                text("SELECT version FROM worker.scopes WHERE id=:id AND status='active'"),
                {"id": scope},
            )
        return Envelope(
            version=1,
            tenant_id=tenant,
            scope_ref=scope,
            scope_version=version,
            operation_id=uuid4(),
            correlation_id=uuid4(),
        )

    try:
        row = await call(db, "detail", db.reader, tenant_id=str(tenant))
        before = delivery()
        paused = await call(
            db, "suspend", db.writer, **change(row, confirmed=True, reason="maintenance")
        )
        during = delivery()
        with pytest.raises(TerminalFailure, match="scope_or_operation_denied"):
            execute(worker, during)
        await call(db, "reactivate", db.writer, **change(paused, confirmed=True, reason="recovery"))
        now = delivery()
        assert before.scope_version < during.scope_version < now.scope_version
        for stale in (before, during):
            with pytest.raises(TerminalFailure, match="scope_or_operation_denied"):
                execute(worker, stale)
        assert execute(worker, now) == "completed"
        assert execute(worker, now) == "duplicate"
        with db.migration_engine.connect() as conn:
            assert (
                conn.scalar(
                    text("SELECT count(*) FROM worker.effects WHERE scope_ref=:scope"),
                    {"scope": scope},
                )
                == 1
            )
    finally:
        with db.migration_engine.begin() as conn:
            for table in ("effects", "executions", "scopes", "principals"):
                conn.execute(
                    text(f"DELETE FROM worker.{table} WHERE tenant_id=:tenant"), {"tenant": tenant}
                )
