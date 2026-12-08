"""Explicit mandatory P1-25 load profiles, never default or silently skipped.

Root's nonce-owned harness selects exact cases on a fresh synthetic database.
All setup/operation timings are separate. No external provider or paid request.
"""

import asyncio
import base64
import hashlib
import hmac
import json
import os
import signal
import subprocess
import sys
import time
from contextlib import AsyncExitStack
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import httpx2 as httpx
import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import finance, initial_sync
from fincopilot_api.app import create_app
from fincopilot_api.providers.webhooks import WebhookConfig, WebhookGateway
from fincopilot_api.settings import load_settings
from fincopilot_api.worker.webhooks import QUEUE as NOTICE_QUEUE
from fincopilot_api.worker.webhooks import NotificationPublisher, create_notification_worker
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.models import AccountInput
from p125_capacity_budget import (
    REFERENCE_PAGE_ROWS,
    SETUP_BATCH_ROWS,
    expected_postgres_settings,
    minimum_volume_bytes,
)
from p125_load_support import (
    TARGETS,
    Measurement,
    capacity_record,
    emit,
    footprint,
    readers,
    reference_total,
    seed_canonical,
)
from sqlalchemy import text
from test_finance import ledger as ledger
from test_initial_sync import clear_sync_metadata, execute_page, start
from test_mock_scenarios import mock_binding as mock_binding
from test_mock_scenarios import recon_source as recon_source
from test_mock_scenarios import sandbox as sandbox
from test_mock_scenarios import service as service
from test_mock_scenarios import source as source
from test_mock_scenarios import sync_source as sync_source
from test_privacy_lifecycle import lifecycle_http as lifecycle_http
from test_webhook_inbox import inbox as inbox
from test_workers import until

pytestmark = pytest.mark.integration


def selected(name):
    assert os.environ.get("FINCOPILOT_P125_PROFILE") == name, (
        "Exact isolated P1-25 profile required"
    )


async def eur_account(ledger):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "workspace", [ledger[3].id])
        return await finance.create_account(
            context,
            scope,
            ledger[3].id,
            ledger[7].id,
            AccountInput(
                "p125-eur", "Synthetic load EUR", "EUR", 2, "checking", "individual", "personal"
            ),
        )


def reference_statement(after=None):
    # Choose only a trusted query shape. Separate first/next pages preserve the
    # (tenant, workspace, id) index range without a nullable cursor predicate.
    following = "" if after is None else "AND t.id>CAST(:after AS uuid)"
    return text(f"""WITH page AS MATERIALIZED (
      SELECT t.id,t.tenant_id,t.source_revision FROM app.transactions t
      WHERE t.tenant_id=:tenant AND t.source_workspace_id=:workspace {following}
      ORDER BY t.id LIMIT :page_size
    ) SELECT p.id,v.currency,v.currency_exponent,v.amount_minor,v.status,
      app.reconciliation_current(p.tenant_id,p.id,'transaction') AS is_current
    FROM page p LEFT JOIN LATERAL (
      SELECT v.currency,v.currency_exponent,v.amount_minor,v.status
      FROM app.transaction_versions v WHERE v.tenant_id=p.tenant_id
       AND v.source_workspace_id=:workspace AND v.transaction_id=p.id AND v.revision=p.source_revision
      LIMIT 1
    ) v ON true ORDER BY p.id""")


