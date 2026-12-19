"""Real PostgreSQL P0-10 activation/reset isolation; no shared database targets."""

import asyncio
import json
import re
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from uuid import UUID, uuid4

import httpx2 as httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from financial_fixture import tenant_transaction
from fincopilot_api import analytics_scope, finance
from fincopilot_api.app import create_app
from fincopilot_api.settings import load_settings
from fincopilot_api.synthetic.contracts import PERSONA_KEYS, DatasetConfig
from fincopilot_api.synthetic.generator import generate
from fincopilot_api.synthetic.service import DemoReceipt, activate, reset
from fincopilot_api.tenancy import TenantAccessDenied
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from fincopilot_financial_domain.models import Allocation
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_finance import imported
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant

pytestmark = pytest.mark.integration


def config(persona="salaried", seed=2718):
    return DatasetConfig(persona=persona, months=1, seed=seed, reference_date=date(2026, 12, 4))


@dataclass
class Activations:
    factory: object
    pending: dict = field(default_factory=dict)

    async def create(self, actor, value, factory=None):
        factory = factory or self.factory
        try:
            async with tenant_transaction(factory, actor) as context:
                receipt = await activate(
                    context, value, load_settings().instance_id, "phase0-synthetic-v1"
                )
        except (DBAPIError, FinancialAccessDenied, FinancialConflict, FinancialValidation) as error:
            try:
                error.add_note(
                    "Synthetic activation failed: " + json.dumps(closed_activation_failure(error))
                )
            except Exception:
                pass  # Diagnostics must never replace the actual activation failure.
            raise
        self.pending[(factory.kw["info"]["tenant_id"], actor.id, receipt.dataset_id)] = (
            factory,
            actor,
            receipt,
        )
        return receipt

    async def remove(self, actor, receipt, factory=None):
        factory = factory or self.factory
        async with tenant_transaction(factory, actor) as context:
            await reset(context, receipt.dataset_id, load_settings().instance_id)
        self.pending.pop((factory.kw["info"]["tenant_id"], actor.id, receipt.dataset_id), None)


@pytest.fixture
async def activations(ledger):
    tracker = Activations(ledger[0])
    try:
        yield tracker
    finally:
        # Each test-owned registration must be removed before the legacy ledger's
        # narrower known-table teardown runs. Never broaden its deletion scope.
        for factory, actor, receipt in reversed(tuple(tracker.pending.values())):
            await tracker.remove(actor, receipt, factory)


async def counts(factory, actor):
    async with tenant_transaction(factory, actor) as context:
        return {
            name: (
                await context.session.execute(text(f"SELECT count(*) FROM app.{name}"))
            ).scalar_one()
            for name in (
                "connections",
                "accounts",
                "transactions",
                "transaction_versions",
                "balance_snapshots",
                "classifications",
                "allocation_sets",
            )
        }


def closed_activation_failure(error):
    """Walk suppressed DB errors without reflecting SQL, values or messages."""
    allowed = {
        "app.demo_begin",
        "app.demo_complete",
        "app.demo_register",
        "app.finance_connection",
        "app.finance_account",
        "app.finance_import",
        "app.finance_balance",
        "app.finance_finalize",
        "app.finance_lock_transaction",
        "app.privacy_grant",
        "app.privacy_require_consent",
        "app.provider_source_origin",
    }
    diagnostics = []
    seen = set()
    while error is not None and id(error) not in seen and len(seen) < 16:
        seen.add(id(error))
        original = getattr(error, "orig", None)
        state = getattr(original, "sqlstate", None)
        if isinstance(state, str) and re.fullmatch(r"[A-Z0-9]{5}", state):
            context = getattr(getattr(original, "diag", None), "context", None)
            functions = (
                [
                    name
                    for name in re.findall(
                        r"^PL/pgSQL function ((?:app\.|worker\.)?[a-z_][a-z_0-9]{0,62})\(",
                        context[:16384],
                        re.MULTILINE,
                    )
                    if name in allowed
                ][:8]
                if isinstance(context, str)
                else []
            )
            diagnostics.append({"sqlstate": state, "functions": functions})
        error = error.__cause__ or error.__context__
    return diagnostics


def safe_sql_failure(stage, error):
    """Safe failure context only: never statement parameters or financial rows."""
    state = getattr(error.orig, "sqlstate", None)
    state = (
        state if isinstance(state, str) and re.fullmatch(r"[0-9A-Z]{5}", state) else "unreported"
    )
    raise AssertionError(
        f"Financial read {stage}: {type(error).__name__}, SQLSTATE={state}"
    ) from None


async def projection_execute(context, stage, statement, parameters):
    try:
        return await context.session.execute(text(statement), parameters)
    except DBAPIError as error:
        safe_sql_failure(stage, error)


