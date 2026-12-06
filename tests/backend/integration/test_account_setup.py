"""Source-bound account setup on actual non-bypass PostgreSQL and BFF sessions."""

import asyncio
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import account_setup, connectors, finance, privacy, workspaces
from fincopilot_api.connectors import ConnectorFailure
from fincopilot_api.finance_contracts import AccountView
from fincopilot_api.providers.quiltt import ConnectorSnapshot
from fincopilot_api.workspace_authorization import resolve_scope
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_connectors import GENERATION, begin, finish
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant
from test_privacy import privacy_http as privacy_http
from test_sandbox_connector import callback, launch
from test_sandbox_connector import sandbox as sandbox

pytestmark = pytest.mark.integration


def remove_imports(engine, tenant):
    with engine.begin() as db:
        ids = (
            db.execute(
                text(
                    "SELECT connection_id FROM app.provider_source_bindings WHERE tenant_id=:tenant"
                ),
                {"tenant": tenant},
            )
            .scalars()
            .all()
        )
        for table in ("account_external_refs", "provider_source_bindings"):
            db.execute(text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"), {"tenant": tenant})
        for connection in ids:
            db.execute(
                text("DELETE FROM app.accounts WHERE tenant_id=:tenant AND connection_id=:id"),
                {"tenant": tenant, "id": connection},
            )
            db.execute(
                text("DELETE FROM app.connections WHERE tenant_id=:tenant AND id=:id"),
                {"tenant": tenant, "id": connection},
            )


@pytest.fixture
async def verified(ledger, migration_engine):
    value, attempt = await begin(ledger)
    await finish(ledger, value, attempt)
    try:
        yield attempt.id, account_setup.DiscoverAccounts(issuer="mock", nonce=value.nonce)
    finally:
        tenant = ledger[3].tenant_id
        remove_imports(migration_engine, tenant)
        with migration_engine.begin() as db:
            for table in (
                "connector_verified_accounts",
                "connector_attempts",
                "provider_profile_leases",
                "provider_profile_scopes",
                "provider_profile_contexts",
                "provider_profiles",
                "provider_configurations",
            ):
                db.execute(
                    text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"), {"tenant": tenant}
                )


@pytest.fixture
async def http_cleanup(privacy_http, ledger, migration_engine):
    yield
    tenant = ledger[3].tenant_id
    remove_imports(migration_engine, tenant)
    with migration_engine.begin() as db:
        for table in (
            "connector_verified_accounts",
            "connector_attempts",
            "provider_profile_leases",
            "provider_profile_scopes",
            "provider_profile_contexts",
            "provider_profiles",
            "provider_configurations",
        ):
            db.execute(text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"), {"tenant": tenant})


@pytest.fixture
async def sandbox_inventory(ledger, sandbox, migration_engine):
    value, attempt = await launch(ledger, sandbox)
    try:
        yield value, attempt
    finally:
        remove_imports(migration_engine, ledger[3].tenant_id)


async def discovered(ledger, verified):
    factory, actor, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        return await account_setup.discover(context, *verified, GENERATION)


async def test_all_verified_inventory_idempotent_no_financial_import_or_ownership_guess(
    ledger, verified
):
    first = await discovered(ledger, verified)
    assert len(first.items) == 2 and all(i.state == "imported" for i in first.items)
    assert await discovered(ledger, verified) == first
    factory, actor, _, personal, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        for item in first.items:
            account = await finance.get_account(context, scope, item.account_id)
            assert account.source_workspace_id == personal.id
            assert account.details.usage == account.details.ownership == "unknown"
            assert AccountView.from_entity(account, personal.tenant_id).provider == "mock"
        assert (
            await context.session.execute(text("SELECT count(*) FROM app.transactions"))
        ).scalar_one() == 0
        assert (
            await context.session.execute(text("SELECT count(*) FROM app.balance_snapshots"))
        ).scalar_one() == 0


async def test_complete_inventory_beyond_default_list_page_is_not_truncated(
    ledger, verified, migration_engine
):
    # Maintenance supplies a synthetic receipt inventory; no external provider claim.
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO app.connector_verified_accounts(tenant_id,attempt_id,context_id,workspace_id,external_account_id,kind,currency) "
                "SELECT tenant_id,id,context_id,workspace_id,'synthetic-'||n,'checking','USD' "
                "FROM app.connector_attempts CROSS JOIN generate_series(1,60) n WHERE id=:id"
            ),
            {"id": verified[0]},
        )
    result = await discovered(ledger, verified)
    assert len(result.items) == 62 and len({i.account_id for i in result.items}) == 62
    assert await discovered(ledger, verified) == result


