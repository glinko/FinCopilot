"""Real scoped budgets/quotes/reservations; synthetic data and no provider traffic."""

import asyncio
import os
import secrets
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import provider_usage as usage
from fincopilot_api.initial_sync import claim_once
from fincopilot_api.settings import load_settings
from fincopilot_api.worker.contracts import WorkerConfig
from fincopilot_api.worker.store import database
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_finance import ledger as ledger
from test_initial_sync import sandbox as sandbox
from test_initial_sync import source as source
from test_initial_sync import start
from test_initial_sync import sync_source as sync_source
from test_privacy import clear_financial_consent
from test_provider_storage import substrate as substrate

pytestmark = pytest.mark.integration


@pytest.fixture
def service(ledger, migration_engine):
    # Fresh restricted PG identity supplied by the existing isolated harness;
    # no broker connection, fake roles, extra privileges or permitted skips.
    url = os.environ.get("FINCOPILOT_SCENARIO_WORKER_DATABASE_URL") or os.environ.get(
        "FINCOPILOT_WORKER_DATABASE_URL"
    )
    assert url, "Restricted isolated scenario-worker DB identity required"
    principal = uuid4()
    config = WorkerConfig(
        "amqp://fincopilot:" + secrets.token_hex(32) + "@localhost:5672/fincopilot_demo",
        url,
        principal,
        load_settings().instance_id,
    )
    engine = database(config)
    try:
        with engine.connect() as db:
            assert tuple(
                db.execute(
                    text(
                        "SELECT current_user,rolsuper,rolbypassrls FROM pg_roles WHERE rolname=current_user"
                    )
                ).one()
            ) == ("fincopilot_worker", False, False)
    finally:
        engine.dispose()
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO worker.principals(id,tenant_id,db_role) VALUES(:id,:tenant,'fincopilot_worker')"
            ),
            {"id": principal, "tenant": ledger[3].tenant_id},
        )
    try:
        yield (config,)
    finally:
        with migration_engine.begin() as db:
            db.execute(text("DELETE FROM worker.principals WHERE id=:id"), {"id": principal})


def policy(**changes):
    now = datetime.now(timezone.utc)
    return usage.Policy(start=now - timedelta(hours=1), end=now + timedelta(hours=1), **changes)


async def configure(ledger, substrate, selected, revision=0):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await usage.configure(context, substrate["ws"], substrate["cfg"], selected, revision)


async def reserve(ledger, substrate, operation="bank_page", key=None, actor=None):
    async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
        return await context.session.scalar(
            text("SELECT app.provider_usage_reserve(:workspace,:configuration,:operation,:key)"),
            {
                "workspace": substrate["ws"],
                "configuration": substrate["cfg"],
                "operation": operation,
                "key": key or uuid4(),
            },
        )


async def summary(ledger, substrate):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await usage.summary(context, substrate["ws"], substrate["cfg"])


async def test_explicit_quota_serializes_concurrent_reservations(substrate, ledger):
    assert await configure(ledger, substrate, policy(max_attempts=2)) == 1
    attempts = await asyncio.gather(*(reserve(ledger, substrate) for _ in range(6)))
    assert sum(value is not None for value in attempts) == 2
    result = await summary(ledger, substrate)
    assert sum(group["reservations"] for group in result["groups"]) == 2
    assert result["max_attempts"] == 2 and result["invoiced_cost"] is None


async def test_reservation_survives_caller_rollback_and_unknown_completion(substrate, ledger):
    meter = usage.OwnerMeter(
        ledger[0], ledger[1], substrate["tenant"], substrate["ws"], substrate["cfg"]
    )
    with pytest.raises(RuntimeError):
        async with tenant_transaction(ledger[0], ledger[1]):
            identity = await meter.reserve("bank_page", uuid4())
            raise RuntimeError("Synthetic interrupted caller")
    result = await summary(ledger, substrate)
    assert result["groups"][0]["reservations"] == 1
    assert result["groups"][0]["finished"] == 0 and result["groups"][0]["outcome"] == "unknown"
    await meter.finish(identity, "success", 1)
    await meter.finish(identity, "transient", 2)  # Outcome receipt closes once.
    assert (await summary(ledger, substrate))["groups"][0]["outcome"] == "success"