async def assert_persisted_source_projection(factory, actor, receipt, dataset):
    """Compare actual PG facts and ledger arithmetic, never evaluation labels."""
    assert len(receipt.workspace_ids) == len(dataset.workspaces)
    workspace_ids = dict(
        zip((workspace.key for workspace in dataset.workspaces), receipt.workspace_ids)
    )
    async with tenant_transaction(factory, actor) as context:
        namespace = (
            await projection_execute(
                context,
                "namespace",
                "SELECT namespace_id FROM app.demo_datasets WHERE tenant_id=:tenant AND owner_user_id=:actor AND id=:id",
                {"tenant": context.scope.tenant_id, "actor": actor.id, "id": receipt.dataset_id},
            )
        ).scalar_one()
        connections = (
            (
                await projection_execute(
                    context,
                    "connections",
                    "SELECT c.id,c.workspace_id,c.provider,c.namespace,c.provider_namespace_id "
                    "FROM app.demo_resources r JOIN app.connections c ON (c.tenant_id,c.id)=(r.tenant_id,r.connection_id) "
                    "WHERE r.tenant_id=:tenant AND r.dataset_id=:dataset",
                    {"tenant": context.scope.tenant_id, "dataset": receipt.dataset_id},
                )
            )
            .mappings()
            .all()
        )
        assert len(connections) == len(dataset.connections)
        assert all(
            row["provider"] == "mock"
            and row["namespace"] == actor.id
            and row["provider_namespace_id"] == namespace
            for row in connections
        )
        for source in dataset.connections:
            workspace = workspace_ids[source.workspace_key]
            matching = [row for row in connections if row["workspace_id"] == workspace]
            assert len(matching) == 1
            connection = matching[0]["id"]
            account_rows = (
                (
                    await projection_execute(
                        context,
                        "accounts",
                        "SELECT * FROM app.accounts WHERE tenant_id=:tenant AND connection_id=:connection "
                        "AND source_workspace_id=:workspace ORDER BY id LIMIT 101",
                        {
                            "tenant": context.scope.tenant_id,
                            "connection": connection,
                            "workspace": workspace,
                        },
                    )
                )
                .mappings()
                .all()
            )
            assert len(account_rows) <= 100
            accounts = {row["external_id"]: row for row in account_rows}
            assert set(accounts) == {account.external_id for account in source.accounts}
            for expected in source.accounts:
                row = accounts[expected.external_id]
                assert (
                    row["name"],
                    row["account_type"],
                    row["ownership"],
                    row["usage"],
                    row["currency"],
                    row["currency_exponent"],
                ) == (
                    expected.name,
                    expected.account_type,
                    expected.ownership,
                    expected.usage,
                    expected.currency,
                    expected.currency_exponent,
                )
            tx_rows = []
            for account in account_rows:
                after = None
                for _ in range(11):
                    # Read two RLS relations separately, keyed by exact current
                    # version pairs. This oracle does not change or substitute
                    # for the application pagination exercised by the test.
                    statement = (
                        "SELECT t.id,t.account_id,t.external_id,t.source_workspace_id,t.source_revision,"
                        "t.allocation_revision,t.classification_revision,t.allocation_state,"
                        "t.active_allocation_set_id,t.effective_classification_id,t.currency,t.currency_exponent "
                        "FROM app.transactions t "
                        "WHERE t.tenant_id=:tenant AND t.provider='mock' AND t.account_id=:account "
                        "AND t.source_workspace_id=:workspace"
                    )
                    parameters = {
                        "tenant": context.scope.tenant_id,
                        "account": account["id"],
                        "workspace": workspace,
                    }
                    if after is not None:
                        statement += " AND t.id>:after"
                        parameters["after"] = after
                    statement += " ORDER BY t.id LIMIT 100"
                    page = (
                        (
                            await projection_execute(
                                context, "transaction_page", statement, parameters
                            )
                        )
                        .mappings()
                        .all()
                    )
                    assert len(page) <= 100
                    if not page:
                        break
                    assert after is None or all(row["id"].int > after.int for row in page)
                    versions = (
                        (
                            await projection_execute(
                                context,
                                "source_version_page",
                                "SELECT v.transaction_id,v.revision,v.source_workspace_id,v.amount_minor,v.source_amount_minor,"
                                "v.currency,v.currency_exponent,v.source_sign,v.transaction_date,v.status,v.merchant_name,v.provider_category "
                                "FROM app.transaction_versions v JOIN "
                                "unnest(CAST(:ids AS uuid[]),CAST(:revisions AS integer[])) AS requested(transaction_id,revision) "
                                "ON (v.transaction_id,v.revision)=(requested.transaction_id,requested.revision) "
                                "WHERE v.tenant_id=:tenant AND v.source_workspace_id=:workspace "
                                "ORDER BY v.transaction_id,v.revision LIMIT 101",
                                {
                                    "tenant": context.scope.tenant_id,
                                    "workspace": workspace,
                                    "ids": [row["id"] for row in page],
                                    "revisions": [row["source_revision"] for row in page],
                                },
                            )
                        )
                        .mappings()
                        .all()
                    )
                    assert len(versions) == len(page) <= 100
                    version_map = {
                        (row["transaction_id"], row["revision"]): row for row in versions
                    }
                    assert set(version_map) == {(row["id"], row["source_revision"]) for row in page}
                    for parent in page:
                        version = version_map[(parent["id"], parent["source_revision"])]
                        assert (
                            parent["source_workspace_id"],
                            parent["currency"],
                            parent["currency_exponent"],
                        ) == (
                            version["source_workspace_id"],
                            version["currency"],
                            version["currency_exponent"],
                        )
                        tx_rows.append(
                            {
                                **parent,
                                **{
                                    key: version[key]
                                    for key in (
                                        "amount_minor",
                                        "source_amount_minor",
                                        "source_sign",
                                        "transaction_date",
                                        "status",
                                        "merchant_name",
                                        "provider_category",
                                    )
                                },
                            }
                        )
                    assert len(tx_rows) <= 1000  # Existing accepted per-Connection import bound.
                    after = page[-1]["id"]
                    if len(page) < 100:
                        break
                else:
                    pytest.fail("Persisted projection transaction page bound exceeded")
            persisted = {(row["account_id"], row["external_id"]): row for row in tx_rows}
            assert set(persisted) == {
                (accounts[row.account_id]["id"], row.external_id) for row in source.transactions
            }
            for expected in source.transactions:
                row = persisted[(accounts[expected.account_id]["id"], expected.external_id)]
                facts = expected.facts
                assert type(row["amount_minor"]) is int and type(row["source_amount_minor"]) is int
                assert (
                    row["amount_minor"],
                    row["source_amount_minor"],
                    row["currency"],
                    row["currency_exponent"],
                    row["source_sign"],
                    row["transaction_date"],
                    row["status"],
                    row["merchant_name"],
                    row["provider_category"],
                ) == (
                    facts.normalized().amount_minor,
                    facts.source_amount.amount_minor,
                    facts.source_amount.currency,
                    facts.source_amount.currency_exponent,
                    facts.source_sign,
                    facts.transaction_date,
                    facts.status,
                    facts.merchant_name,
                    facts.provider_category,
                )
                assert row["source_revision"] == 1
                assert row["classification_revision"] == row["allocation_revision"] == 0
                assert row["effective_classification_id"] is row["active_allocation_set_id"] is None
                assert row["allocation_state"] == "unresolved"
            balances = []
            for account in account_rows:
                page = (
                    (
                        await projection_execute(
                            context,
                            "balances",
                            "SELECT * FROM app.balance_snapshots WHERE tenant_id=:tenant AND account_id=:account ORDER BY id LIMIT 101",
                            {"tenant": context.scope.tenant_id, "account": account["id"]},
                        )
                    )
                    .mappings()
                    .all()
                )
                assert len(page) <= 100
                balances.extend(page)
            balance_map = {(row["account_id"], row["snapshot_ref"]): row for row in balances}
            assert set(balance_map) == {
                (accounts[balance.account_id]["id"], balance.snapshot_ref)
                for balance in source.balances
            }
            opening = dict(source.opening_balances)
            for expected in source.balances:
                account = accounts[expected.account_id]
                row = balance_map[(account["id"], expected.snapshot_ref)]
                assert (row["currency"], row["currency_exponent"], row["account_type"]) == (
                    account["currency"],
                    account["currency_exponent"],
                    account["account_type"],
                )
                assert row["observed_at"] == expected.value.observed_at
                for column, value in (
                    ("current_minor", expected.value.current),
                    ("available_minor", expected.value.available),
                    ("credit_limit_minor", expected.value.credit_limit),
                    ("available_credit_minor", expected.value.available_credit),
                ):
                    assert row[column] == (value.amount_minor if value is not None else None)
                    assert row[column] is None or type(row[column]) is int
                if row["current_minor"] is not None:
                    # One account/currency at a time; pending/removed never affect
                    # the modeled closing ledger and no FX total is constructed.
                    posted = [
                        tx
                        for tx in tx_rows
                        if tx["account_id"] == account["id"] and tx["status"] == "posted"
                    ]
                    assert all(
                        (tx["currency"], tx["currency_exponent"])
                        == (row["currency"], row["currency_exponent"])
                        for tx in posted
                    )
                    assert row["current_minor"] == opening[expected.account_id].amount_minor + sum(
                        tx["amount_minor"] for tx in posted
                    )
            if tx_rows:
                ids = [row["id"] for row in tx_rows]
                for table in ("classifications", "allocation_sets"):
                    assert (
                        await projection_execute(
                            context,
                            table,
                            f"SELECT count(*) FROM app.{table} WHERE tenant_id=:tenant AND transaction_id=ANY(CAST(:ids AS uuid[]))",
                            {"tenant": context.scope.tenant_id, "ids": ids},
                        )
                    ).scalar_one() == 0


