"""Actual restricted SQL claim/writer with fixed synthetic Quiltt HTTP responses."""

import json
from contextlib import asynccontextmanager
from uuid import uuid4

import httpx2 as httpx
import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import (
    analytics_history,
    balance_sync,
    connection_lifecycle,
    finance,
    initial_sync,
)
from fincopilot_api.initial_sync import CursorVault
from fincopilot_api.providers import quiltt, sync_runtime
from fincopilot_api.providers.sync_pages import QuilttBalanceReader, QuilttBankReader
from fincopilot_api.worker.store import TerminalFailure
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.money import Money
from pydantic import SecretStr
from sqlalchemy import text
from test_account_setup import remove_imports
from test_finance import ledger as ledger
from test_initial_sync import clear_sync_metadata, execute_page, start
from test_mock_scenarios import service as service
from test_quiltt_origin import discover, verified
from test_sandbox_connector import sandbox as sandbox

pytestmark = pytest.mark.integration


@pytest.fixture
async def pipeline_cleanup(ledger, sandbox, service, migration_engine):
    try:
        yield
    finally:
        clear_sync_metadata(migration_engine, ledger[3].tenant_id)
        with migration_engine.begin() as db:
            params = {"tenant": ledger[3].tenant_id}
            transactions = "SELECT id FROM app.transactions WHERE tenant_id=:tenant"
            for table in ("classifications", "transaction_versions"):
                db.execute(
                    text(f"DELETE FROM app.{table} WHERE transaction_id IN ({transactions})"),
                    params,
                )
            db.execute(text("DELETE FROM app.transactions WHERE tenant_id=:tenant"), params)
        remove_imports(migration_engine, ledger[3].tenant_id)


