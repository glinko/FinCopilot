"""Origin is an authorization input before any runtime transport is constructed."""

import json
from datetime import datetime, timezone
from uuid import uuid4

import httpx2 as httpx
import pytest
from fincopilot_api.initial_sync import normalized_page
from fincopilot_api.providers import quiltt, sync_runtime
from fincopilot_api.providers.quiltt import QuilttClient, QuilttConfig, ServerProfile
from fincopilot_api.providers.sync_pages import (
    QuilttBalanceReader,
    QuilttBankReader,
    QuilttEnrichmentReader,
    check_inventory,
)
from fincopilot_api.worker.store import TerminalFailure
from pydantic import SecretStr, ValidationError
from test_balance_sync import scope as balance_scope
from test_enrichment import scope as enrichment_scope
from test_initial_sync import claim as bank_scope
from test_quiltt_client import approval, origin_payload, reply


def selected(kind, origin):
    scope = {"bank": bank_scope, "balance": balance_scope, "enrichment": enrichment_scope}[kind]()
    return scope.model_copy(
        update={
            "connectivity_origin": origin.lower(),
            "configuration_id": uuid4() if origin in ("MX", "FINICITY") else None,
        }
    )


def registry(scope, origin):
    pin = approval(origin, scope.tenant, scope.configuration_ref)
    if pin and scope.configuration_id:
        pin["configuration_id"] = scope.configuration_id
    return sync_runtime.SyncRuntime(
        cursor_key=SecretStr("a" * 64),
        sources=(
            sync_runtime.SyncSource(
                tenant_id=scope.tenant,
                binding_id=scope.binding,
                environment_id="env_synthetic",
                provider=QuilttConfig(
                    reference=scope.configuration_ref,
                    api_key=SecretStr("synthetic-server-secret"),
                    expected_connectivity_origin=origin,
                    reviewed_sandbox=pin,
                ),
            ),
        ),
    )


def reader_factory(runtime, kind):
    return getattr(
        runtime,
        {"bank": "reader", "balance": "balance_reader", "enrichment": "enrichment_reader"}[kind],
    )


@pytest.mark.parametrize("kind", ["bank", "balance", "enrichment"])
@pytest.mark.parametrize("origin", ["MOCK", "PLAID", "MX", "FINICITY"])
async def test_runtime_mismatch_denies_before_any_client_or_environment_request(
    monkeypatch, kind, origin
):
    scope = selected(kind, "PLAID" if origin == "MOCK" else "MOCK")
    runtime = registry(scope, origin)

    def forbidden(*args, **kwargs):
        pytest.fail("Origin mismatch constructed a transport")

    monkeypatch.setattr(sync_runtime, "QuilttProfileClient", forbidden)
    monkeypatch.setattr(sync_runtime, "QuilttClient", forbidden)
    with pytest.raises(TerminalFailure, match="reader_configuration_denied"):
        async with reader_factory(runtime, kind)(scope):
            pytest.fail("Origin mismatch yielded a reader")


@pytest.mark.parametrize("kind", ["bank", "balance", "enrichment"])
@pytest.mark.parametrize("origin", ["MOCK", "PLAID", "MX", "FINICITY"])
async def test_matching_runtime_checks_environment_and_closes_both_clients(
    monkeypatch, kind, origin
):
    scope = selected(kind, origin)
    runtime = registry(scope, origin)
    events = []

    class Profiles:
        def __init__(self, config, environment):
            assert config.expected_connectivity_origin == origin
            assert environment == "env_synthetic"

        async def verify_environment(self):
            events.append("environment_verified")

        async def aclose(self):
            events.append("profiles_closed")

    class Client:
        def __init__(self, config):
            self.config = config

        async def aclose(self):
            events.append("client_closed")

    monkeypatch.setattr(sync_runtime, "QuilttProfileClient", Profiles)
    monkeypatch.setattr(sync_runtime, "QuilttClient", Client)
    async with reader_factory(runtime, kind)(scope) as reader:
        assert events == ["environment_verified"]
        assert isinstance(
            reader,
            {
                "bank": QuilttBankReader,
                "balance": QuilttBalanceReader,
                "enrichment": QuilttEnrichmentReader,
            }[kind],
        )
    assert events == ["environment_verified", "client_closed", "profiles_closed"]