async def test_repeat_and_concurrent_activation_are_idempotent(ledger, activations):
    factory, a, *_ = ledger
    sentinel = await imported(ledger)
    before = await counts(factory, a)
    first = await activations.create(a, config())
    after = await counts(factory, a)
    assert isinstance(first.dataset_id, UUID) and first.workspace_ids
    assert first.account_count > 0 and first.transaction_count > 0
    assert after["transactions"] - before["transactions"] == first.transaction_count
    assert after["accounts"] - before["accounts"] == first.account_count
    assert after["classifications"] == before["classifications"]
    assert after["allocation_sets"] == before["allocation_sets"]
    again = await activations.create(a, config())
    assert again == first and await counts(factory, a) == after
    with pytest.raises(FinancialConflict):
        await activations.create(a, config("freelancer", 77))
    assert await counts(factory, a) == after
    await activations.remove(a, first)
    assert await counts(factory, a) == before
    concurrent = await asyncio.gather(
        *(activations.create(a, config("freelancer", 77)) for _ in range(2))
    )
    assert concurrent[0] == concurrent[1]
    second_counts = await counts(factory, a)
    assert second_counts["transactions"] - before["transactions"] == concurrent[0].transaction_count
    async with tenant_transaction(factory, a) as context:
        scope = await resolve_scope(context, "unified", None)
        preserved = await finance.get_transaction(context, scope, sentinel.id)
        assert preserved.source_revision == 1 and preserved.facts == sentinel.facts


