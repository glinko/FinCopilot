"""Actual non-bypass PostgreSQL balance persistence and source choice."""

import asyncio
import json
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import balance_sync, connection_lifecycle, privacy, reconciliation
from fincopilot_api.providers.contracts import ProviderBalance
from fincopilot_api.providers.quiltt import Account
from fincopilot_financial_domain.models import BalanceInput
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_initial_sync import ledger as ledger
from test_initial_sync import sandbox as sandbox
from test_initial_sync import second_tenant as second_tenant
from test_initial_sync import source as source
from test_privacy import privacy_http as privacy_http
from test_reconciliation import mock_binding as mock_binding
from test_reconciliation import recon_source as recon_source

pytestmark = pytest.mark.integration
NOW = datetime(2026, 12, 7, tzinfo=timezone.utc)


@pytest.fixture
async def sync_source(ledger, sandbox, source, migration_engine):
    # Balance synchronization has no broker dependency. Reuse the actual
    # Sandbox/Owner source setup, without the transaction worker fixture which
    # intentionally skips when its separate broker profile is unavailable.
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        view = await connection_lifecycle.current(context, source[0])
        await context.session.execute(
            text("SELECT app.lifecycle_observe(:id,:generation,:revision,'SYNCED',NULL)"),
            {"id": source[0], "generation": view.generation, "revision": view.revision},
        )
        binding = await context.session.scalar(
            text("SELECT id FROM app.provider_source_bindings WHERE connection_id=:id"),
            {"id": source[0]},
        )
    # Existing account-alias fixtures consume only the binding in this module;
    # no WorkerConfig or worker execution is simulated.
    yield binding, None, None


@pytest.fixture
async def selected(mock_binding, ledger, migration_engine):
    try:
        yield mock_binding[0]
    finally:
        with migration_engine.begin() as db:
            params = {"tenant": ledger[3].tenant_id}
            db.execute(
                text("DELETE FROM app.balance_source_choices WHERE tenant_id=:tenant"), params
            )
            db.execute(
                text(
                    "DELETE FROM app.balance_snapshots WHERE tenant_id=:tenant AND binding_id IS NOT NULL"
                ),
                params,
            )


async def prepare(ledger, binding):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await balance_sync.prepare(context, binding)


async def commit(ledger, scope, *rows):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await balance_sync.commit(context, scope, rows, NOW)


def mock(scope, key="synthetic", amount=12345, at=NOW):
    return ProviderBalance(
        scope.accounts[0].external_id,
        key,
        BalanceInput(Money(amount, "USD", 2) if amount is not None else None, None, observed_at=at),
    )


async def test_repeat_conflict_and_out_of_order_selection(selected, ledger, migration_engine):
    scope = await prepare(ledger, selected)
    first = await commit(ledger, scope, mock(scope, amount=9007199254740993))
    assert await commit(ledger, scope, mock(scope, amount=9007199254740993)) == first
    with pytest.raises(DBAPIError) as error:
        await commit(ledger, scope, mock(scope, amount=2))
    assert error.value.orig.sqlstate == "40001"
    await commit(ledger, scope, mock(scope, "older", 50, NOW - timedelta(days=2)))
    await commit(ledger, scope, mock(scope, "unknown", None, None))
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        rows = (
            await context.session.execute(
                text(
                    "SELECT current_minor,observed_at,retrieved_at,timestamp_source,timestamp_precision FROM app.balance_history WHERE display_account_id=:id AND source_current ORDER BY observed_at DESC NULLS LAST,recorded_at DESC"
                ),
                {"id": scope.accounts[0].id},
            )
        ).all()
    assert len(rows) == 3 and rows[0][0] == 9007199254740993 and rows[0][1] == NOW
    assert (
        rows[2][0] is rows[2][1] is None
        and rows[2][2] == NOW
        and rows[2][3:] == ("unknown", "unknown")
    )


async def test_concurrent_replays_have_one_observation(selected, ledger, migration_engine):
    scope = await prepare(ledger, selected)
    a, b = await asyncio.gather(
        commit(ledger, scope, mock(scope)), commit(ledger, scope, mock(scope))
    )
    assert a == b and len(a) == 1
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT count(*) FROM app.balance_snapshots WHERE binding_id=:id"),
                {"id": selected},
            ).scalar_one()
            == 1
        )