async def test_parallel_discovery_has_one_canonical_identity_per_scoped_ref(ledger, verified):
    results = await asyncio.gather(discovered(ledger, verified), discovered(ledger, verified))
    assert results[0] == results[1]


@pytest.mark.parametrize(
    "change",
    ["nonce", "browser", "actor", "tenant", "issuer", "cancelled", "expired", "consent", "config"],
)
async def test_discovery_rejects_forgery_stale_revocation_without_effect(
    ledger, verified, second_tenant, migration_engine, change
):
    factory, actor, stranger, personal, *_ = ledger
    selected, user, value, generation = factory, actor, verified[1], GENERATION
    if change == "nonce":
        value = value.model_copy(update={"nonce": "f" * 64})
    if change == "browser":
        generation = "f" * 64
    if change == "actor":
        user = stranger
    if change == "tenant":
        selected = second_tenant[0]
    if change == "issuer":
        value = value.model_copy(update={"issuer": "quiltt"})
    if change == "cancelled":
        intent, attempt = await begin(ledger)
        async with tenant_transaction(factory, actor) as context:
            await connectors.cancel(context, attempt.id, intent.nonce, GENERATION)
        verified = (attempt.id, account_setup.DiscoverAccounts(issuer="mock", nonce=intent.nonce))
        value = verified[1]
    if change in {"expired", "config"}:
        with migration_engine.begin() as db:
            if change == "expired":
                # Isolated fixture clock shift, using the existing harness pattern;
                # no runtime privilege or product trigger changes.
                db.execute(
                    text("ALTER TABLE app.connector_attempts DISABLE TRIGGER connector_identity")
                )
                try:
                    db.execute(
                        text(
                            "UPDATE app.connector_attempts SET created_at=created_at-interval '10 minutes',expires_at=expires_at-interval '10 minutes' WHERE id=:id"
                        ),
                        {"id": verified[0]},
                    )
                finally:
                    db.execute(
                        text("ALTER TABLE app.connector_attempts ENABLE TRIGGER connector_identity")
                    )
            if change == "config":
                db.execute(
                    text(
                        "UPDATE app.provider_configurations SET status='revoked',generation=generation+1 WHERE tenant_id=:tenant"
                    ),
                    {"tenant": personal.tenant_id},
                )
    if change == "consent":
        async with tenant_transaction(factory, actor) as context:
            for grant in await privacy.list_consents(context, limit=100):
                if grant.purpose == "financial_data":
                    await privacy.revoke(context, grant.id)
    with pytest.raises(ConnectorFailure):
        async with tenant_transaction(selected, user) as context:
            await account_setup.discover(context, verified[0], value, generation)
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT count(*) FROM app.provider_source_bindings WHERE tenant_id=:tenant"),
                {"tenant": personal.tenant_id},
            ).scalar_one()
            == 0
        )


