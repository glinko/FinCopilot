"""Only the pre-write demo claim may retry; financial imports never replay."""
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, call, patch
from uuid import uuid4

import pytest
from fincopilot_api.synthetic import service
from fincopilot_api.synthetic.contracts import DatasetConfig
from fincopilot_financial_domain.errors import FinancialConflict, FinancialValidation
from sqlalchemy.exc import DBAPIError


def database_failure(code):
    original = RuntimeError("synthetic DB diagnostic")
    original.sqlstate = code
    return DBAPIError("synthetic statement", {}, original, False)


async def test_missing_processing_choice_cannot_generate_or_write_a_demo():
    context = context_with_results([])
    config = DatasetConfig('salaried', 1, 7, date(2026, 12, 4))
    with patch.object(service, 'generate') as generate:
        with pytest.raises(FinancialValidation):
            await service.activate(context, config, 'a' * 32)
    generate.assert_not_called()
    context.session.execute.assert_not_awaited()
    assert not context.session.entered


class Savepoint:
    def __init__(self, session):
        self.session = session
        self.error = None

    async def __aenter__(self):
        self.session.entered.append(self)
        return self

    async def __aexit__(self, kind, error, traceback):
        self.error = error
        self.session.exited.append(self)
        return False


def context_with_results(results):
    session = SimpleNamespace(entered=[], exited=[], execute=AsyncMock(side_effect=results))
    session.begin_nested = lambda: Savepoint(session)
    return SimpleNamespace(session=session, scope=SimpleNamespace(tenant_id=uuid4(), user_id=uuid4()),
        require_scope=Mock())


async def test_busy_claim_rolls_back_each_attempt_then_succeeds_once():
    first, second = database_failure("55P03"), database_failure("55P03")
    context = context_with_results([first, second, None])
    parameters = {"id": uuid4(), "namespace": uuid4(), "config": "{}", "instance": "a" * 32}
    with patch.object(service.asyncio, "sleep", new_callable=AsyncMock) as sleep:
        await service.begin_dataset(context, parameters)
    assert context.session.execute.await_count == 3
    assert len(context.session.entered) == len(context.session.exited) == 3
    assert len({id(item) for item in context.session.entered}) == 3
    assert [item.error for item in context.session.exited] == [first, second, None]
    assert sleep.await_args_list == [call(0.2), call(0.2)]
    for invocation in context.session.execute.await_args_list:
        assert str(invocation.args[0]).startswith("SELECT app.demo_begin(")
        assert invocation.args[1] == parameters


async def test_busy_claim_is_bounded_and_final_failure_propagates():
    failure = database_failure("55P03")
    context = context_with_results([failure] * 50)
    with patch.object(service.asyncio, "sleep", new_callable=AsyncMock) as sleep:
        with pytest.raises(DBAPIError) as result:
            await service.begin_dataset(context, {})
    assert result.value is failure
    assert context.session.execute.await_count == 50
    assert len(context.session.entered) == len(context.session.exited) == 50
    assert all(item.error is failure for item in context.session.exited)
    assert sleep.await_count == 49
    assert all(invocation == call(0.2) for invocation in sleep.await_args_list)


@pytest.mark.parametrize("code", ["42501", "23514", "40001", "40P01", "57014"])
async def test_unrelated_database_states_are_not_retried(code):
    failure = database_failure(code)
    context = context_with_results([failure])
    with patch.object(service.asyncio, "sleep", new_callable=AsyncMock) as sleep:
        with pytest.raises(DBAPIError) as result:
            await service.begin_dataset(context, {})
    assert result.value is failure
    context.session.execute.assert_awaited_once()
    assert len(context.session.exited) == 1 and context.session.exited[0].error is failure
    sleep.assert_not_awaited()


async def test_busy_database_error_during_import_never_retries_activation_or_import():
    config = DatasetConfig("salaried", 1, 7, date(2026, 12, 4))
    dataset = SimpleNamespace(dataset_id=uuid4(),
        workspaces=(SimpleNamespace(key="personal", name="Synthetic", type="personal", entity_type="unknown"),),
        connections=(SimpleNamespace(key="personal", workspace_key="personal"),))
    row = Mock()
    row.mappings.return_value.one.return_value = {"status": "building", "receipt": None}
    context = context_with_results([row, None])
    gateway = Mock()
    gateway.connect = AsyncMock(return_value=SimpleNamespace(id=uuid4()))
    gateway.import_snapshot = AsyncMock(side_effect=database_failure("55P03"))
    with (patch.object(service, "generate", return_value=dataset),
        patch.object(service, "DatasetProvider"), patch.object(service, "ProviderRegistry"),
        patch.object(service, "ProviderGateway", return_value=gateway),
        patch.object(service.privacy, "grant", new_callable=AsyncMock),
        patch.object(service, "create_workspace", new=AsyncMock(return_value=SimpleNamespace(id=uuid4()))),
        patch.object(service, "begin_dataset", new_callable=AsyncMock) as claim,
        patch.object(service.asyncio, "sleep", new_callable=AsyncMock) as sleep):
        with pytest.raises(FinancialConflict):
            await service.activate(context, config, "a" * 32, 'phase0-synthetic-v1')
    claim.assert_awaited_once()
    gateway.connect.assert_awaited_once()
    gateway.import_snapshot.assert_awaited_once()
    sleep.assert_not_awaited()
    assert len(context.session.entered) == len(context.session.exited) == 1