async def test_reset_preserves_other_owner_and_unrelated_source_records(ledger, activations):
    factory, a, b, *_ = ledger
    sentinel = await imported(ledger)
    baseline = await counts(factory, a)
    own = await activations.create(a, config("small_business"))
    other = await activations.create(b, config("small_business"))
    assert own.dataset_id != other.dataset_id
    assert not set(own.workspace_ids) & set(other.workspace_ids)
    others = await counts(factory, b)
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(factory, a) as context:
            await reset(context, other.dataset_id, load_settings().instance_id)
    assert await counts(factory, b) == others
    await activations.remove(a, own)
    assert await counts(factory, a) == baseline
    assert await counts(factory, b) == others
    async with tenant_transaction(factory, a) as context:
        scope = await resolve_scope(context, "unified", None)
        assert (await finance.get_transaction(context, scope, sentinel.id)).facts == sentinel.facts


async def test_instance_and_expired_context_guards_are_atomic(ledger, activations):
    factory, a, *_ = ledger
    before = await counts(factory, a)
    wrong_instance = "0" * 32 if load_settings().instance_id != "0" * 32 else "1" * 32
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(factory, a) as context:
            await activate(context, config(), wrong_instance, "phase0-synthetic-v1")
    assert await counts(factory, a) == before
    async with tenant_transaction(factory, a) as context:
        expired = context
    with pytest.raises(FinancialAccessDenied):
        await activate(expired, config(), load_settings().instance_id, "phase0-synthetic-v1")
    assert await counts(factory, a) == before


async def test_same_actor_in_another_tenant_cannot_reset_foreign_demo(
    ledger, second_tenant, activations
):
    factory, a, *_ = ledger
    second_factory, *_ = second_tenant
    first = await activations.create(a, config("multiple_businesses"))
    second = await activations.create(a, config("multiple_businesses"), second_factory)
    try:
        assert first.dataset_id != second.dataset_id
        source_sets = []
        for selected, receipt in ((factory, first), (second_factory, second)):
            async with tenant_transaction(selected, a) as context:
                source_sets.append(
                    (
                        await context.session.execute(
                            text(
                                "SELECT id,external_id FROM app.accounts WHERE source_workspace_id=ANY(CAST(:ids AS uuid[]))"
                            ),
                            {"ids": list(receipt.workspace_ids)},
                        )
                    ).all()
                )
        assert not {row.id for row in source_sets[0]} & {row.id for row in source_sets[1]}
        assert {row.external_id for row in source_sets[0]} & {
            row.external_id for row in source_sets[1]
        }
        own_before, other_before = await counts(factory, a), await counts(second_factory, a)
        with pytest.raises(FinancialAccessDenied):
            async with tenant_transaction(second_factory, a) as context:
                await reset(context, first.dataset_id, load_settings().instance_id)
        await activations.remove(a, first)
        assert await counts(second_factory, a) == other_before
        assert (await counts(factory, a))["transactions"] < own_before["transactions"]
    finally:
        await activations.remove(a, second, second_factory)