@pytest.mark.parametrize("currency", [None, "JPY", "USD"])
async def test_sandbox_currency_unknown_or_unsupported_is_never_invented(
    ledger, sandbox, sandbox_inventory, monkeypatch, currency
):
    value, attempt = sandbox_inventory
    service, _, reader = sandbox
    original = reader.connector_snapshot

    async def snapshot(session):
        data = (await original(session)).model_dump(by_alias=True)
        for item in data["accounts"]:
            item["currencyCode"] = currency
        return ConnectorSnapshot.model_validate(data)

    monkeypatch.setattr(reader, "connector_snapshot", snapshot)
    reader.connected = True
    factory, actor, _, personal, *_ = ledger
    await service.complete(
        actor, personal.tenant_id, attempt.id, callback(value, attempt), GENERATION
    )
    proof = account_setup.DiscoverAccounts(issuer="quiltt", nonce=value.nonce)
    async with tenant_transaction(factory, actor) as context:
        result = await account_setup.discover(context, attempt.id, proof, GENERATION)
        assert len(result.items) == 1
        if currency != "USD":
            assert result.items[0].state == "needs_review" and result.items[0].account_id is None
        else:
            assert result.items[0].state == "imported" and result.items[0].account_id is not None
            scope = await resolve_scope(context, "unified", None)
            account = await finance.get_account(context, scope, result.items[0].account_id)
            assert AccountView.from_entity(account, personal.tenant_id).provider == "quiltt"
            assert (
                account.details.ownership == "unknown" and account.details.account_type == "other"
            )
    async with tenant_transaction(factory, actor) as context:
        assert await account_setup.discover(context, attempt.id, proof, GENERATION) == result


async def test_designation_history_does_not_move_source_ownership_or_grant_access(
    ledger, verified, second_tenant, migration_engine
):
    result = await discovered(ledger, verified)
    account = result.items[0].account_id
    factory, actor, stranger, personal, business, *_ = ledger
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO app.memberships(id,tenant_id,workspace_id,user_id,role) VALUES(gen_random_uuid(),:tenant,:workspace,:user,'Accountant')"
            ),
            {"tenant": personal.tenant_id, "workspace": business.id, "user": stranger.id},
        )
    async with tenant_transaction(factory, actor) as context:
        assert await account_setup.current_designation(context, account) is None
        current = await account_setup.designate(
            context,
            account,
            account_setup.DesignationWrite(
                expected_revision=0, designation="business", target_workspace_id=business.id
            ),
        )
        assert current.revision == 1 and current.source_workspace_id == personal.id
    async with tenant_transaction(factory, stranger) as context:
        # Actual target membership must still reveal no source or designation.
        assert not (
            await context.session.execute(
                text("SELECT id FROM app.accounts WHERE id=:id"), {"id": account}
            )
        ).all()
        assert not (
            await context.session.execute(text("SELECT id FROM app.account_designations"))
        ).all()
    async with tenant_transaction(factory, actor) as context:
        current = await account_setup.designate(
            context,
            account,
            account_setup.DesignationWrite(expected_revision=1, designation="mixed"),
        )
        assert current.revision == 2 and current.target_workspace_id is None
        source = (
            await context.session.execute(
                text("SELECT ownership,usage,source_workspace_id FROM app.accounts WHERE id=:id"),
                {"id": account},
            )
        ).one()
        assert tuple(source) == ("unknown", "unknown", personal.id)
        assert (
            await context.session.execute(
                text("SELECT count(*) FROM app.account_designations WHERE account_id=:id"),
                {"id": account},
            )
        ).scalar_one() == 2
        home = await workspaces.create_workspace(
            context, workspaces.WorkspaceCreate(name="Synthetic home", type="household")
        )
        for revision, designation, target in (
            (2, "personal", None),
            (3, "household", home.id),
            (4, "unknown", None),
        ):
            current = await account_setup.designate(
                context,
                account,
                account_setup.DesignationWrite(
                    expected_revision=revision, designation=designation, target_workspace_id=target
                ),
            )
            assert current.revision == revision + 1 and current.designation == designation
    for selected, user in ((factory, stranger), (second_tenant[0], actor)):
        async with tenant_transaction(selected, user) as context:
            assert not (
                await context.session.execute(text("SELECT id FROM app.account_designations"))
            ).all()
            with pytest.raises(ConnectorFailure):
                await account_setup.current_designation(context, account)


