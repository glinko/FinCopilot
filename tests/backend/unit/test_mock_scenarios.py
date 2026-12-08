"""Independent scenario-v1 input, fault, pagination and exact golden contracts."""

import hashlib
import json
import socket
from dataclasses import replace
from datetime import date
from pathlib import Path
from uuid import uuid4

import pytest
from fincopilot_api.provider_namespace import NamespaceIdentity
from fincopilot_api.providers.contracts import (
    ErrorCode,
    PageRequest,
    ProviderContext,
    ProviderError,
    SyncRequest,
)
from fincopilot_api.synthetic.scenarios import (
    SCENARIOS,
    ScenarioConfig,
    ScenarioProvider,
    canonical_source,
    source_rows,
    stage_count,
)

ORACLE = json.loads(
    (Path(__file__).resolve().parents[2] / "evaluation/mock_scenarios_v1.json").read_text()
)
DAY = date(2026, 12, 1)


async def connected(provider):
    context = ProviderContext(
        NamespaceIdentity(uuid4(), uuid4(), "mock", "synthetic", "scenario_fixture"), uuid4()
    )
    await provider.create_profile(context)
    connection = (await provider.create_connection_session(context, "scenario")).connection
    return context, connection.external_id


@pytest.mark.parametrize("number", range(1, 16), ids=SCENARIOS)
async def test_all_fifteen_synthetic_timelines_are_reproducible_and_context_bound(
    number, monkeypatch
):
    def no_network(*args, **kwargs):
        raise AssertionError("Scenario provider must stay offline")

    monkeypatch.setattr(socket, "socket", no_network)
    config = ScenarioConfig(number, 17, DAY)
    one, two = ScenarioProvider(config), ScenarioProvider(config)
    context, connection = await connected(one)
    await two.create_profile(context)
    assert (
        await two.create_connection_session(context, "scenario")
    ).connection.external_id == connection
    assert len(SCENARIOS) == len(set(SCENARIOS)) == 15
    for stage in range(stage_count(config)):
        assert canonical_source(config, stage) == canonical_source(replace(config), stage)
        # Source-only source bytes never contain an evaluation-side decision.
        source = canonical_source(config, stage)
        for forbidden in (b"transaction_events", b"quality_status", b"expected", b"purpose"):
            assert forbidden not in source
        if number in {8, 9}:
            with pytest.raises(ProviderError) as failed:
                await one.sync_transactions(context, SyncRequest(connection))
            assert failed.value.code == (
                ErrorCode.DISCONNECTED if number == 8 else ErrorCode.UNAVAILABLE
            )
            one.recover()
            two.recover()
        first = await one.sync_transactions(context, SyncRequest(connection, PageRequest(1)))
        assert first == await two.sync_transactions(
            context, SyncRequest(connection, PageRequest(1))
        )
        assert first == await one.sync_transactions(
            context, SyncRequest(connection, PageRequest(1))
        )
        if number == 10:
            assert first.next_page
            request = SyncRequest(connection, PageRequest(1, first.next_page))
            with pytest.raises(ProviderError) as failed:
                await one.sync_transactions(context, request)
            assert failed.value.code == ErrorCode.UNAVAILABLE
            one.recover()
            assert len((await one.sync_transactions(context, request)).transactions) == 1
        if stage + 1 < stage_count(config):
            one.advance()
            two.advance()
    wrong = replace(context, actor_id=uuid4())
    one.recover()
    with pytest.raises(ProviderError) as denied:
        await one.sync_transactions(wrong, SyncRequest(connection))
    assert denied.value.code == ErrorCode.DENIED
    await one.disconnect(context, connection)
    one.recover()  # Releasing a fixture fault cannot reconnect a real authority.
    with pytest.raises(ProviderError) as denied:
        await one.sync_transactions(context, SyncRequest(connection))
    assert denied.value.code == ErrorCode.DISCONNECTED