async def test_unregistered_source_in_demo_namespace_prevents_destructive_reset(
    ledger, activations, migration_engine
):
    factory, a, *_ = ledger
    receipt = await activations.create(a, config())
    async with tenant_transaction(factory, a) as context:
        namespace = (
            await context.session.execute(
                text("SELECT namespace_id FROM app.demo_datasets WHERE id=:id"),
                {"id": receipt.dataset_id},
            )
        ).scalar_one()
        scope = await resolve_scope(context, "unified", None)
        manual = await finance.create_connection(
            context,
            scope,
            receipt.workspace_ids[0],
            "test-only-unregistered",
            namespace_id=namespace,
        )
    before = await counts(factory, a)
    try:
        with pytest.raises(FinancialAccessDenied):
            async with tenant_transaction(factory, a) as context:
                await reset(context, receipt.dataset_id, load_settings().instance_id)
        assert await counts(factory, a) == before
    finally:
        # This fixture's exact newly-created empty Connection only; product reset
        # is intentionally forbidden from deleting this unregistered source.
        with migration_engine.begin() as db:
            db.execute(
                text("DELETE FROM app.connections WHERE tenant_id=:tenant AND id=:id"),
                {"tenant": factory.kw["info"]["tenant_id"], "id": manual.id},
            )


async def test_revoked_membership_denies_demo_and_raw_delete_remains_unprivileged(
    ledger, activations, migration_engine
):
    factory, a, *_ = ledger
    receipt = await activations.create(a, config())
    tenant = factory.kw["info"]["tenant_id"]
    before = await counts(factory, a)
    async with tenant_transaction(factory, a) as context:
        assert (
            await context.session.execute(
                text("SELECT has_table_privilege(current_user,'app.transactions','DELETE')")
            )
        ).scalar_one() is False
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.tenant_memberships SET status='revoked' WHERE tenant_id=:tenant AND user_id=:user"
            ),
            {"tenant": tenant, "user": a.id},
        )
    try:
        with pytest.raises(TenantAccessDenied):
            async with tenant_transaction(factory, a) as context:
                await reset(context, receipt.dataset_id, load_settings().instance_id)
    finally:
        with migration_engine.begin() as db:
            db.execute(
                text(
                    "UPDATE app.tenant_memberships SET status='active' WHERE tenant_id=:tenant AND user_id=:user"
                ),
                {"tenant": tenant, "user": a.id},
            )
    assert await counts(factory, a) == before


async def test_three_activation_reset_cycles_do_not_accumulate_workspace_shells(
    ledger, activations
):
    factory, a, *_ = ledger

    async def workspaces():
        async with tenant_transaction(factory, a) as context:
            return set(
                (await context.session.execute(text("SELECT id FROM app.workspaces"))).scalars()
            )

    original = await workspaces()
    for _ in range(3):
        receipt = await activations.create(a, config("multiple_businesses"))
        assert set(receipt.workspace_ids) <= await workspaces()
        await activations.remove(a, receipt)
        assert await workspaces() == original


async def test_reset_retains_workspace_referenced_by_unrelated_source_or_allocation(
    ledger, activations
):
    factory, a, *_ = ledger
    receipt = await activations.create(a, config())
    retained = receipt.workspace_ids[0]
    async with tenant_transaction(factory, a) as context:
        scope = await resolve_scope(context, "unified", None)
        manual = await finance.create_connection(
            context,
            scope,
            retained,
            "independent-manual-source",
            namespace_id=factory.kw["info"]["namespace_id"],
        )
    await activations.remove(a, receipt)
    async with tenant_transaction(factory, a) as context:
        assert (
            await context.session.execute(
                text("SELECT count(*) FROM app.connections WHERE id=:id"), {"id": manual.id}
            )
        ).scalar_one() == 1
        assert (
            await context.session.execute(
                text("SELECT count(*) FROM app.workspaces WHERE id=:id"), {"id": retained}
            )
        ).scalar_one() == 1
    target_demo = await activations.create(a, config(seed=314))
    target = target_demo.workspace_ids[0]
    sentinel = await imported(ledger)
    async with tenant_transaction(factory, a) as context:
        scope = await resolve_scope(context, "unified", None)
        allocation = await finance.finalize_allocations(
            context,
            scope,
            sentinel.id,
            1,
            0,
            (Allocation(target, Money(-120000, "USD", 2), "personal"),),
        )
    await activations.remove(a, target_demo)
    async with tenant_transaction(factory, a) as context:
        assert (
            await context.session.execute(
                text("SELECT count(*) FROM app.workspaces WHERE id=:id"), {"id": target}
            )
        ).scalar_one() == 1
        assert (
            await context.session.execute(
                text("SELECT active_allocation_set_id FROM app.transactions WHERE id=:id"),
                {"id": sentinel.id},
            )
        ).scalar_one() == allocation
        assert (
            await context.session.execute(
                text(
                    "SELECT count(*) FROM app.transaction_allocations WHERE set_id=:id AND workspace_id=:workspace"
                ),
                {"id": allocation, "workspace": target},
            )
        ).scalar_one() == 1