async def exact_aggregate(ledger, maximum=1000000):
    groups = {}
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        after = None
        for _ in range(maximum // REFERENCE_PAGE_ROWS + 2):
            rows = (
                await context.session.execute(
                    reference_statement(after),
                    {
                        "tenant": context.scope.tenant_id,
                        "workspace": ledger[3].id,
                        "after": after,
                        "page_size": REFERENCE_PAGE_ROWS,
                    },
                )
            ).all()
            if not rows:
                break
            for identity, currency, exponent, minor, status, is_current in rows:
                if status != "posted" or not is_current:
                    continue
                key = currency, exponent
                count, total = groups.get(key, (0, 0))
                groups[key] = count + 1, total + minor
            # Cursor advances over the authorized candidate window even when
            # every record is filtered. Empty matching output is not exhaustion.
            after = rows[-1][0]
            assert sum(value[0] for value in groups.values()) <= maximum
        else:
            raise AssertionError("Bounded protected aggregate did not exhaust")
    # This is a test reference fold, not a second product calculation engine.
    return [(key[0], key[1], value[0], value[1]) for key, value in sorted(groups.items())]


async def protected_plan(ledger):
    """Actual app-role/RLS plan, with literals/UUIDs/predicates suppressed."""
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        value = (
            await context.session.scalar(
                text("EXPLAIN (FORMAT JSON) " + str(reference_statement())),
                {
                    "tenant": context.scope.tenant_id,
                    "workspace": ledger[3].id,
                    "page_size": REFERENCE_PAGE_ROWS,
                },
            )
        )[0]["Plan"]
    pending, names = [value], set()
    while pending:
        node = pending.pop()
        names.add(node["Node Type"])
        pending.extend(node.get("Plans", []))
    return {
        "scope": "authorized_owner_rls",
        "node_types": sorted(names),
        "estimated_rows": value["Plan Rows"],
        "estimated_cost": value["Total Cost"],
    }


def aggregate_budget(engine, receipt, budget, model):
    """Verify the chosen test-only volume model against actual PG settings."""
    required = minimum_volume_bytes(receipt, model)
    assert budget >= required > receipt["database_bytes"]
    expected = expected_postgres_settings(model)
    names = [name for name in expected if name != "replication_slots"]
    with engine.connect() as db:
        actual = dict(
            db.execute(
                text(
                    "SELECT name,current_setting(name) FROM unnest(CAST(:names AS text[])) names(name)"
                ),
                {"names": names},
            ).all()
        )
        if model == "checkpoint-bounded":
            actual["replication_slots"] = db.scalar(
                text("SELECT count(*) FROM pg_replication_slots")
            )
    assert actual == expected, "Actual PostgreSQL settings do not match the chosen volume model"
    return {
        "budget_model": model,
        "minimum_volume_bytes": required,
        "actual_postgres_settings": actual,
    }


async def test_capacity_ten_thousand_before_million(ledger, migration_engine):
    selected("capacity")
    eur = await eur_account(ledger)
    before = footprint(migration_engine)
    started = time.perf_counter()
    await asyncio.to_thread(
        seed_canonical,
        migration_engine,
        ledger[3].tenant_id,
        ledger[3].id,
        ledger[8].id,
        eur.id,
        10000,
        batch=SETUP_BATCH_ROWS,
    )
    after = footprint(migration_engine)
    report = capacity_record(migration_engine, before, after, time.perf_counter() - started)
    report["protected_plan"] = await protected_plan(ledger)
    assert await exact_aggregate(ledger) == [
        ("EUR", 2, 5000, reference_total(10000, 1)),
        ("USD", 2, 5000, reference_total(10000, 0)),
    ]
    with migration_engine.connect() as db:
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.event_outbox WHERE tenant_id=:tenant AND event_type='transaction.created'"
                ),
                {"tenant": ledger[3].tenant_id},
            )
            == 10000
        )
    # The controlled runner's /tmp is ephemeral. Root copies this technical-only
    # receipt before destroying the owned profile; never a financial DB backup.
    path = Path("/tmp/p125-capacity.json")
    descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(descriptor, "w") as stream:
        json.dump(report, stream, sort_keys=True)
    emit(report)