@pytest.mark.parametrize("invalid", ["currency", "raw"])
async def test_sql_batch_atomicity_and_forged_facts_reject(
    selected, ledger, migration_engine, invalid
):
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO app.account_external_refs(tenant_id,workspace_id,connection_id,binding_id,account_id,external_id,proof_digest) VALUES(:tenant,:workspace,:connection,:binding,:account,'card',repeat('f',64))"
            ),
            {
                "tenant": ledger[3].tenant_id,
                "workspace": ledger[3].id,
                "connection": ledger[7].id,
                "binding": selected,
                "account": ledger[9].id,
            },
        )
    scope = await prepare(ledger, selected)
    assert len(scope.accounts) == 2
    first = balance_sync.normalize(scope, (mock(scope),))[0]
    second = balance_sync.normalize(
        scope,
        (
            ProviderBalance(
                scope.accounts[1].external_id,
                "second",
                BalanceInput(Money(12345, "USD", 2), None, observed_at=NOW),
            ),
        ),
    )[0]
    if invalid == "currency":
        second["currency"] = "EUR"
    else:
        second["raw_values"]["current"] = "999"
    with pytest.raises(DBAPIError) as error:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await context.session.scalar(
                text(
                    "SELECT app.balance_commit(:binding,CAST(:proof AS jsonb),CAST(:rows AS jsonb),:retrieved)"
                ),
                {
                    "binding": selected,
                    "proof": json.dumps(scope.proof),
                    "rows": json.dumps([first, second]),
                    "retrieved": NOW,
                },
            )
    assert error.value.orig.sqlstate == "23514"
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT count(*) FROM app.balance_snapshots WHERE binding_id=:id"),
                {"id": selected},
            ).scalar_one()
            == 0
        )


@pytest.mark.parametrize(
    "change", ["binding", "configuration", "consent", "lifecycle", "semantics"]
)
async def test_stale_work_cannot_persist(selected, ledger, migration_engine, change):
    scope = await prepare(ledger, selected)
    if change == "consent":
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await privacy.revoke(context, UUID(str(scope.proof["consent"])))
    with migration_engine.begin() as db:
        if change == "binding":
            db.execute(
                text(
                    "UPDATE app.provider_source_bindings SET generation=generation+1 WHERE id=:id"
                ),
                {"id": selected},
            )
        elif change == "configuration":
            db.execute(
                text(
                    "UPDATE app.provider_configurations SET generation=generation+1 WHERE id=(SELECT configuration_id FROM app.provider_source_bindings WHERE id=:id)"
                ),
                {"id": selected},
            )
        elif change == "consent":
            pass  # Revoked through the real versioned Owner operation above.
        elif change == "semantics":
            db.execute(
                text("UPDATE app.accounts SET usage='personal' WHERE id=:id"),
                {"id": scope.accounts[0].id},
            )
        else:
            db.execute(
                text(
                    "UPDATE app.connection_lifecycle SET control='disconnected' WHERE connection_id=(SELECT connection_id FROM app.provider_source_bindings WHERE id=:id)"
                ),
                {"id": selected},
            )
    with pytest.raises(DBAPIError) as error:
        await commit(ledger, scope, mock(scope))
    assert error.value.orig.sqlstate == "42501"
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT count(*) FROM app.balance_snapshots WHERE binding_id=:id"),
                {"id": selected},
            ).scalar_one()
            == 0
        )


async def test_wrong_owner_cross_tenant_and_direct_writes_denied(selected, ledger, second_tenant):
    scope = await prepare(ledger, selected)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        with pytest.raises(DBAPIError) as error:
            await context.session.execute(
                text("UPDATE app.balance_snapshots SET current_minor=0 WHERE account_id=:id"),
                {"id": scope.accounts[0].id},
            )
        assert error.value.orig.sqlstate == "42501"
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        with pytest.raises(DBAPIError) as error:
            await balance_sync.prepare(context, selected)
        assert error.value.orig.sqlstate == "42501"
    async with tenant_transaction(second_tenant[0], ledger[1]) as context:
        with pytest.raises(DBAPIError) as error:
            await balance_sync.prepare(context, selected)
        assert error.value.orig.sqlstate == "42501"