async def test_valid_owner_transfer_denies_cached_activation_and_reset(
    ledger, activations, migration_engine
):
    factory, a, b, *_ = ledger
    receipt = await activations.create(a, config())
    workspace = receipt.workspace_ids[0]
    tenant = factory.kw["info"]["tenant_id"]
    parameters = {
        "workspace": workspace,
        "tenant": tenant,
        "a": a.id,
        "b": b.id,
        "membership": uuid4(),
    }
    with migration_engine.begin() as db:
        # Keep all ownership FKs valid at commit: the synthetic fixture transfers
        # ownership atomically, without disabling a trigger or constraint.
        db.execute(
            text(
                "UPDATE app.memberships SET role='Viewer' WHERE tenant_id=:tenant AND workspace_id=:workspace AND user_id=:a"
            ),
            parameters,
        )
        db.execute(
            text(
                "INSERT INTO app.memberships(id,tenant_id,workspace_id,user_id,role) VALUES(:membership,:tenant,:workspace,:b,'Owner')"
            ),
            parameters,
        )
        db.execute(
            text(
                "UPDATE app.workspaces SET owner_user_id=:b WHERE tenant_id=:tenant AND id=:workspace"
            ),
            parameters,
        )
    try:
        for action in ("activate", "reset"):
            with pytest.raises(FinancialAccessDenied):
                async with tenant_transaction(factory, a) as context:
                    if action == "activate":
                        await activate(
                            context, config(), load_settings().instance_id, "phase0-synthetic-v1"
                        )
                    else:
                        await reset(context, receipt.dataset_id, load_settings().instance_id)
        with migration_engine.begin() as db:
            assert (
                db.execute(
                    text(
                        "SELECT count(*) FROM app.demo_datasets WHERE tenant_id=:tenant AND id=:id"
                    ),
                    {"tenant": tenant, "id": receipt.dataset_id},
                ).scalar_one()
                == 1
            )
    finally:
        with migration_engine.begin() as db:
            db.execute(
                text(
                    "DELETE FROM app.memberships WHERE tenant_id=:tenant AND workspace_id=:workspace AND user_id=:b"
                ),
                parameters,
            )
            db.execute(
                text(
                    "UPDATE app.memberships SET role='Owner' WHERE tenant_id=:tenant AND workspace_id=:workspace AND user_id=:a"
                ),
                parameters,
            )
            db.execute(
                text(
                    "UPDATE app.workspaces SET owner_user_id=:a WHERE tenant_id=:tenant AND id=:workspace"
                ),
                parameters,
            )


