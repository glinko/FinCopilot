"""Bounded statement hydration retains one full economic proof window."""

from dataclasses import asdict
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID

import pytest
from fincopilot_api import economic_contributions as api
from fincopilot_api.analytics_scope import AnalyticsQuery, OwnerSelection, digest
from fincopilot_api.finance_contracts import MoneyValue
from fincopilot_api.tenancy import TenantScope, VerifiedTenantTransaction, _Lifetime
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from test_financial_history import record

TENANT, WORKSPACE, ACCOUNT, PEER = (UUID(int=n) for n in (200, 100, 42, 43))


def posting(identity, minor=-9007199254740993, *, account=ACCOUNT):
    return {
        "id": str(identity),
        "workspace_id": str(WORKSPACE),
        "account_id": str(account),
        "amount_minor": str(minor),
        "currency": "USD",
        "currency_exponent": 2,
        "date": "2026-11-25",
        "account_type": "checking",
        "status": "posted",
        "source_revision": 1,
        "classification_revision": 0,
        "allocation_revision": 0,
        "allocation_state": "unresolved",
        "legacy": None,
        "decision": None,
        "review": None,
        "usage": "personal",
        "review_revision": 0,
        "input_token": "a" * 64,
    }


def relationship(identity, a, b, kind, amount):
    link = {
        "id": str(UUID(int=identity)),
        "tenant_id": str(TENANT),
        "kind": kind,
        "state": "confirmed",
        "revision": 1,
        "source_id": a["id"],
        "target_id": b["id"],
        "workspace_id": str(WORKSPACE),
        "target_workspace_id": str(WORKSPACE),
        "source_revision": 1,
        "target_revision": 1,
        "matched_amount_minor": str(amount),
        "currency": "USD",
        "currency_exponent": 2,
        "evidence_revision": "d" * 64,
        "current_evidence_revision": "d" * 64,
        "evidence_codes": [],
        "method_version": "economic_relationships_v1",
        "confirmed_by": None,
        "confirmed_at": None,
        "created_at": "2026-11-25T00:00:00Z",
        "updated_at": "2026-11-25T00:00:00Z",
    }
    return {"link": link, "source": a, "target": b}


def arrange(monkeypatch, count, *, linked=False):
    identities = tuple(UUID(int=n) for n in range(1001, 1001 + count))
    heads = {identity: posting(identity) for identity in identities}
    relations = []
    if linked:
        # The transfer straddles the new tenth-output boundary. The purchase
        # and its two refunds span all three initial statement batches.
        a, b = identities[9], identities[10]
        heads[a] = posting(a, -12000)
        heads[b] = posting(b, 12000, account=PEER)
        relations.append(relationship(9001, heads[a], heads[b], "internal_transfer", 12000))
        if count >= 21:
            a, b, c = identities[8], identities[19], identities[20]
            heads[a], heads[b], heads[c] = posting(a, -10000), posting(b, 3000), posting(c, 2000)
            relations.extend(
                (
                    relationship(9002, heads[a], heads[b], "refund", 3000),
                    relationship(9003, heads[a], heads[c], "refund", 2000),
                )
            )
    raw = {
        identity: {
            "posting": head,
            "relationships": [
                item
                for item in relations
                if head["id"] in {item["source"]["id"], item["target"]["id"]}
            ],
        }
        for identity, head in heads.items()
    }
    tenant = TenantScope(UUID(int=300), TENANT, 1, 1, "tenant_user")
    selected = OwnerSelection(
        AnalyticsQuery(
            view="personal",
            workspace_ids=(WORKSPACE,),
            start=date(2026, 11, 1),
            end_exclusive=date(2026, 12, 1),
            currency="USD",
        ),
        tenant,
        (ACCOUNT, PEER),
        "b" * 64,
        "c" * 64,
    )
    session = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(all=lambda: [(WORKSPACE, "personal")])),
        in_transaction=lambda: True,
    )
    context = VerifiedTenantTransaction(session, tenant, _Lifetime())
    current = AsyncMock(return_value=selected)
    monkeypatch.setattr(api, "current_owner", current)

    async def sql(actual, statement, values):
        assert actual is context and "app.contribution_batch_inputs(" in statement
        assert values["workspaces"] == [WORKSPACE] and values["accounts"] == [ACCOUNT, PEER]
        assert values["start"] == date(2026, 11, 1) and values["end"] == date(2026, 12, 1)
        assert values["currency"] == "USD"
        assert 1 <= len(values["transactions"]) <= 10
        return [raw[identity] for identity in values["transactions"]]

    collect = AsyncMock(side_effect=sql)
    monkeypatch.setattr(api, "reader_scalar", collect)

    async def hydrate(actual, scope, identity):
        assert actual is context and scope.tenant == tenant
        value = record()
        head = heads[identity]
        money = MoneyValue(amount_minor=head["amount_minor"], currency="USD", currency_exponent=2)
        return value.model_copy(
            update={
                "transaction": value.transaction.model_copy(
                    update={
                        "tenant_id": TENANT,
                        "id": identity,
                        "source_workspace_id": WORKSPACE,
                        "account_id": UUID(head["account_id"]),
                        "transaction_date": date(2026, 11, 25),
                        "amount": money,
                        "source_amount": money,
                    }
                )
            }
        )

    hydration = AsyncMock(side_effect=hydrate)
    monkeypatch.setattr(api.financial_history, "record", hydration)
    return context, selected, identities, raw, collect, hydration, current


