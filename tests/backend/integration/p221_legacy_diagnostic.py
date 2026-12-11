"""Opt-in timings, never a substitute for the unchanged functional inventory.

Run this file explicitly with ``-s``. Its filename excludes normal collection.
The original reference is not retried or warmed before its first execution.
"""

import json
import re
import time

import pytest
import test_contribution_batches as original
from financial_fixture import tenant_transaction
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_analytics_authority import guard
from test_contribution_batches import params
from test_economic_contributions import contribution_ledger as contribution_ledger
from test_economic_relationship_invariants import economic_ledger as economic_ledger
from test_finance import ledger as ledger

pytestmark = pytest.mark.integration


def sqlstate(error):
    cause = error
    for _ in range(8):
        if isinstance(cause, DBAPIError):
            value = getattr(cause.orig, "sqlstate", None)
            return (
                value
                if isinstance(value, str) and re.fullmatch(r"[A-Z0-9]{5}", value)
                else "UNKNOWN"
            )
        if cause is None:
            break
        cause = cause.__context__
    return "UNKNOWN"


def emit(stage, ordinal, selected_count, output_count, started, state):
    assert stage in {"legacy_reference", "economic_read", "contribution_batch", "component_setup"}
    assert state == "UNKNOWN" or re.fullmatch(r"[A-Z0-9]{5}", state)
    print(
        "P221_LEGACY_DIAGNOSTIC "
        + json.dumps(
            {
                "stage": stage,
                "ordinal": ordinal,
                "selected_count": selected_count,
                "output_count": output_count,
                "elapsed_ms": int((time.perf_counter() - started) * 1000),
                "sqlstate": state,
            },
            sort_keys=True,
        ),
        flush=True,
    )


def link_ids(engine, ledger, ids):
    with engine.begin() as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        db.execute(text("SET LOCAL statement_timeout='1500ms'"))
        guard(db, ledger)
        result = tuple(
            db.execute(
                text(
                    "SELECT id FROM app.economic_relationships WHERE tenant_id=:tenant AND source_id=ANY(CAST(:ids AS uuid[])) AND target_id=ANY(CAST(:ids AS uuid[])) ORDER BY id LIMIT 7"
                ),
                {"tenant": ledger[3].tenant_id, "ids": list(ids)},
            ).scalars()
        )
        assert len(result) == 6
        return result


async def components(ledger, selected, ids, engine, scalar, attempt):
    """Run only after the reference transaction has committed or rolled back."""
    links = link_ids(engine, ledger, ids)
    failures = 0
    for index, identity in enumerate(links):
        started, state, count = time.perf_counter(), "00000", 0
        try:
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                value = await scalar(
                    context,
                    "SELECT app.economic_read(CAST(:workspaces AS uuid[]),:id)",
                    {"workspaces": list(selected.query.workspace_ids), "id": identity},
                )
                assert isinstance(value, dict)
                count = 1
        except Exception as error:
            state, failures = sqlstate(error), failures + 1
        emit("economic_read", attempt * 10 + index, 1, count, started, state)
    for index in range(4):
        batch = ids[index * 25 : (index + 1) * 25]
        assert len(batch) == 25
        started, state, count = time.perf_counter(), "00000", 0
        try:
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                value = await scalar(context, original.SQL, params(selected, ids, batch))
                assert isinstance(value, list) and len(value) == 25
                count = len(value)
        except Exception as error:
            state, failures = sqlstate(error), failures + 1
        emit("contribution_batch", attempt * 10 + index, 100, count, started, state)
    return failures


async def test_legacy_reference_timings_and_bounded_components(
    contribution_ledger, monkeypatch, migration_engine
):
    scalar_name = "reader_scalar" if hasattr(original.api, "reader_scalar") else "scalar"
    baseline_compare, baseline_scalar = original.compare, getattr(original.api, scalar_name)
    attempts = 0

    async def observed_compare(ledger, selected, ids, actual_patch, *, audit_engine=None):
        nonlocal attempts
        attempt, attempts = attempts, attempts + 1
        reference_calls = 0

        async def measured(context, statement, values):
            nonlocal reference_calls
            if statement != original.LEGACY:
                return await baseline_scalar(context, statement, values)
            reference_calls += 1
            started, state, count = time.perf_counter(), "00000", 0
            try:
                result = await baseline_scalar(context, statement, values)
                count = len(result)
                return result
            except Exception as error:
                state = sqlstate(error)
                raise
            finally:
                emit("legacy_reference", attempt, len(ids), count, started, state)

        with actual_patch.context() as patch:
            patch.setattr(original.api, scalar_name, measured)
            try:
                if audit_engine is None:
                    # Frozen R8's original helper still has exactly four args.
                    result = await baseline_compare(ledger, selected, ids, actual_patch)
                else:
                    result = await baseline_compare(
                        ledger, selected, ids, actual_patch, audit_engine=audit_engine
                    )
            except Exception:
                # Preserve the original failure even if a bounded diagnostic
                # component itself fails. No reference retry or case waiver.
                try:
                    await components(
                        ledger, selected, ids, migration_engine, baseline_scalar, attempt
                    )
                except Exception:
                    emit("component_setup", attempt, 100, 0, time.perf_counter(), "UNKNOWN")
                raise
        assert reference_calls == 1
        assert (
            await components(ledger, selected, ids, migration_engine, baseline_scalar, attempt) == 0
        )
        return result

    with monkeypatch.context() as patch:
        patch.setattr(original, "compare", observed_compare)
        await original.test_actual_full_window_batch_equivalence_preserves_cross_batch_graph_and_exact_revision(
            contribution_ledger, monkeypatch, migration_engine
        )
    assert attempts == 2