async def test_balance_cutover_independent_of_transaction_source(
    selected, recon_source, ledger, migration_engine
):
    canonical = await prepare(ledger, selected)
    # This golden case models a verified checking alias; the shared fixture's
    # generic DEPOSITORY record intentionally has canonical type other.
    original = await prepare(ledger, recon_source[0])
    with migration_engine.begin() as db:
        db.execute(
            text("UPDATE app.accounts SET account_type='checking' WHERE id=:id"),
            {"id": original.accounts[0].id},
        )
    incoming = await prepare(ledger, recon_source[0])
    await commit(ledger, canonical, mock(canonical, amount=11100))
    row = Account.model_validate(
        {
            "id": incoming.accounts[0].external_id,
            "kind": "DEPOSITORY",
            "currencyCode": "USD",
            "provider": "MOCK",
            "balance": {
                "id": "bal_synthetic",
                "at": NOW,
                "source": "SYNC",
                "current": Decimal("222.00"),
                "available": None,
                "limit": None,
            },
        }
    )
    await commit(ledger, incoming, row)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await reconciliation.link_accounts(
            context,
            incoming.binding,
            incoming.accounts[0].id,
            canonical.binding,
            canonical.accounts[0].id,
            uuid4(),
        )
        await reconciliation.choose_source(
            context, canonical.binding, canonical.accounts[0].id, 0, uuid4()
        )
        key = uuid4()
        first = await balance_sync.choose_source(
            context, canonical.accounts[0].id, incoming.binding, 0, key
        )
        assert (
            await balance_sync.choose_source(
                context, canonical.accounts[0].id, incoming.binding, 0, key
            )
            == first
        )
        history = (
            await context.session.execute(
                text(
                    "SELECT current_minor,source_current FROM app.balance_history WHERE display_account_id=:id ORDER BY current_minor"
                ),
                {"id": canonical.accounts[0].id},
            )
        ).all()
        assert history == [(11100, False), (22200, True)]
        await balance_sync.choose_source(
            context, canonical.accounts[0].id, canonical.binding, 1, uuid4()
        )
        assert (
            await context.session.scalar(
                text(
                    "SELECT current_minor FROM app.balance_history WHERE display_account_id=:id AND source_current"
                ),
                {"id": canonical.accounts[0].id},
            )
            == 11100
        )
    # Private transaction-choice metadata stays unreadable to the app role.
    # Inspect only through this synthetic fixture's migration connection after
    # the Owner transaction has committed.
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text(
                    "SELECT binding_id FROM app.reconciliation_source_choices WHERE account_id=:id ORDER BY revision DESC LIMIT 1"
                ),
                {"id": canonical.accounts[0].id},
            ).scalar_one()
            == canonical.binding
        )


async def test_unconfirmed_mapping_and_stale_choice_revision_deny(selected, recon_source, ledger):
    canonical = await prepare(ledger, selected)
    with pytest.raises(DBAPIError) as error:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await balance_sync.choose_source(
                context, canonical.accounts[0].id, recon_source[0], 0, uuid4()
            )
    assert error.value.orig.sqlstate == "42501"
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await balance_sync.choose_source(
            context, canonical.accounts[0].id, canonical.binding, 0, uuid4()
        )
    with pytest.raises(DBAPIError) as error:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await balance_sync.choose_source(
                context, canonical.accounts[0].id, canonical.binding, 0, uuid4()
            )
    assert error.value.orig.sqlstate == "40001"