@pytest.mark.parametrize(
    "designation,target_index",
    [
        ("business", None),
        ("business", 3),
        ("business", 6),
        ("household", 4),
        ("personal", 4),
        ("mixed", 4),
    ],
)
async def test_wrong_missing_or_foreign_target_never_changes_valid_designation(
    ledger, verified, designation, target_index
):
    account = (await discovered(ledger, verified)).items[0].account_id
    factory, actor, *_ = ledger
    with pytest.raises(ConnectorFailure):
        async with tenant_transaction(factory, actor) as context:
            await account_setup.designate(
                context,
                account,
                account_setup.DesignationWrite(
                    expected_revision=0,
                    designation=designation,
                    target_workspace_id=None if target_index is None else ledger[target_index].id,
                ),
            )
    async with tenant_transaction(factory, actor) as context:
        assert await account_setup.current_designation(context, account) is None


async def test_optimistic_revision_race_and_direct_dml_are_denied(ledger, verified):
    account = (await discovered(ledger, verified)).items[0].account_id
    factory, actor, *_ = ledger

    async def write():
        async with tenant_transaction(factory, actor) as context:
            return await account_setup.designate(
                context,
                account,
                account_setup.DesignationWrite(expected_revision=0, designation="personal"),
            )

    results = await asyncio.gather(write(), write(), return_exceptions=True)
    assert sum(isinstance(r, ConnectorFailure) for r in results) == 1
    async with tenant_transaction(factory, actor) as context:
        assert (await account_setup.current_designation(context, account)).revision == 1
    for query in (
        "UPDATE app.account_designations SET designation='mixed'",
        "DELETE FROM app.account_designations",
        "SELECT app.account_inventory('mock',NULL,NULL,NULL)",
    ):
        with pytest.raises(DBAPIError):
            async with tenant_transaction(factory, actor) as context:
                await context.session.execute(text(query))


async def test_bff_discovery_csrf_browser_generation_and_source_isolation(
    privacy_http, http_cleanup
):
    client, login, actor, _, workspace, _ = privacy_http
    headers = await login(actor)
    body = {
        "workspace_id": str(workspace.id),
        "request_id": str(uuid4()),
        "nonce": "a" * 64,
        "confirmed": True,
        "consent_version": "phase0-synthetic-v1",
    }
    start = (await client.post("/api/v1/connectors", json=body, headers=headers)).json()
    completed = await client.post(
        f"/api/v1/connectors/{start['id']}/complete",
        headers=headers,
        json={"nonce": body["nonce"], "issuer": "mock", "connection_id": start["connection_hint"]},
    )
    assert completed.status_code == 200
    path = f"/api/v1/account-discovery/{start['id']}"
    proof = {"nonce": body["nonce"], "issuer": "mock"}
    for missing in ("Origin", "X-CSRF-Token"):
        assert (
            await client.post(
                path, json=proof, headers={k: v for k, v in headers.items() if k != missing}
            )
        ).status_code == 403
    assert (
        await client.post(path, json=proof, headers={**headers, "X-Session-Generation": "f" * 64})
    ).status_code == 409
    assert (
        await client.post(path, json={**proof, "account_id": str(uuid4())}, headers=headers)
    ).status_code == 422
    response = await client.post(path, json=proof, headers=headers)
    assert response.status_code == 200 and len(response.json()["items"]) == 2
    identity = response.json()["items"][0]["account_id"]
    designation_path = f"/api/v1/accounts/{identity}/designation"
    saved = await client.post(
        designation_path, json={"expected_revision": 0, "designation": "mixed"}, headers=headers
    )
    assert saved.status_code == 200 and saved.json()["revision"] == 1
    assert (await client.get(designation_path, headers=headers)).json() == saved.json()
    assert (
        await client.post(
            designation_path,
            json={"expected_revision": 0, "designation": "personal"},
            headers=headers,
        )
    ).status_code == 409