@pytest.mark.parametrize("count", [10, 11, 26, 100])
async def test_complete_window_keeps_original_order_exact_money_and_prebatch_revision(
    monkeypatch, count
):
    context, selection, ids, raw, collect, hydration, _ = arrange(monkeypatch, count)
    ids = tuple(reversed(ids))
    result = await api.contributions(context, selection, ids)
    calls = collect.await_args_list
    assert [call.args[2]["transactions"] for call in calls] == [
        list(ids[offset : offset + 10]) for offset in range(0, count, 10)
    ]
    assert all(call.args[0] is context and call.args[2]["selected"] == list(ids) for call in calls)
    assert tuple(item.record.posting.id for item in result.items) == ids
    assert all(
        item.record.posting.amount.amount_minor == -9007199254740993 for item in result.items
    )
    assert hydration.await_count == count
    assert result.revision == digest(
        "economic-window-v1",
        selection.scope_key,
        selection.authority_revision,
        [],
        [raw[identity] for identity in ids],
        [asdict(item) for item in result.items],
        False,
    )


async def test_cross_batch_transfer_and_multiple_refunds_use_the_full_selected_set(monkeypatch):
    context, selection, ids, raw, collect, _, _ = arrange(monkeypatch, 100, linked=True)
    actual_evaluate = api.evaluate
    evaluation = []

    def evaluate(value, proof, *, selected_ids):
        evaluation.append(selected_ids)
        return actual_evaluate(value, proof, selected_ids=selected_ids)

    monkeypatch.setattr(api, "evaluate", evaluate)
    result = await api.contributions(context, selection, ids)
    kinds = {
        item.record.posting.id: {part.kind: part.amount.amount_minor for part in item.parts}
        for item in result.items
    }
    assert kinds[ids[9]] == {"transfer": -12000} and kinds[ids[10]] == {"transfer": 12000}
    assert kinds[ids[8]] == {"expense": -5000, "unresolved": -5000}
    assert kinds[ids[19]] == {"refund": 3000} and kinds[ids[20]] == {"refund": 2000}
    assert len(evaluation) == 100 and all(value == frozenset(ids) for value in evaluation)
    assert collect.await_count == 10
    assert result.revision == digest(
        "economic-window-v1",
        selection.scope_key,
        selection.authority_revision,
        [],
        [raw[identity] for identity in ids],
        [asdict(item) for item in result.items],
        False,
    )


@pytest.mark.parametrize(
    "failure",
    [FinancialConflict("synthetic late batch"), FinancialAccessDenied("synthetic revoked scope")],
)
async def test_final_batch_failure_never_evaluates_or_delivers_a_partial_window(
    monkeypatch, failure
):
    context, selection, ids, raw, collect, hydration, _ = arrange(monkeypatch, 100)
    collect.side_effect = [
        [raw[identity] for identity in ids[offset : offset + 10]] for offset in range(0, 90, 10)
    ] + [failure]
    evaluator = AsyncMock()
    monkeypatch.setattr(api, "evaluate", evaluator)
    with pytest.raises(type(failure)):
        await api.contributions(context, selection, ids)
    assert collect.await_count == 10
    hydration.assert_not_awaited()
    evaluator.assert_not_called()
    context.session.execute.assert_not_awaited()


async def test_malformed_final_batch_and_duplicate_selection_fail_closed(monkeypatch):
    context, selection, ids, raw, collect, hydration, _ = arrange(monkeypatch, 26)
    collect.side_effect = [
        [raw[identity] for identity in ids[:10]],
        [raw[identity] for identity in ids[10:20]],
        [],
    ]
    with pytest.raises(FinancialValidation):
        await api.contributions(context, selection, ids)
    assert collect.await_count == 3
    hydration.assert_not_awaited()
    collect.reset_mock()
    with pytest.raises(FinancialValidation):
        await api.contributions(context, selection, (ids[0], ids[0]))
    collect.assert_not_awaited()


async def test_final_authority_loss_after_last_hydration_withholds_the_complete_window(monkeypatch):
    context, selection, ids, _, collect, hydration, current = arrange(monkeypatch, 21)
    original = hydration.side_effect

    async def revoked_on_last_record(actual, scope, identity):
        value = await original(actual, scope, identity)
        if identity == ids[-1]:
            context._lifetime.active = False
        return value

    hydration.side_effect = revoked_on_last_record
    with pytest.raises(FinancialAccessDenied):
        await api.contributions(context, selection, ids)
    current.assert_awaited_once_with(context, selection)
    assert collect.await_count == 3 and hydration.await_count == 21
    assert all(call.args[2]["selected"] == list(ids) for call in collect.await_args_list)


async def test_current_owner_guard_runs_before_any_batch_or_financial_hydration(monkeypatch):
    context, selection, ids, _, collect, hydration, current = arrange(monkeypatch, 26)
    current.side_effect = FinancialAccessDenied("synthetic foreign owner")
    with pytest.raises(FinancialAccessDenied):
        await api.contributions(context, selection, ids)
    current.assert_awaited_once_with(context, selection)
    collect.assert_not_awaited()
    hydration.assert_not_awaited()