@pytest.mark.parametrize("persona", PERSONA_KEYS)
async def test_phase_two_demo_scoped_analytics(ledger, activations, persona):
    """Real activation through scoped analytics, without treating a household as a grant."""
    factory, owner, other, *_ = ledger
    baseline = await counts(factory, owner)
    # The third freelance month deliberately has no client receipts.
    months = 3 if persona == "freelancer" else 1
    value = DatasetConfig(persona, months, 224, date(2026, 11, 30))
    dataset = generate(value)
    receipt = await activations.create(owner, value)
    assert await activations.create(owner, value) == receipt
    sources = {source.workspace_key: source for source in dataset.connections}
    assert len(receipt.workspace_ids) == len(set(receipt.workspace_ids)) == len(sources)
    accounts, seen = set(), set()
    posted = []
    for workspace, identity in zip(dataset.workspaces, receipt.workspace_ids, strict=True):
        source = sources[workspace.key]
        query = analytics_scope.AnalyticsQuery(
            view=workspace.type,
            workspace_ids=(identity,),
            start=dataset.history_start,
            end_exclusive=date(2026, 12, 1),
        )
        with pytest.raises(FinancialAccessDenied):
            async with tenant_transaction(factory, other) as context:
                await analytics_scope.select_owner(context, query)

        # Preserve multiplicity of separate equal purchases and exact currency/exponent.
        expected = Counter(
            (row.facts.transaction_date, row.facts.normalized(), row.facts.merchant_name)
            for row in source.transactions
            if row.facts.status == "posted"
        )
        observed = Counter()
        async with tenant_transaction(factory, owner) as context:
            selection = await analytics_scope.select_owner(context, query)
            assert len(selection.account_ids) == len(source.accounts)
            assert accounts.isdisjoint(selection.account_ids)
            accounts.update(selection.account_ids)
            cursor = None
            for _ in range(1 + len(source.transactions) // 10):
                page = await analytics_scope.owner_records(context, selection, cursor, limit=10)
                assert page.coverage == "bounded_local_window"
                assert [item.object_id for item in page.evidence] == [
                    item.transaction.id for item in page.items
                ]
                for item in page.items:
                    tx = item.transaction
                    assert tx.id not in seen and tx.tenant_id == ledger[3].tenant_id
                    assert (
                        tx.source_workspace_id == identity
                        and tx.account_id in selection.account_ids
                    )
                    assert tx.status == "posted" and tx.amount == tx.source_amount
                    seen.add(tx.id)
                    observed[tx.transaction_date, tx.amount.domain(), tx.merchant_name] += 1
                    posted.append(tx)
                if page.next_cursor is None:
                    break
                assert cursor is None or page.next_cursor.int > cursor.int
                cursor = page.next_cursor
            else:
                pytest.fail("Demo analytics exceeded its source row bound")
        assert observed == expected
    assert len(accounts) == receipt.account_count
    assert {tx.amount.currency for tx in posted} == {"USD", "EUR"}
    assert sum(tx.amount.domain() == Money(-777, "USD", 2) for tx in posted) == 2
    if persona == "freelancer":
        assert {
            tx.transaction_date.month for tx in posted if tx.merchant_name == "Sample Counterparty"
        } == {9, 10}
    if persona == "multiple_businesses":
        assert (
            len(
                {
                    tx.source_workspace_id
                    for tx in posted
                    if tx.merchant_name == "Sample Common Supplier"
                }
            )
            == 2
        )
    await activations.remove(owner, receipt)
    assert await counts(factory, owner) == baseline


@pytest.mark.parametrize(
    "persona",
    [
        "salaried",
        "family",
        "freelancer",
        "small_business",
        "financial_stress",
        "multiple_businesses",
    ],
)
async def test_maximum_24_month_demo_imports_and_resets_for_each_persona(
    ledger, activations, persona
):
    factory, a, *_ = ledger
    baseline = await counts(factory, a)
    value = DatasetConfig(persona, 24, 314159, date(2026, 12, 4))
    expected = generate(value)
    receipt = await activations.create(a, value)
    after = await counts(factory, a)
    assert after["transactions"] - baseline["transactions"] == receipt.transaction_count
    assert after["accounts"] - baseline["accounts"] == receipt.account_count
    assert (
        receipt.transaction_count > 100
    )  # Actual multi-page ingestion, not only a pure generator check.
    async with tenant_transaction(factory, a) as context:
        scope = await resolve_scope(context, "unified", list(receipt.workspace_ids))
        assert await context.session.scalar(text("SHOW statement_timeout")) == "1500ms"
        try:
            app_page = await finance.list_transactions(context, scope, limit=100, offset=0)
        except DBAPIError as error:
            safe_sql_failure("application_list_transactions_page", error)
        assert len(app_page) == min(receipt.transaction_count, 100)
        assert len({row.id for row in app_page}) == len(app_page)
        assert all(row.source_workspace_id in receipt.workspace_ids for row in app_page)
    await assert_persisted_source_projection(factory, a, receipt, expected)
    await activations.remove(a, receipt)
    assert await counts(factory, a) == baseline


async def test_http_demo_requires_active_tenant_csrf_and_never_exposes_truth(ledger, activations):
    factory, a, b, personal, *_ = ledger
    async with tenant_transaction(factory, a) as context:
        subjects = {
            user.id: (
                await context.session.execute(
                    text("SELECT oidc_subject FROM app.users WHERE id=:id"), {"id": user.id}
                )
            ).scalar_one()
            for user in (a, b)
        }
    settings = load_settings()
    app = create_app(settings)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = int(time.time())
    tokens = {
        user.id: jwt.encode(
            {
                "iss": settings.oidc_issuer,
                "sub": subjects[user.id],
                "aud": "fincopilot-api",
                "azp": "fincopilot-bff",
                "typ": "Bearer",
                "jti": uuid4().hex,
                "iat": now,
                "exp": now + 300,
            },
            key,
            algorithm="RS256",
            headers={"kid": "synthetic-demo-test"},
        )
        for user in (a, b)
    }
    body = {
        "consent_version": "phase0-synthetic-v1",
        "persona": "family",
        "months": 1,
        "seed": 9001,
        "reference_date": "2026-12-04",
        "income_minor": 400000,
        "expense_minor": 200000,
    }
    async with app.router.lifespan_context(app):
        app.state.oidc.keys = {
            "synthetic-demo-test": jwt.PyJWK.from_json(
                jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key())
            )
        }
        app.state.oidc.expires = time.monotonic() + 300
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url=settings.app_origin
        ) as client:
            assert (await client.post("/api/v1/demo/activate", json=body)).status_code == 401
            assert (await client.get("/api/v1/demo/profiles")).status_code == 401
            assert (await client.get("/api/v1/demo/current")).status_code == 401

            async def login(actor):
                cookie, _ = await app.state.sessions_store.create(
                    tokens[actor.id], await app.state.oidc.access(tokens[actor.id])
                )
                client.cookies.clear()
                client.cookies.set("fc_session", cookie)
                initial = (await client.get("/api/auth/session")).json()
                selected = await client.post(
                    "/api/auth/tenant",
                    headers={"Origin": settings.app_origin, "X-CSRF-Token": initial["csrf_token"]},
                    json={
                        "tenant_id": str(personal.tenant_id),
                        "session_generation": initial["session_generation"],
                    },
                )
                assert selected.status_code == 200
                active = selected.json()
                return {
                    "Origin": settings.app_origin,
                    "X-CSRF-Token": active["csrf_token"],
                    "X-Tenant-Id": str(personal.tenant_id),
                    "X-Session-Generation": active["session_generation"],
                }

            headers = await login(a)
            assert (await client.get("/api/v1/demo/current", headers=headers)).json() == {
                "dataset_id": None
            }
            catalog = await client.get("/api/v1/demo/profiles", headers=headers)
            assert catalog.status_code == 200
            assert {entry["key"] for entry in catalog.json()} == {
                "salaried",
                "family",
                "freelancer",
                "small_business",
                "financial_stress",
                "multiple_businesses",
            }
            assert (
                await client.post(
                    "/api/v1/demo/activate",
                    headers={k: v for k, v in headers.items() if k != "X-CSRF-Token"},
                    json=body,
                )
            ).status_code == 403
            before_choice = await counts(factory, a)
            assert (
                await client.post(
                    "/api/v1/demo/activate",
                    headers=headers,
                    json={k: v for k, v in body.items() if k != "consent_version"},
                )
            ).status_code == 422
            assert await counts(factory, a) == before_choice
            response = await client.post("/api/v1/demo/activate", headers=headers, json=body)
            assert response.status_code == 200
            receipt = DemoReceipt.model_validate(response.json())
            assert (await client.get("/api/v1/demo/current", headers=headers)).json() == {
                "dataset_id": str(receipt.dataset_id)
            }
            activations.pending[(personal.tenant_id, a.id, receipt.dataset_id)] = (
                factory,
                a,
                receipt,
            )
            assert (
                not {"ground_truth", "expected_labels", "allocations", "economic_type"}
                & response.json().keys()
            )
            accounts = await client.get(
                "/api/v1/accounts", headers=headers, params={"mode": "unified"}
            )
            assert accounts.status_code == 200
            transactions = await client.get(
                "/api/v1/transactions", headers=headers, params={"mode": "unified"}
            )
            assert transactions.status_code == 200
            assert (
                "expected_labels" not in transactions.text
                and "ground_truth" not in transactions.text
            )
            generated_rows = [
                row
                for row in transactions.json()
                if row["source_workspace_id"] in {str(item) for item in receipt.workspace_ids}
            ]
            assert generated_rows
            assert all(
                row["provider_category"] is None
                and row["classification_revision"] == 0
                and row["allocation_revision"] == 0
                for row in generated_rows
            )
            assert (
                await client.post(
                    "/api/v1/demo/activate",
                    headers=headers,
                    json={**body, "expected_labels": {"invented": "business"}},
                )
            ).status_code == 422
            assert (
                await client.get("/api/v1/demo/ground-truth", headers=headers)
            ).status_code == 404
            denied = await login(b)
            assert (await client.get("/api/v1/demo/current", headers=denied)).json() == {
                "dataset_id": None
            }
            assert (
                await client.post(
                    "/api/v1/demo/reset",
                    headers=denied,
                    json={"dataset_id": str(receipt.dataset_id)},
                )
            ).status_code == 404
            headers = await login(a)
            reset_response = await client.post(
                "/api/v1/demo/reset", headers=headers, json={"dataset_id": str(receipt.dataset_id)}
            )
            assert reset_response.status_code == 204
            assert (await client.get("/api/v1/demo/current", headers=headers)).json() == {
                "dataset_id": None
            }
            activations.pending.pop((personal.tenant_id, a.id, receipt.dataset_id))