async def test_profile_twenty_five_thousand_actual_writer_replay(
    mock_binding, ledger, migration_engine
):
    selected("profile")
    count = TARGETS["profile"]
    factory = readers(count, mock_binding[0])
    first = None
    for replay in range(2):
        measurement = Measurement("profile", count)
        hint = await start(ledger, mock_binding)
        for page in range(count // 50):
            started = time.perf_counter()
            result = await execute_page(mock_binding[1], hint, mock_binding[2], factory)
            measurement.add(time.perf_counter() - started)
            assert result == ("complete" if page == count // 50 - 1 else "more")
        assert await execute_page(mock_binding[1], hint, mock_binding[2], factory) == "idle"
        assert await exact_aggregate(ledger) == [("USD", 2, count, reference_total(count))]
        with migration_engine.connect() as db:
            rows = db.execute(
                text("""SELECT t.id::text,t.external_id,t.source_revision,v.amount_minor FROM app.transactions t
             JOIN app.transaction_versions v ON v.tenant_id=t.tenant_id AND v.transaction_id=t.id AND v.revision=t.source_revision
             WHERE t.tenant_id=:tenant AND t.source_workspace_id=:workspace ORDER BY t.id"""),
                {"tenant": ledger[3].tenant_id, "workspace": ledger[3].id},
            ).all()
            assert len(rows) == len({row[0] for row in rows}) == count
            assert {row[1] for row in rows} == {"p125-" + str(index) for index in range(count)}
            assert {row[2] for row in rows} == {1}
            assert (
                db.scalar(
                    text(
                        "SELECT count(*) FROM app.transaction_versions WHERE tenant_id=:tenant AND source_workspace_id=:workspace"
                    ),
                    {"tenant": ledger[3].tenant_id, "workspace": ledger[3].id},
                )
                == count
            )
            assert (
                db.scalar(
                    text(
                        "SELECT count(*) FROM app.event_outbox WHERE tenant_id=:tenant AND event_type='transaction.created'"
                    ),
                    {"tenant": ledger[3].tenant_id},
                )
                == count
            )
        current = hashlib.sha256(
            json.dumps([list(row) for row in rows], separators=(",", ":")).encode()
        ).hexdigest()
        if first is None:
            first = current
        else:
            assert current == first
        emit(
            measurement.record(
                replay=replay,
                bank_page_size=50,
                preserved_identities=True,
                history_coverage="unknown",
                footprint=footprint(migration_engine)["relations"],
                protected_plan=await protected_plan(ledger),
            )
        )


async def test_hundred_logical_connections_use_bounded_actual_sync(
    mock_binding, ledger, migration_engine
):
    selected("connections")
    count = TARGETS["connections"]
    bindings = [mock_binding[0]]
    accounts = [ledger[8].id]
    started_setup = time.perf_counter()
    with migration_engine.connect() as db:
        template = db.execute(
            text(
                "SELECT configuration_id,profile_id FROM app.provider_source_bindings WHERE id=:id"
            ),
            {"id": mock_binding[0]},
        ).one()
    try:
        for index in range(1, count):
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                scope = await resolve_scope(context, "workspace", [ledger[3].id])
                connection = await finance.create_connection(
                    context,
                    scope,
                    ledger[3].id,
                    "p125-connection-" + str(index),
                    namespace_id=ledger[0].kw["info"]["namespace_id"],
                )
                account = await finance.create_account(
                    context,
                    scope,
                    ledger[3].id,
                    connection.id,
                    AccountInput("cash", "Synthetic connection", "USD", 2),
                )
            identity = uuid4()
            with migration_engine.begin() as db:
                values = {
                    "tenant": ledger[3].tenant_id,
                    "workspace": ledger[3].id,
                    "connection": connection.id,
                    "profile": template.profile_id,
                    "cfg": template.configuration_id,
                    "id": identity,
                    "account": account.id,
                    # The initial writer accepts a new external transaction only
                    # when this binding proves the exact canonical connection.
                    "external": connection.external_id,
                }
                db.execute(
                    text("""INSERT INTO app.provider_source_bindings(id,tenant_id,workspace_id,connection_id,profile_id,configuration_id,external_connection_id,status,proof_digest)
                  VALUES(:id,:tenant,:workspace,:connection,:profile,:cfg,:external,'verified',repeat('d',64))"""),
                    values,
                )
                db.execute(
                    text("""INSERT INTO app.account_external_refs(tenant_id,workspace_id,connection_id,binding_id,account_id,external_id,proof_digest)
                  VALUES(:tenant,:workspace,:connection,:id,:account,'cash',repeat('e',64))"""),
                    values,
                )
            bindings.append(identity)
            accounts.append(account.id)
        with migration_engine.connect() as db:
            assert (
                db.scalar(
                    text("""SELECT count(*) FROM app.provider_source_bindings b
                  JOIN app.connections c ON c.tenant_id=b.tenant_id AND c.id=b.connection_id
                  WHERE b.tenant_id=:tenant AND b.workspace_id=:workspace AND b.id=ANY(:bindings)
                   AND b.status='verified' AND c.workspace_id=b.workspace_id AND c.external_id=b.external_connection_id
                   AND EXISTS(SELECT 1 FROM app.account_external_refs f JOIN app.accounts a
                    ON a.tenant_id=f.tenant_id AND a.id=f.account_id
                    WHERE f.tenant_id=b.tenant_id AND f.binding_id=b.id AND f.connection_id=c.id
                     AND f.workspace_id=b.workspace_id AND a.connection_id=c.id AND a.external_id=f.external_id)"""),
                    {
                        "tenant": ledger[3].tenant_id,
                        "workspace": ledger[3].id,
                        "bindings": bindings,
                    },
                )
                == count
            )
        setup = time.perf_counter() - started_setup
        measurement = Measurement("connections", count)
        # Logical100 offered sources, bounded3 actual executions. Never pretend
        # that bank connections require100 PostgreSQL sessions or100 workers.
        semaphore = asyncio.Semaphore(3)
        active = peak = 0

        async def run(binding):
            nonlocal active, peak
            async with semaphore:
                active += 1
                peak = max(peak, active)
                try:
                    clock = time.perf_counter()
                    current = (binding, mock_binding[1], mock_binding[2])
                    hint = await start(ledger, current)
                    result = await execute_page(current[1], hint, current[2], readers(1, binding))
                    measurement.add(time.perf_counter() - clock, success=result == "complete")
                    assert result == "complete"
                    # A completed snapshot may truthfully contain quarantined
                    # rows. This load requires one accepted fact per source.
                    async with tenant_transaction(ledger[0], ledger[1]) as context:
                        status = await initial_sync.status(context, hint.run_id)
                    assert status["accepted"] == status["created"] == 1
                    assert status["issues"] == 0 and status["available_pages_exhausted"] is True
                finally:
                    active -= 1

        await asyncio.gather(*(run(binding) for binding in bindings))
        assert 1 <= peak <= 3 and measurement.failures == 0
        assert await exact_aggregate(ledger) == [("USD", 2, count, -100 * count)]
        with migration_engine.connect() as db:
            assert (
                db.scalar(
                    text(
                        "SELECT count(DISTINCT account_id) FROM app.transactions WHERE tenant_id=:tenant AND source_workspace_id=:workspace"
                    ),
                    {"tenant": ledger[3].tenant_id, "workspace": ledger[3].id},
                )
                == count
            )
        emit(
            measurement.record(
                setup_seconds=setup,
                offered_logical_connections=count,
                peak_executions=peak,
                physical_db_limit_unchanged=True,
            )
        )
    finally:
        clear_sync_metadata(migration_engine, ledger[3].tenant_id)
        if len(bindings) > 1:
            with migration_engine.begin() as db:
                values = {"tenant": ledger[3].tenant_id, "ids": bindings[1:]}
                db.execute(
                    text(
                        "DELETE FROM app.account_external_refs WHERE tenant_id=:tenant AND binding_id=ANY(:ids)"
                    ),
                    values,
                )
                db.execute(
                    text(
                        "DELETE FROM app.provider_source_bindings WHERE tenant_id=:tenant AND id=ANY(:ids)"
                    ),
                    values,
                )


async def test_million_aggregate_exact_scoped_currency_results(ledger, migration_engine):
    selected("aggregate")
    # No1M provisioning or attempt without the root's preceding measured receipt
    # and exact owned-volume budget. These are test-run inputs, never API policy.
    receipt_path = Path(os.environ["FINCOPILOT_P125_CAPACITY_RECEIPT"])
    receipt = json.loads(receipt_path.read_bytes())
    import p125_load_support as support

    assert receipt["records"] == 10000 and receipt["aggregate_target"] == TARGETS["aggregate"]
    assert (
        receipt["fixture_sha256"] == hashlib.sha256(Path(support.__file__).read_bytes()).hexdigest()
    )
    budget = int(os.environ["FINCOPILOT_P125_VOLUME_LIMIT_BYTES"])
    model = os.environ.get("FINCOPILOT_P125_BUDGET_MODEL", "conservative")
    budget_evidence = aggregate_budget(migration_engine, receipt, budget, model)
    eur = await eur_account(ledger)
    setup = time.perf_counter()
    await asyncio.to_thread(
        seed_canonical,
        migration_engine,
        ledger[3].tenant_id,
        ledger[3].id,
        ledger[8].id,
        eur.id,
        TARGETS["aggregate"],
        batch=SETUP_BATCH_ROWS,
    )
    setup = time.perf_counter() - setup
    measurement = Measurement("aggregate", TARGETS["aggregate"])
    clock = time.perf_counter()
    result = await exact_aggregate(ledger)
    measurement.add(time.perf_counter() - clock)
    assert result == [
        ("EUR", 2, 500000, reference_total(1000000, 1)),
        ("USD", 2, 500000, reference_total(1000000, 0)),
    ]
    # Repeat reads do not write another event/revision or aggregate currencies.
    assert await exact_aggregate(ledger) == result
    with migration_engine.connect() as db:
        for table in ("transactions", "transaction_versions"):
            assert (
                db.scalar(
                    text(
                        f"SELECT count(*) FROM app.{table} WHERE tenant_id=:tenant AND source_workspace_id=:workspace"
                    ),
                    {"tenant": ledger[3].tenant_id, "workspace": ledger[3].id},
                )
                == TARGETS["aggregate"]
            )
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.event_outbox WHERE tenant_id=:tenant "
                    "AND workspace_id=:workspace AND event_type='transaction.created'"
                ),
                {"tenant": ledger[3].tenant_id, "workspace": ledger[3].id},
            )
            == TARGETS["aggregate"]
        )
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.event_streams WHERE tenant_id=:tenant "
                    "AND aggregate_type='transaction' AND revision=1"
                ),
                {"tenant": ledger[3].tenant_id},
            )
            == TARGETS["aggregate"]
        )
    emit(
        measurement.record(
            setup_seconds=setup,
            setup_is_ingestion_evidence=False,
            aggregate_operation="bounded_current_authorized_reference_fold",
            currency_groups=2,
            footprint=footprint(migration_engine)["relations"],
            protected_plan=await protected_plan(ledger),
            **budget_evidence,
        )
    )