@pytest.mark.parametrize(
    "kind,wire,currency,limit",
    [
        ("credit_card", "CREDIT", "USD", "-15000"),
        ("credit_card", "CREDIT", "USD", "15000"),
        ("loan", "LOAN", "EUR", None),
    ],
)
async def test_quiltt_debt_original_signs_exact_sql(
    selected, recon_source, ledger, migration_engine, kind, wire, currency, limit
):
    initial = await prepare(ledger, recon_source[0])
    # Fictional fixture semantics, before any observation exists. No live account
    # or vendor capability is altered by this synthetic golden case.
    with migration_engine.begin() as db:
        db.execute(
            text("UPDATE app.accounts SET account_type=:kind,currency=:currency WHERE id=:id"),
            {"kind": kind, "currency": currency, "id": initial.accounts[0].id},
        )
    scope = await prepare(ledger, recon_source[0])
    row = Account.model_validate(
        {
            "id": scope.accounts[0].external_id,
            "kind": wire,
            "currencyCode": currency,
            "provider": "MOCK",
            "balance": {
                "id": "bal_synthetic_debt",
                "at": NOW,
                "source": "SYNC",
                "current": Decimal("-2134.34"),
                "available": Decimal("12665.66"),
                "limit": Decimal(limit) if limit is not None else None,
            },
        }
    )
    (observation,) = await commit(ledger, scope, row)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        result = (
            await context.session.execute(
                text(
                    "SELECT currency,current_minor,available_minor,available_credit_minor,credit_limit_minor,raw_values FROM app.balance_snapshots WHERE id=:id"
                ),
                {"id": observation},
            )
        ).one()
        assert result[:5] == (
            currency,
            213434,
            None,
            1266566 if kind == "credit_card" else None,
            1500000 if limit is not None else None,
        )
        assert result[5]["current"] == "-213434" and result[5]["limit"] == (
            str(int(Decimal(limit) * 100)) if limit is not None else None
        )


async def test_service_fetch_outside_transaction_and_recheck(selected, ledger, migration_engine):
    @asynccontextmanager
    async def readers(scope):
        class Reader:
            async def fetch(self, selected_scope):
                assert selected_scope == scope
                with migration_engine.begin() as db:
                    db.execute(
                        text(
                            "UPDATE app.provider_source_bindings SET generation=generation+1 WHERE id=:id"
                        ),
                        {"id": selected},
                    )
                return (mock(scope),)

        yield Reader()

    with pytest.raises(DBAPIError) as error:
        await balance_sync.synchronize(ledger[0], ledger[1], ledger[3].tenant_id, selected, readers)
    assert error.value.orig.sqlstate == "42501"


async def test_unknown_quiltt_account_keeps_exact_original_not_inferred_cash(
    selected, recon_source, ledger
):
    scope = await prepare(ledger, recon_source[0])
    assert scope.accounts[0].account_type == "other"
    row = Account.model_validate(
        {
            "id": scope.accounts[0].external_id,
            "kind": "DEPOSITORY",
            "currencyCode": "USD",
            "provider": "MOCK",
            "balance": {
                "id": "bal_unknown",
                "at": None,
                "source": "SYNC",
                "current": Decimal("123.45"),
                "available": None,
                "limit": None,
            },
        }
    )
    (identity,) = await commit(ledger, scope, row)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        result = (
            await context.session.execute(
                text(
                    "SELECT current_minor,available_minor,raw_values,timestamp_source FROM app.balance_snapshots WHERE id=:id"
                ),
                {"id": identity},
            )
        ).one()
    assert (
        result[0] is result[1] is None
        and result[2]["current"] == "12345"
        and result[3] == "unknown"
    )


async def test_public_history_current_cash_and_revoked_visibility(selected, ledger, privacy_http):
    scope = await prepare(ledger, selected)
    await commit(ledger, scope, mock(scope, amount=10000))
    await commit(ledger, scope, mock(scope, "late", 20000, NOW - timedelta(days=1)))
    client, login, actor, stranger, workspace, _ = privacy_http
    headers = await login(actor)
    params = {"mode": "workspace", "workspace_id": str(workspace.id)}
    response = await client.get(
        "/api/v1/accounts/" + str(scope.accounts[0].id) + "/balances",
        params=params,
        headers=headers,
    )
    assert response.status_code == 200
    history = response.json()
    assert len(history) == 2 and all(
        row["binding_id"] == str(selected) and row["timestamp_source"] == "provider_record"
        for row in history
    )
    response = await client.get("/api/v1/summary/cash", params=params, headers=headers)
    assert response.status_code == 200
    assert response.json()["groups"][0]["known_current_minor"] == "10000"
    headers = await login(stranger)
    assert (
        await client.get(
            "/api/v1/accounts/" + str(scope.accounts[0].id) + "/balances",
            params=params,
            headers=headers,
        )
    ).status_code in {403, 404}
    async with tenant_transaction(ledger[0], actor) as context:
        await context.session.execute(
            text("SELECT app.privacy_revoke(:id)"), {"id": scope.proof["consent"]}
        )
        assert (
            await context.session.scalar(
                text("SELECT count(*) FROM app.balance_history WHERE display_account_id=:id"),
                {"id": scope.accounts[0].id},
            )
            == 0
        )