async def test_unknown_estimate_is_not_zero_and_priced_caps_fail_closed(substrate, ledger):
    await reserve(ledger, substrate)
    unknown = (await summary(ledger, substrate))["groups"][0]
    assert (
        unknown["estimated_atoms"] is None
        and unknown["unpriced"] == 1
        and not unknown["estimate_complete"]
    )
    quoted = policy(
        max_estimated_atoms=14,
        currency="USD",
        rate_card_version="synthetic-v1",
        provenance="synthetic-contract",
        rates=(usage.Rate("bank_page", 7),),
    )
    await configure(ledger, substrate, quoted)
    # An earlier unknown-price attempt within the window cannot be treated as free.
    assert await reserve(ledger, substrate) is None
    assert await reserve(ledger, substrate, "schema") is None


async def test_exact_priced_budget_and_immutable_quote_version(substrate, ledger):
    await configure(
        ledger,
        substrate,
        policy(
            max_estimated_atoms=14,
            currency="USD",
            rate_card_version="synthetic-v1",
            provenance="synthetic-contract",
            rates=(usage.Rate("bank_page", 7),),
        ),
    )
    assert await reserve(ledger, substrate) is not None
    assert await reserve(ledger, substrate) is not None
    assert await reserve(ledger, substrate) is None
    group = (await summary(ledger, substrate))["groups"][0]
    assert (
        group["estimated_atoms"] == "14"
        and group["estimate_complete"]
        and group["currency"] == "USD"
    )
    with pytest.raises(DBAPIError) as captured:
        await configure(
            ledger,
            substrate,
            policy(
                currency="USD",
                rate_card_version="synthetic-v1",
                provenance="synthetic-contract",
                rates=(usage.Rate("bank_page", 8),),
            ),
            1,
        )
    assert getattr(captured.value.orig, "sqlstate", None) == "40001"
    assert (await summary(ledger, substrate))["policy_revision"] == 1


async def test_metadata_before_financial_consent_and_revoked_bank_acquisition(substrate, ledger):
    await clear_financial_consent(ledger[0], ledger[1], substrate["ws"])
    await configure(ledger, substrate, policy(max_attempts=2))
    assert await reserve(ledger, substrate, "environment_check") is not None
    for operation in ("bank_page", "enrichment_read", "inventory"):
        with pytest.raises(DBAPIError) as captured:
            await reserve(ledger, substrate, operation)
        assert getattr(captured.value.orig, "sqlstate", None) == "42501"


@pytest.mark.parametrize(
    "currency,provenance", [("EUR", "synthetic-contract"), ("USD", "different-evidence")]
)
async def test_quote_version_cannot_change_denomination_or_provenance_by_adding_operation(
    substrate, ledger, currency, provenance
):
    await configure(
        ledger,
        substrate,
        policy(
            currency="USD",
            rate_card_version="synthetic-v1",
            provenance="synthetic-contract",
            rates=(usage.Rate("bank_page", 7),),
        ),
    )
    with pytest.raises(DBAPIError) as captured:
        await configure(
            ledger,
            substrate,
            policy(
                max_estimated_atoms=14,
                currency=currency,
                rate_card_version="synthetic-v1",
                provenance=provenance,
                rates=(usage.Rate("profile_read", 3),),
            ),
            1,
        )
    assert getattr(captured.value.orig, "sqlstate", None) == "40001"
    assert (await summary(ledger, substrate))["policy_revision"] == 1


async def test_caller_cannot_select_privacy_exemption_or_execute_private_seam(substrate, ledger):
    await configure(ledger, substrate, policy(max_attempts=1))
    assert await reserve(ledger, substrate) is not None
    for operation in ("privacy_delete", "privacy_revoke"):
        with pytest.raises(DBAPIError) as captured:
            await reserve(ledger, substrate, operation)
        assert getattr(captured.value.orig, "sqlstate", None) == "42501"
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        with pytest.raises(DBAPIError) as captured:
            await context.session.scalar(
                text(
                    "SELECT app.provider_usage_reserve_internal(NULL,NULL,NULL,'privacy_delete',NULL,NULL)"
                )
            )
        assert getattr(captured.value.orig, "sqlstate", None) == "42501"
    assert await reserve(ledger, substrate) is None


async def test_only_trusted_privacy_authority_can_record_exempt_usage(
    substrate, ledger, migration_engine
):
    await configure(ledger, substrate, policy(max_attempts=1))
    assert await reserve(ledger, substrate) is not None
    # Models the private call after a P1-21 job has independently authorized scope.
    # Maintenance fixture authority is not a runtime EXECUTE grant.
    with migration_engine.begin() as db:
        db.execute(
            text("SELECT set_config('fincopilot.tenant_id',:tenant,true)"),
            {"tenant": str(substrate["tenant"])},
        )
        value = db.scalar(
            text(
                "SELECT app.provider_usage_reserve_internal(:ws,:cfg,NULL,'privacy_delete',:key,:actor)"
            ),
            {**substrate, "key": uuid4()},
        )
        assert value is not None
    assert await reserve(ledger, substrate) is None
    groups = (await summary(ledger, substrate))["groups"]
    assert {group["operation"] for group in groups} == {"bank_page", "privacy_delete"}