async def test_fifty_authenticated_api_clients_preserve_local_reads(
    ledger, lifecycle_http, migration_engine, monkeypatch
):
    selected("api")
    eur = await eur_account(ledger)
    setup = time.perf_counter()
    await asyncio.to_thread(
        seed_canonical,
        migration_engine,
        ledger[3].tenant_id,
        ledger[3].id,
        ledger[8].id,
        eur.id,
        10000,
        batch=SETUP_BATCH_ROWS,
    )
    setup = time.perf_counter() - setup
    fixture_client, login, _, settings, app = lifecycle_http
    raw_session_count = os.environ.get("FINCOPILOT_P125_API_SESSION_COUNT", "1")
    assert raw_session_count in {"1", "50"}, "Closed API session count required"
    session_count = int(raw_session_count)

    async def prepare_sessions(count):
        pairs = []
        for _ in range(count):
            pair_headers = await login()
            pair_cookie = fixture_client.cookies.get("fc_session")
            assert pair_cookie, "Authenticated fixture session required"
            pairs.append((pair_cookie, pair_headers))
        distinct_count = len({pair[0] for pair in pairs})
        assert distinct_count == count, "Distinct fixture session count disagrees with selection"
        return pairs, distinct_count

    session_setup_started = time.perf_counter()
    session_pairs, distinct_session_count = await prepare_sessions(session_count)
    session_setup_seconds = time.perf_counter() - session_setup_started
    # The fixture client retains the final cookie; its matching headers also
    # serve the independent post-burst recovery probe.
    headers = session_pairs[-1][1]
    from fincopilot_api import financial_history as local_history
    from fincopilot_api import privacy_admission
    from fincopilot_api.privacy_storage import PrivacyUnavailable, SuppressionJournal
    from fincopilot_api.providers.quiltt import QuilttClient

    provider_attempts = 0
    stages = {
        "admission_attempts": 0,
        "admission_ok": 0,
        "admission_denied": 0,
        "journal_acquire_unavailable": 0,
        "history_page_entered": 0,
        "history_page_completed": 0,
    }
    original_admission = privacy_admission.authority_ready
    original_acquire = SuppressionJournal.acquire_async
    original_page = local_history.page

    async def measured_admission(*args, **kwargs):
        stages["admission_attempts"] += 1
        try:
            admitted = await original_admission(*args, **kwargs)
        except BaseException:
            stages["admission_denied"] += 1
            raise
        stages["admission_ok" if admitted else "admission_denied"] += 1
        return admitted

    async def measured_acquire(*args, **kwargs):
        try:
            return await original_acquire(*args, **kwargs)
        except PrivacyUnavailable:
            # The original exception is counted, not reinterpreted as proof of
            # deadline expiry rather than another unavailable-authority cause.
            stages["journal_acquire_unavailable"] += 1
            raise

    async def measured_page(*args, **kwargs):
        stages["history_page_entered"] += 1
        value = await original_page(*args, **kwargs)
        stages["history_page_completed"] += 1
        return value

    monkeypatch.setattr(privacy_admission, "authority_ready", measured_admission)
    monkeypatch.setattr(SuppressionJournal, "acquire_async", measured_acquire)
    monkeypatch.setattr(local_history, "page", measured_page)

    async def forbidden(*args, **kwargs):
        nonlocal provider_attempts
        provider_attempts += 1
        raise AssertionError("Load read attempted provider acquisition")

    monkeypatch.setattr(QuilttClient, "_request", forbidden)
    measurement = Measurement("api", TARGETS["api"])
    barrier = asyncio.Event()
    async with AsyncExitStack() as stack:
        clients = []
        for index in range(TARGETS["api"]):
            cookie, client_headers = session_pairs[index % session_count]
            client = await stack.enter_async_context(
                httpx.AsyncClient(
                    transport=httpx.ASGITransport(app=app),
                    base_url=settings.app_origin,
                    cookies={"fc_session": cookie},
                )
            )
            clients.append((client, client_headers))

        async def request(client, session_headers):
            await barrier.wait()
            clock = time.perf_counter()
            response = await client.get(
                "/api/v1/financial/transactions",
                headers=session_headers,
                params={"mode": "workspace", "workspace_id": str(ledger[3].id), "limit": 25},
            )
            measurement.add(time.perf_counter() - clock, success=response.status_code == 200)
            if response.status_code == 200:
                payload = response.json()
                assert payload["provider_calls"] == 0 and len(payload["items"]) == 25
                assert payload["coverage"] == "bounded_local_window"
            return response.status_code

        tasks = [
            asyncio.create_task(request(client, own_headers)) for client, own_headers in clients
        ]
        barrier.set()
        codes = await asyncio.gather(*tasks)
    status_counts = {
        key: 0
        for key in ("200", "400", "401", "403", "404", "409", "422", "429", "500", "503", "other")
    }
    for code in codes:
        status_counts[str(code) if str(code) in status_counts else "other"] += 1
    report = measurement.record(
        setup_seconds=setup,
        dataset_rows=10000,
        transport="asgi_in_process_real_pg_bff",
        offered_clients=50,
        api_target_p95_seconds=0.5,
        provider_acquisition_attempts=provider_attempts,
        selected_session_count=session_count,
        distinct_session_count=distinct_session_count,
        session_setup_seconds=session_setup_seconds,
        http_status_counts=status_counts,
        api_stage_counts=dict(stages),
    )
    # Seal the fifty-request measurements before an independent recovery read.
    # This probe neither replaces a failed burst nor enters its percentiles.
    post_burst_started = time.perf_counter()
    post_burst = await fixture_client.get(
        "/api/v1/financial/transactions",
        headers=headers,
        params={"mode": "workspace", "workspace_id": str(ledger[3].id), "limit": 25},
    )
    report["post_burst_http_status"] = post_burst.status_code
    report["post_burst_seconds"] = time.perf_counter() - post_burst_started
    emit(report)
    assert provider_attempts == 0
    assert codes == [200] * TARGETS["api"], "API load returned unavailable/error statuses"
    assert report["p95_seconds"] < 0.5, "Existing Phase1 API P95 target missed"
    assert post_burst.status_code == 200, "API did not recover after the measured burst"