@pytest.mark.parametrize("sandbox", ["MOCK", "PLAID", "MX", "FINICITY"], indirect=True)
async def test_actual_origin_claim_http_normalization_and_canonical_writer_pipeline(
    ledger, sandbox, service, migration_engine, pipeline_cleanup, monkeypatch
):
    value, attempt = await verified(ledger, sandbox)
    imported = await discover(ledger, value, attempt)
    account_id = imported.items[0].account_id
    factory, actor, _, workspace, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        binding, connection = (
            await context.session.execute(
                text(
                    "SELECT binding_id,connection_id FROM app.account_external_refs WHERE account_id=:account"
                ),
                {"account": account_id},
            )
        ).one()
        view = await connection_lifecycle.current(context, connection)
        assert await context.session.scalar(
            text("SELECT app.lifecycle_observe(:id,:generation,:revision,'SYNCED',NULL)"),
            {"id": connection, "generation": view.generation, "revision": view.revision},
        )
    config, origin = service[0], sandbox[2].origin
    vault = CursorVault(bytes(range(32)))
    hint = await start(ledger, (binding, config, vault))
    queries, claims = [], []
    mixed_inventory = False

    def respond(request):
        assert request.url.host == "api.quiltt.io" and request.url.path == "/v1/graphql"
        query = json.loads(request.content)["query"]
        queries.append(query)
        if query == quiltt.CONNECTOR:
            data = {
                "profile": {"id": attempt.profile_id},
                "connections": [{"id": "conn_Synthetic", "provider": origin, "status": "SYNCED"}],
                "accounts": [
                    {
                        "id": "acct_Synthetic",
                        "kind": "DEPOSITORY",
                        "currencyCode": "USD",
                        "provider": origin,
                        "connection": {"id": "conn_Synthetic"},
                    }
                ],
            }
            if mixed_inventory:
                data["accounts"].append(
                    dict(
                        data["accounts"][0],
                        id="acct_Unexpected",
                        provider="FINICITY" if origin == "MX" else "MX",
                    )
                )
        elif query == quiltt.BANK_TRANSACTIONS:
            assert "remoteData" not in query
            data = {
                "profile": {"id": attempt.profile_id},
                "transactions": {
                    "edges": [
                        {
                            "node": {
                                "id": "txn_SyntheticExact",
                                "amount": "EXACT_BANK_AMOUNT",
                                "currencyCode": "USD",
                                "date": "2026-12-01",
                                "description": "Synthetic source fact",
                                "entryType": "DEBIT",
                                "status": "POSTED",
                                "provider": origin,
                                "account": {"id": "acct_Synthetic"},
                            }
                        }
                    ],
                    "pageInfo": {"hasNextPage": False, "endCursor": None},
                },
            }
        else:
            assert query == quiltt.ACCOUNTS
            data = {
                "profile": {"id": attempt.profile_id},
                "accounts": [
                    {
                        "id": "acct_Synthetic",
                        "kind": "DEPOSITORY",
                        "currencyCode": "USD",
                        "provider": origin,
                        "balance": {
                            "id": "bal_Synthetic",
                            "at": None,
                            "source": "SYNC",
                            "current": "EXACT_BALANCE",
                            "available": None,
                            "limit": None,
                        },
                    }
                ],
            }
        content = (
            json.dumps({"data": data})
            .replace('"EXACT_BANK_AMOUNT"', "-9007199254740993.01")
            .replace('"EXACT_BALANCE"', "12665.66")
        )
        return httpx.Response(
            200, headers={"Quiltt-Version": quiltt.VERSION}, content=content.encode()
        )

    client = quiltt.QuilttClient(sandbox[0].config.provider, httpx.MockTransport(respond))
    remote = quiltt.ServerProfile(
        configuration_ref=client.config.reference, profile_id=attempt.profile_id
    )

    @asynccontextmanager
    async def readers(claim):
        # This is the returned worker.sync_claim, not a copied fixture DTO.
        assert claim.connectivity_origin == origin.lower()
        assert claim.adapter == "quiltt" and claim.environment == "sandbox"
        assert claim.binding == binding and claim.accounts[0].id == account_id
        claims.append(claim)
        yield QuilttBankReader(client, remote)

    try:
        assert await execute_page(config, hint, vault, readers) == "complete"
        assert await execute_page(config, hint, vault, readers) == "idle"
        assert len(claims) == 1
        async with tenant_transaction(factory, actor) as context:
            state = await initial_sync.status(context, hint.run_id)
            # Exhausting this page is not an attestation of a historical interval.
            assert state["available_pages_exhausted"] and state["history_coverage"] == "unknown"
            assert state["accepted"] == state["created"] == 1 and state["issues"] == 0
            assert state["observed_from"] == state["observed_through"] == "2026-12-01"
            assert state["total"] is state["percentage"] is None
            history = await analytics_history.current(context, account_id)
            assert history.state == "unknown" and history.reason == "unattested"
            assert (
                history.origin
                is history.start
                is history.end_exclusive
                is history.observed_at
                is None
            )
            scope = await resolve_scope(context, "unified", None)
            transaction_id = await context.session.scalar(
                text("SELECT id FROM app.transactions WHERE account_id=:account"),
                {"account": account_id},
            )
            transaction = await finance.get_transaction(context, scope, transaction_id)
            assert transaction.facts.source_amount == Money(-900719925474099301, "USD", 2)
            assert transaction.facts.normalized() == Money(-900719925474099301, "USD", 2)
            assert transaction.facts.source_sign == "debit_negative"
            balances = await balance_sync.prepare(context, binding)
            assert balances.connectivity_origin == origin.lower()
            assert balances.adapter == "quiltt" and balances.accounts[0].id == account_id
        with migration_engine.connect() as db:
            assert tuple(
                db.execute(
                    text(
                        "SELECT count(*),min(amount_minor),max(revision) FROM app.transaction_versions WHERE transaction_id=:id"
                    ),
                    {"id": transaction_id},
                ).one()
            ) == (1, -900719925474099301, 1)
            assert tuple(
                db.execute(
                    text(
                        "SELECT upstream_provider,authorized_at,provider_updated_at FROM app.sync_observations WHERE run_id=:run"
                    ),
                    {"run": hint.run_id},
                ).one()
            ) == (origin, None, None)
        observed = await QuilttBalanceReader(client, remote).fetch(balances)
        assert observed[0].balance.current.as_tuple().exponent == -2
        assert str(observed[0].balance.current) == "12665.66"
        assert observed[0].balance.at is observed[0].balance.available is None
        assert queries == [
            quiltt.CONNECTOR,
            quiltt.BANK_TRANSACTIONS,
            quiltt.CONNECTOR,
            quiltt.ACCOUNTS,
        ]
        if origin in {"MX", "FINICITY"}:
            pin = client.config.reviewed_sandbox
            assert pin.configuration_id == sandbox[0].config.configuration_id
            assert claims[0].configuration_id == balances.configuration_id == pin.configuration_id
            # Re-read the inventory on the same claim. A new sibling must
            # block even a previously authorized account before data reads.
            mixed_inventory = True
            for read in (
                lambda: QuilttBankReader(client, remote).fetch(claims[0], None),
                lambda: QuilttBalanceReader(client, remote).fetch(balances),
            ):
                start_index = len(queries)
                with pytest.raises(quiltt.QuilttFailure):
                    await read()
                assert queries[start_index:] == [quiltt.CONNECTOR]
        opposite = "PLAID" if origin == "MOCK" else "MOCK"
        denied_providers = [
            client.config.model_copy(
                update={"expected_connectivity_origin": opposite, "reviewed_sandbox": None}
            )
        ]
        if origin in {"MX", "FINICITY"}:
            # A valid private config for the same route, ref and tenant but
            # another configuration UUID must fail before network access.
            foreign = pin.model_copy(update={"configuration_id": uuid4()})
            denied_providers.append(client.config.model_copy(update={"reviewed_sandbox": foreign}))

        def forbidden(*args, **kwargs):
            pytest.fail("Actual SQL origin/configuration mismatch constructed a transport")

        monkeypatch.setattr(sync_runtime, "QuilttProfileClient", forbidden)
        monkeypatch.setattr(sync_runtime, "QuilttClient", forbidden)
        for provider in denied_providers:
            runtime = sync_runtime.SyncRuntime(
                cursor_key=SecretStr("a" * 64),
                sources=(
                    sync_runtime.SyncSource(
                        tenant_id=workspace.tenant_id,
                        binding_id=binding,
                        environment_id=sandbox[0].config.environment_id,
                        provider=provider,
                    ),
                ),
            )
            for reader in (runtime.reader(claims[0]), runtime.balance_reader(balances)):
                with pytest.raises(TerminalFailure, match="reader_configuration_denied"):
                    async with reader:
                        pytest.fail("Actual SQL origin/configuration mismatch yielded a reader")
    finally:
        await client.aclose()