async def test_scope_direct_tables_foreign_actor_and_stale_policy_are_denied(substrate, ledger):
    await configure(ledger, substrate, policy(max_attempts=1))
    with pytest.raises(DBAPIError) as captured:
        await configure(ledger, substrate, policy(max_attempts=2))
    assert getattr(captured.value.orig, "sqlstate", None) == "40001"
    with pytest.raises(DBAPIError) as captured:
        await reserve(ledger, substrate, actor=ledger[2])
    assert getattr(captured.value.orig, "sqlstate", None) == "42501"
    for table in ("provider_usage_events", "provider_usage_rates", "provider_usage_policies"):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            with pytest.raises(DBAPIError) as captured:
                await context.session.scalar(text("SELECT count(*) FROM app." + table))
            assert getattr(captured.value.orig, "sqlstate", None) == "42501"


async def test_replayed_attempt_key_cannot_dispatch_or_charge_twice(substrate, ledger):
    key = uuid4()
    assert await reserve(ledger, substrate, key=key) is not None
    assert await reserve(ledger, substrate, key=key) is None
    assert await reserve(ledger, substrate, "profile_read", key=key) is None
    assert (await summary(ledger, substrate))["groups"][0]["reservations"] == 1


async def test_actual_worker_receipt_and_assigned_workload_have_no_source_fields(
    sync_source, ledger, migration_engine
):
    config = sync_source[1]
    hint = await start(ledger, sync_source)
    engine = database(config)
    try:
        with engine.begin() as db:
            rows = db.scalar(
                text("SELECT worker.provider_usage_workloads(:principal,:tenant)"),
                {"principal": config.principal_id, "tenant": hint.tenant_id},
            )
            pending = next(row for row in rows if row["kind"] == "sync")
            assert pending["count"] == 1 and pending["oldest"] is None
    finally:
        engine.dispose()
    claim = claim_once(config, hint)
    assert claim is not None
    with migration_engine.begin() as db:
        started_epoch = db.scalar(
            text("SELECT extract(epoch FROM started_at) FROM app.sync_runs WHERE id=:id"),
            {"id": claim.id},
        )
        assert started_epoch is not None
    meter = usage.WorkerMeter(config, claim.tenant, claim.id, claim.lease)
    identity = await meter.reserve("bank_page", uuid4())
    await meter.finish(identity, "success", 1)
    engine = database(config)
    try:
        with engine.begin() as db:
            rows = db.scalar(
                text("SELECT worker.provider_usage_workloads(:principal,:tenant)"),
                {"principal": config.principal_id, "tenant": claim.tenant},
            )
            assert {row["kind"] for row in rows} == {"sync", "webhook"}
            assert all(set(row) == {"kind", "count", "oldest"} for row in rows)
            active = next(row for row in rows if row["kind"] == "sync")
            assert active["count"] == 1
            assert active["oldest"] == float(started_epoch)
    finally:
        engine.dispose()


@pytest.mark.parametrize(
    "change", ["lease", "null_lease", "tenant", "principal", "consent", "privacy_operation"]
)
async def test_actual_worker_cannot_choose_foreign_or_revoked_usage_scope(
    sync_source, ledger, migration_engine, change
):
    config = sync_source[1]
    hint = await start(ledger, sync_source)
    claim = claim_once(config, hint)
    assert claim is not None
    if change == "consent":
        await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    if change == "principal":
        with migration_engine.begin() as db:
            db.execute(
                text("UPDATE worker.principals SET status='revoked' WHERE id=:id"),
                {"id": config.principal_id},
            )
    engine = database(config)
    try:
        with engine.begin() as db:
            with pytest.raises(DBAPIError) as captured:
                db.scalar(
                    text(
                        "SELECT worker.provider_usage_reserve(:principal,:tenant,:run,:lease,:operation,:key)"
                    ),
                    {
                        "principal": config.principal_id,
                        "tenant": uuid4() if change == "tenant" else claim.tenant,
                        "run": claim.id,
                        "lease": None
                        if change == "null_lease"
                        else uuid4()
                        if change == "lease"
                        else claim.lease,
                        "operation": "privacy_delete"
                        if change == "privacy_operation"
                        else "bank_page",
                        "key": uuid4(),
                    },
                )
            assert getattr(captured.value.orig, "sqlstate", None) == "42501"
    finally:
        engine.dispose()
