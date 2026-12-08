"""Transaction-event sequencing only; PostgreSQL authority is tested separately."""

import asyncio
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest
from fincopilot_api import privacy_worker_guard as guard
from fincopilot_api.privacy_storage import PrivacyUnavailable
from fincopilot_api.worker.store import TransientFailure
from sqlalchemy import create_engine, text


@pytest.fixture
def guarded(monkeypatch):
    state = {"held": False, "head": True, "checks": 0, "releases": 0}

    class Journal:
        def __init__(self, control):
            pass

        @contextmanager
        def lock(self):
            assert not state["held"]
            state["held"] = True
            try:
                yield
            finally:
                state["held"] = False
                state["releases"] += 1

    def matches(connection, journal, instance):
        assert state["held"]
        state["checks"] += 1
        return state["head"]

    monkeypatch.setattr(guard, "load_control", lambda path: SimpleNamespace(instance_id="test"))
    monkeypatch.setattr(guard, "SuppressionJournal", Journal)
    monkeypatch.setattr(guard, "_head_matches", matches)
    engine = create_engine("sqlite://")
    guard.install_worker_guard(engine, Path("/private/control"), "test")
    try:
        yield engine, state
    finally:
        engine.dispose()
        assert not state["held"]


@pytest.mark.parametrize("operation", ["commit", "rollback"])
def test_authority_lock_spans_actual_dbapi_operation_and_pool_reset(
    guarded, monkeypatch, operation
):
    engine, state = guarded
    method = "do_" + operation
    original = getattr(engine.dialect, method)
    seen = []

    def operation_checked(connection):
        # First-connect dialect initialization can issue rollback without a transaction.
        if state["checks"]:
            assert state["held"]
            seen.append(operation)
        original(connection)

    monkeypatch.setattr(engine.dialect, method, operation_checked)
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
        assert state["held"]
        getattr(connection, operation)()
        assert state["held"]  # Commit event alone must never unlock authority.
    assert seen and not state["held"] and state["releases"] == 1


def test_each_transaction_rechecks_head_even_if_engine_and_connection_are_reused(guarded):
    engine, state = guarded
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
        connection.commit()
        state["head"] = False
        with pytest.raises(TransientFailure, match="^privacy_authority_unavailable$"):
            connection.execute(text("SELECT 2"))
    assert state["checks"] == 2 and state["releases"] == 1
    assert not state["held"]


def test_failed_first_check_releases_authority_and_blocks_statement(guarded):
    engine, state = guarded
    state["head"] = False
    with pytest.raises(TransientFailure, match="^privacy_authority_unavailable$"):
        with engine.begin() as connection:
            connection.execute(text("SELECT 1"))
    assert state["checks"] == 1 and state["releases"] == 1
    assert not state["held"]


def test_configuration_is_idempotent_but_cannot_be_replaced(guarded):
    engine, state = guarded
    guard.install_worker_guard(engine, Path("/private/control"), "test")
    with pytest.raises(PrivacyUnavailable):
        guard.install_worker_guard(engine, Path("/different/control"), "test")
    with engine.begin() as connection:
        assert connection.scalar(text("SELECT 1")) == 1
    assert state["checks"] == 1 and state["releases"] == 1


def test_control_reload_cannot_verify_new_journal_under_old_journal_lock(guarded, monkeypatch):
    engine, state = guarded
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
        connection.commit()
        monkeypatch.setattr(
            guard, "load_control", lambda path: SimpleNamespace(instance_id="test", key="rotated")
        )
        with pytest.raises(TransientFailure, match="^privacy_authority_unavailable$"):
            connection.execute(text("SELECT 2"))
        assert state["held"]
        assert state["checks"] == 1  # New journal was never verified under the old lock.
    assert not state["held"] and state["releases"] == 1


def test_physical_invalidation_closes_connection_before_releasing_guard(guarded, monkeypatch):
    engine, state = guarded
    original = engine.dialect.do_close
    seen = []

    def close(connection):
        assert state["held"]
        original(connection)
        seen.append("closed")

    monkeypatch.setattr(engine.dialect, "do_close", close)
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
        connection.invalidate()
        assert seen == ["closed"]
        assert not state["held"]
    assert state["releases"] == 1


def test_api_guard_requires_trusted_financial_request_context(guarded):
    from fincopilot_api.privacy_admission import FINANCIAL_REQUEST

    _, state = guarded
    engine = create_engine("sqlite://")
    guard.install_api_guard(engine, Path("/private/control"), "test")
    state["head"] = False
    try:
        with engine.begin() as connection:
            assert connection.scalar(text("SELECT 1")) == 1
        assert state["checks"] == 0 and not state["held"]
        token = FINANCIAL_REQUEST.set(True)
        try:
            with pytest.raises(PrivacyUnavailable):
                with engine.begin() as connection:
                    connection.execute(text("SELECT 1"))
        finally:
            FINANCIAL_REQUEST.reset(token)
        assert state["checks"] == 1 and not state["held"]
    finally:
        engine.dispose()


def test_cancelled_head_check_releases_lease_and_preserves_cancellation(guarded, monkeypatch):
    engine, state = guarded

    def cancelled(*args):
        raise asyncio.CancelledError()

    monkeypatch.setattr(guard, "_head_matches", cancelled)
    with pytest.raises(asyncio.CancelledError):
        with engine.begin() as connection:
            connection.execute(text("SELECT 1"))
    assert not state["held"] and state["releases"] == 1