@pytest.mark.parametrize("kind", ["bank", "balance", "enrichment"])
@pytest.mark.parametrize("origin", ["MOCK", "PLAID", "MX", "FINICITY"])
async def test_reader_rechecks_origin_before_inventory_or_financial_http(kind, origin):
    scope = selected(kind, "PLAID" if origin == "MOCK" else "MOCK")

    def forbidden(request):
        pytest.fail("Origin mismatch reached HTTP")

    config = QuilttConfig(
        reference=scope.configuration_ref,
        api_key=SecretStr("synthetic-server-secret"),
        expected_connectivity_origin=origin,
        reviewed_sandbox=approval(origin, scope.tenant, scope.configuration_ref),
    )
    client = QuilttClient(config, transport=httpx.MockTransport(forbidden))
    session = ServerProfile(configuration_ref=scope.configuration_ref, profile_id=scope.profile_id)
    reader = {
        "bank": QuilttBankReader,
        "balance": QuilttBalanceReader,
        "enrichment": QuilttEnrichmentReader,
    }[kind](client, session)
    try:
        with pytest.raises(TerminalFailure, match="reader_scope_denied"):
            if kind == "bank":
                await reader.fetch(scope, None)
            else:
                await reader.fetch(scope)
    finally:
        await client.aclose()


@pytest.mark.parametrize("kind", ["bank", "balance", "enrichment"])
@pytest.mark.parametrize("origin", ["MX", "FINICITY"])
async def test_current_binding_requires_exact_config_id_even_with_same_reference(
    monkeypatch, kind, origin
):
    scope = selected(kind, origin)
    runtime = registry(scope, origin)
    validated = type(scope).model_validate(scope.model_dump())
    assert validated.configuration_id is not None
    with pytest.raises(ValidationError):
        type(scope).model_validate(scope.model_dump(exclude={"configuration_id"}))

    def forbidden(*args, **kwargs):
        pytest.fail("Mismatched source reached the provider")

    monkeypatch.setattr(sync_runtime, "QuilttProfileClient", forbidden)
    client = QuilttClient(runtime.sources[0].provider, transport=httpx.MockTransport(forbidden))
    session = ServerProfile(configuration_ref=scope.configuration_ref, profile_id=scope.profile_id)
    try:
        for replacement in (uuid4(), None):
            wrong = scope.model_copy(update={"configuration_id": replacement})
            with pytest.raises(TerminalFailure, match="reader_configuration_denied"):
                async with reader_factory(runtime, kind)(wrong):
                    pytest.fail("Reader yielded with wrong binding")
            with pytest.raises(TerminalFailure, match="reader_scope_denied"):
                await check_inventory(client, session, wrong)
    finally:
        await client.aclose()


@pytest.mark.parametrize("origin", ["MX", "FINICITY", "MOCK", "PLAID"])
async def test_initializing_inventory_is_not_a_reviewed_read(origin):
    scope = selected("bank", origin)
    runtime = registry(scope, origin)
    data = origin_payload("connector", origin)
    data["connections"][0]["status"] = "INITIALIZING"
    client = QuilttClient(
        runtime.sources[0].provider, transport=httpx.MockTransport(lambda request: reply(data))
    )
    session = ServerProfile(configuration_ref=scope.configuration_ref, profile_id=scope.profile_id)
    try:
        if origin in ("MOCK", "PLAID"):
            await check_inventory(client, session, scope)
        else:
            with pytest.raises(TerminalFailure, match="profile_inventory_changed"):
                await check_inventory(client, session, scope)
    finally:
        await client.aclose()


@pytest.mark.parametrize("origin", ["MX", "FINICITY"])
async def test_history_pages_preserve_old_dates_without_attesting_coverage(origin):
    scope = selected("bank", origin)
    config = registry(scope, origin).sources[0].provider
    dates = ("2025-01-03", "2026-12-18")
    calls = []

    def respond(request):
        body = json.loads(request.content)
        if body["query"] == quiltt.CONNECTOR:
            calls.append("inventory")
            return reply(origin_payload("connector", origin))
        query = "".join(body["query"].split())
        assert "transactions(first:25,after:$after,sort:DATE_ASC)" in query
        index = calls.count("page")
        assert body["variables"] == {"after": None if index == 0 else "next"}
        calls.append("page")
        data = origin_payload("bank", origin)
        page = data["transactions"]
        row = page["edges"][0]["node"]
        row.pop("remoteData")
        row.update(id=f"txn_synthetic{index}", date=dates[index])
        page["pageInfo"] = {"hasNextPage": index == 0, "endCursor": "next" if not index else None}
        return reply(data)

    client = QuilttClient(config, transport=httpx.MockTransport(respond))
    session = ServerProfile(configuration_ref=scope.configuration_ref, profile_id=scope.profile_id)
    reader = QuilttBankReader(client, session)
    cursor = None
    try:
        for index, expected_date in enumerate(dates):
            page = await reader.fetch(scope, cursor)
            assert page.history_attestation is None
            result = normalized_page(scope, page, datetime(2026, 12, 19, tzinfo=timezone.utc))
            assert not result["issues"]
            (item,) = result["accepted"]
            assert item["facts"]["transaction_date"] == expected_date
            assert item["facts"]["source_amount_minor"] == "-100"
            cursor = page.next_cursor
            assert cursor == ("next" if index == 0 else None)
        assert calls == ["inventory", "page", "inventory", "page"]
    finally:
        await client.aclose()