@pytest.fixture
async def load_webhook_subscription(service, inbox, migration_engine):
    """Own the temporary principal reference until before both parent teardowns."""
    selected("webhooks")
    assert os.environ.get("FINCOPILOT_WORKER_BROKER_URL"), (
        "Exact owned broker load profile required"
    )
    original, previous, notice, _ = inbox
    config = replace(service[0], broker_url=os.environ["FINCOPILOT_WORKER_BROKER_URL"])
    parameters = {
        "principal": config.principal_id,
        "id": previous.id,
        "tenant": previous.tenant_id,
        "generation": previous.generation,
    }
    old_principal = None
    try:
        with migration_engine.begin() as db:
            old_principal = db.execute(
                text(
                    "SELECT worker_principal_id FROM app.webhook_subscriptions "
                    "WHERE id=:id AND tenant_id=:tenant AND generation=:generation FOR UPDATE"
                ),
                parameters,
            ).scalar_one()
            generation = db.execute(
                text(
                    "UPDATE app.webhook_subscriptions SET worker_principal_id=:principal,"
                    "generation=generation+1 WHERE id=:id AND tenant_id=:tenant "
                    "AND generation=:generation RETURNING generation"
                ),
                parameters,
            ).scalar_one()
        endpoint = previous.model_copy(update={"generation": generation})
        gateway = WebhookGateway(original.factory, WebhookConfig(endpoints=(endpoint,)))
        yield config, gateway, endpoint, notice
    finally:
        # Also runs if setup fails after assigning the reference but before yield.
        # Never clear another principal's reference or depend on argument order.
        with migration_engine.begin() as db:
            db.execute(
                text(
                    "UPDATE app.webhook_subscriptions SET worker_principal_id=:previous,"
                    "generation=generation+1 WHERE id=:id AND tenant_id=:tenant "
                    "AND worker_principal_id=:principal"
                ),
                {**parameters, "previous": old_principal},
            )