async def test_page_handles_cannot_cross_seed_context_stage_or_checkpoint():
    provider = ScenarioProvider(ScenarioConfig(1, 17, DAY, 3))
    context, connection = await connected(provider)
    page = await provider.sync_transactions(context, SyncRequest(connection, PageRequest(1)))
    token = page.next_page
    assert token
    other = ScenarioProvider(ScenarioConfig(1, 18, DAY, 3))
    await other.create_profile(context)
    await other.create_connection_session(context, "scenario")
    for request in (
        SyncRequest(connection, PageRequest(1, token)),
        SyncRequest(connection, checkpoint=token),
    ):
        with pytest.raises(ProviderError):
            await other.sync_transactions(context, request)
    changing = ScenarioProvider(ScenarioConfig(10, 17, DAY))
    await changing.create_profile(context)
    await changing.create_connection_session(context, "scenario")
    with pytest.raises(ProviderError):
        await changing.sync_transactions(context, SyncRequest(connection, PageRequest(1, token)))


async def test_delayed_enrichment_does_not_mutate_bank_facts_or_invent_success():
    provider = ScenarioProvider(ScenarioConfig(12, 17, DAY))
    context, connection = await connected(provider)
    before = await provider.sync_transactions(context, SyncRequest(connection))
    with pytest.raises(ProviderError) as failed:
        await provider.enrich_transactions(context, connection, before.transactions)
    assert failed.value.code == ErrorCode.UNAVAILABLE
    provider.advance()
    results = await provider.enrich_transactions(context, connection, before.transactions)
    assert results[0].enrichment.status == "available"
    after = await provider.sync_transactions(context, SyncRequest(connection))
    assert before.transactions == after.transactions
    with pytest.raises(ProviderError):
        await provider.enrich_transactions(context, connection, before.transactions * 101)


def test_exact_ten_thousand_golden_source_and_independent_signed_totals():
    config = ScenarioConfig(1, 17, DAY, 10000)
    rows = source_rows(config)
    expected = ORACLE["golden"]
    assert len(rows) == expected["records"] == len({row.external_id for row in rows}) == 10000
    assert hashlib.sha256(canonical_source(config)).hexdigest() == expected["source_sha256"]
    assert {row.facts.source_amount.currency for row in rows} == {"USD"}
    assert all(row.facts.source_amount.currency_exponent == 2 for row in rows)
    values = [row.facts.normalized().amount_minor for row in rows]
    assert sum(v > 0 for v in values) == expected["positive_count"]
    assert sum(v < 0 for v in values) == expected["negative_count"]
    assert sum(v for v in values if v > 0) == int(expected["positive_minor"])
    assert sum(v for v in values if v < 0) == int(expected["negative_minor"])
    assert sum(values) == int(expected["net_minor"])
    assert canonical_source(config) != canonical_source(replace(config, seed=18))


async def test_ten_thousand_fifty_row_pages_replay_every_source_record():
    config = ScenarioConfig(1, 17, DAY, 10000)
    provider = ScenarioProvider(config)
    context, connection = await connected(provider)
    expected = source_rows(config)
    for _ in range(2):
        token = None
        actual = []
        for page in range(200):
            result = await provider.sync_transactions(
                context, SyncRequest(connection, PageRequest(50, token))
            )
            assert len(result.transactions) == 50
            actual.extend(result.transactions)
            token = result.next_page
            assert (token is None) == (page == 199)
        assert tuple(actual) == expected


@pytest.mark.parametrize(
    "patch",
    [
        {"scenario": True},
        {"scenario": 0},
        {"scenario": 16},
        {"seed": -1},
        {"records": 10001},
        {"scenario": 2, "records": 2},
        {"version": "unreviewed"},
    ],
)
def test_scenario_bounds_fail_closed(patch):
    with pytest.raises(ValueError):
        ScenarioConfig(**({"scenario": 1, "seed": 17, "reference_date": DAY} | patch))
