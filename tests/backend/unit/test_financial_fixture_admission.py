"""Test-only admission retries cannot replay verified financial operations."""

import asyncio
import importlib.util
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fincopilot_financial_domain.errors import FinancialAccessDenied, FinancialConflict
from sqlalchemy.exc import OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeout

SPEC = importlib.util.spec_from_file_location(
    "financial_fixture_admission_unit",
    Path(__file__).resolve().parents[1] / "integration" / "financial_fixture.py",
)
FIXTURE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(FIXTURE)


def backoff(monkeypatch, implementation=None):
    sleep = implementation or AsyncMock()
    # Do not mutate asyncio.sleep globally in the test process.
    monkeypatch.setattr(FIXTURE, "asyncio", SimpleNamespace(sleep=sleep))
    return sleep


async def test_failed_admission_closes_original_context_before_retry_and_runs_body_once(
    monkeypatch,
):
    events, attempts = [], []
    factory, user, verified = object(), object(), object()

    @asynccontextmanager
    async def transaction(actual_factory, actual_user):
        assert actual_factory is factory and actual_user is user
        attempts.append(len(attempts) + 1)
        number = attempts[-1]
        events.append(("enter", number))
        try:
            if number == 1:
                raise PoolTimeout("Synthetic pool admission unavailable")
            yield verified
        finally:
            events.append(("rollback_close", number))

    async def sleep(delay):
        assert events[-1] == ("rollback_close", 1)
        events.append(("backoff", delay))

    monkeypatch.setattr(FIXTURE, "tenant_transaction", transaction)
    backoff(monkeypatch, sleep)
    async with FIXTURE.admitted_tenant_transaction(factory, user) as actual:
        assert actual is verified
        events.append(("body", 2))
    assert events == [
        ("enter", 1),
        ("rollback_close", 1),
        ("backoff", 0.05),
        ("enter", 2),
        ("body", 2),
        ("rollback_close", 2),
    ]


@pytest.mark.parametrize("phase", ["body", "exit"])
async def test_pool_timeout_after_entry_never_replays_operation(monkeypatch, phase):
    entered, closed, body = [], [], []
    failure = PoolTimeout("Synthetic post-entry failure")

    @asynccontextmanager
    async def transaction(factory, user):
        entered.append(True)
        try:
            yield object()
            if phase == "exit":
                raise failure
        finally:
            closed.append(True)

    monkeypatch.setattr(FIXTURE, "tenant_transaction", transaction)
    sleep = backoff(monkeypatch)
    with pytest.raises(PoolTimeout) as caught:
        async with FIXTURE.admitted_tenant_transaction(object(), object()):
            body.append(True)
            if phase == "body":
                raise failure
    assert caught.value is failure
    assert len(entered) == len(closed) == len(body) == 1
    sleep.assert_not_awaited()


class OtherPoolTimeout(PoolTimeout):
    pass


@pytest.mark.parametrize("phase", ["entry", "body"])
@pytest.mark.parametrize(
    "failure",
    [
        OperationalError(None, None, Exception("Synthetic database failure")),
        FinancialConflict("Synthetic financial conflict"),
        FinancialAccessDenied("Synthetic access denial"),
        AssertionError("Synthetic assertion failure"),
        TimeoutError("Synthetic non-pool deadline"),
        OtherPoolTimeout("Synthetic different exception type"),
        asyncio.CancelledError(),
    ],
    ids=["dbapi", "conflict", "access", "assertion", "deadline", "subclass", "cancelled"],
)
async def test_other_failures_are_not_admission_retries(monkeypatch, phase, failure):
    entered, closed = [], []

    @asynccontextmanager
    async def transaction(factory, user):
        entered.append(True)
        try:
            if phase == "entry":
                raise failure
            yield object()
        finally:
            closed.append(True)

    monkeypatch.setattr(FIXTURE, "tenant_transaction", transaction)
    sleep = backoff(monkeypatch)
    with pytest.raises(type(failure)) as caught:
        async with FIXTURE.admitted_tenant_transaction(object(), object()):
            raise failure
    assert caught.value is failure
    assert len(entered) == len(closed) == 1
    sleep.assert_not_awaited()


async def test_exhausted_admission_propagates_third_failure_after_three_closed_attempts(
    monkeypatch,
):
    failures = [PoolTimeout("Synthetic rejected admission") for _ in range(3)]
    entered, closed, delays = [], [], []

    @asynccontextmanager
    async def transaction(factory, user):
        index = len(entered)
        entered.append(index)
        try:
            raise failures[index]
            yield  # pragma: no cover - supplies the contextmanager protocol only.
        finally:
            closed.append(index)

    async def sleep(delay):
        assert entered == closed
        delays.append(delay)

    monkeypatch.setattr(FIXTURE, "tenant_transaction", transaction)
    backoff(monkeypatch, sleep)
    with pytest.raises(PoolTimeout) as caught:
        async with FIXTURE.admitted_tenant_transaction(object(), object()):
            pytest.fail("Exhausted admission reached a financial operation")
    assert caught.value is failures[2]
    assert entered == closed == [0, 1, 2] and delays == [0.05, 0.1]


@pytest.mark.parametrize("phase", ["entry", "body", "cleanup"])
async def test_cancellation_closes_original_context_without_retry(monkeypatch, phase):
    reached = asyncio.Event()
    entered, closed = [], []

    @asynccontextmanager
    async def transaction(factory, user):
        entered.append(True)
        try:
            if phase == "entry":
                reached.set()
                await asyncio.Event().wait()
            yield object()
        finally:
            try:
                if phase == "cleanup":
                    reached.set()
                    await asyncio.Event().wait()
            finally:
                closed.append(True)

    monkeypatch.setattr(FIXTURE, "tenant_transaction", transaction)
    sleep = backoff(monkeypatch)

    async def caller():
        async with FIXTURE.admitted_tenant_transaction(object(), object()):
            if phase == "body":
                reached.set()
                await asyncio.Event().wait()

    task = asyncio.create_task(caller())
    try:
        await asyncio.wait_for(reached.wait(), 1)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert task.cancelled() and entered == closed == [True]
        sleep.assert_not_awaited()
    finally:
        if not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


async def test_cancellation_during_backoff_cannot_start_another_attempt(monkeypatch):
    entered, closed = [], []
    reached = asyncio.Event()

    @asynccontextmanager
    async def transaction(factory, user):
        entered.append(True)
        try:
            raise PoolTimeout("Synthetic admission failure")
            yield  # pragma: no cover - supplies the contextmanager protocol only.
        finally:
            closed.append(True)

    async def sleep(delay):
        assert entered == closed == [True]
        reached.set()
        await asyncio.Event().wait()

    monkeypatch.setattr(FIXTURE, "tenant_transaction", transaction)
    backoff(monkeypatch, sleep)

    async def caller():
        async with FIXTURE.admitted_tenant_transaction(object(), object()):
            pytest.fail("Cancelled backoff reached a financial operation")

    task = asyncio.create_task(caller())
    try:
        await asyncio.wait_for(reached.wait(), 1)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert task.cancelled() and entered == closed == [True]
    finally:
        if not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