async def test_thousand_signed_webhook_events_real_broker_handoff(
    load_webhook_subscription, ledger, migration_engine, tmp_path
):
    config, gateway, endpoint, notice = load_webhook_subscription
    app = create_app(load_settings())
    app.state.webhook_gateway = gateway
    receiver = Measurement("webhooks", TARGETS["webhooks"])
    transport = create_notification_worker(config)
    publisher = NotificationPublisher(transport)
    with transport.connection_for_write() as connection:
        for queue in transport.conf.task_queues:
            queue.bind(connection.channel()).declare()
    log = tmp_path / "p125-notification.log"
    descriptor = os.open(log, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(descriptor, "wb") as output:
        process = subprocess.Popen(
            [sys.executable, "-m", "fincopilot_api.worker.webhooks"],
            env={
                **os.environ,
                "FINCOPILOT_WORKER_DATABASE_URL": config.database_url,
                "FINCOPILOT_WORKER_PRINCIPAL_ID": str(config.principal_id),
                "FINCOPILOT_WORKER_INSTANCE_ID": config.instance_id,
            },
            stdout=output,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    try:

        def consumers():
            with transport.connection_for_read() as connection:
                return (
                    connection.channel()
                    .queue_declare(queue=NOTICE_QUEUE, passive=True)
                    .consumer_count
                )

        await asyncio.to_thread(until, lambda: process.poll() is None and consumers() == 1)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            for batch in range(10):
                raw = json.dumps(
                    {
                        "environment": {"id": endpoint.environment_id, "mode": "SANDBOX"},
                        "eventTypes": [notice.event_type],
                        "events": [
                            {
                                "id": "evt_p125_" + str(batch * 100 + i),
                                "at": notice.occurred_at.isoformat(),
                                "type": notice.event_type,
                                "profile": {"id": notice.profile_id},
                                "record": {"id": notice.record_id},
                            }
                            for i in range(100)
                        ],
                    }
                ).encode()
                timestamp = str(int(datetime.now(timezone.utc).timestamp()))
                signature = base64.b64encode(
                    hmac.digest(
                        endpoint.keys[0].secret.get_secret_value().encode(),
                        b"1" + timestamp.encode() + raw,
                        "sha256",
                    )
                ).decode()
                clock = time.perf_counter()
                response = await client.post(
                    "/webhooks/v1/quiltt/" + str(endpoint.id),
                    content=raw,
                    headers={
                        "content-type": "application/json",
                        "quiltt-timestamp": timestamp,
                        "quiltt-signature": signature,
                    },
                )
                receiver.add(time.perf_counter() - clock, success=response.status_code == 204)
                assert response.status_code == 204, (
                    f"Webhook ACK rejected: batch={batch + 1}, status={response.status_code}"
                )
                assert not response.content, f"Webhook ACK body must be empty: batch={batch + 1}"
        published = 0
        for _ in range(1001):
            published += await gateway.dispatch_once(endpoint, publisher)
            if published == TARGETS["webhooks"]:
                break
        assert published == TARGETS["webhooks"]

        def completed():
            with migration_engine.connect() as db:
                return (
                    db.scalar(
                        text(
                            "SELECT count(*) FROM app.webhook_deliveries WHERE subscription_id=:id AND state='ready'"
                        ),
                        {"id": endpoint.id},
                    )
                    == TARGETS["webhooks"]
                )

        await asyncio.to_thread(until, completed, 60)
        with migration_engine.connect() as db:
            assert (
                db.scalar(
                    text("SELECT count(*) FROM app.webhook_events WHERE tenant_id=:tenant"),
                    {"tenant": ledger[3].tenant_id},
                )
                == TARGETS["webhooks"]
            )
            lags = [
                float(row[0])
                for row in db.execute(
                    text(
                        "SELECT extract(epoch FROM d.completed_at-e.received_at) FROM app.webhook_deliveries d JOIN app.webhook_events e ON e.id=d.event_id WHERE d.subscription_id=:id"
                    ),
                    {"id": endpoint.id},
                )
            ]
        from p125_load_support import percentile

        report = receiver.record(
            events=1000,
            requests=10,
            events_per_request=100,
            transport="signed_asgi_then_actual_rabbitmq_cli",
            ack_target_p95_seconds=2,
            notification_completion_p95_seconds=percentile(lags, 0.95),
            processing_start_exactly_measured=False,
        )
        emit(report)
        assert report["p95_seconds"] < 2, "Existing Phase1 webhook ACK P95 target missed"
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                await asyncio.to_thread(process.wait, 8)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                await asyncio.to_thread(process.wait, 5)
        with transport.connection_for_write() as connection:
            for queue in transport.conf.task_queues:
                queue.bind(connection.channel()).purge()
        transport.close()
        diagnostics = log.read_text(errors="replace")
        assert all(
            value not in diagnostics
            for value in (
                config.broker_url,
                config.database_url,
                endpoint.keys[0].secret.get_secret_value(),
                notice.profile_id,
            )
        ), "Private worker diagnostic suppressed"
