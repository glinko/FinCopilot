"""Exact test-budget arithmetic and owned-only configuration negatives."""

import importlib.util
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "p125_capacity_budget_unit",
    Path(__file__).resolve().parents[1] / "integration/p125_capacity_budget.py",
)
BUDGET = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUDGET)


def measured(**changes):
    return {
        "baseline_database_bytes": 10000,
        "database_bytes": 20000,
        "projected_relation_growth_bytes": 12345,
        "conservative_planning_bytes": 10_000_000_000,
        **changes,
    }


def test_default_floor_is_the_unchanged_conservative_measurement():
    assert BUDGET.minimum_volume_bytes(measured(), "conservative") == 10_000_000_000
    with pytest.raises(ValueError):
        BUDGET.minimum_volume_bytes({}, "conservative")
    with pytest.raises(ValueError):
        BUDGET.minimum_volume_bytes(measured(), "unknown")


def test_checkpoint_model_uses_exact_ceil_and_explicit_reserve():
    expected = 10000 + 12345 + 1235 + 192 * 1024 * 1024
    assert BUDGET.minimum_volume_bytes(measured(), "checkpoint-bounded") == expected
    assert (BUDGET.REFERENCE_PAGE_ROWS, BUDGET.SETUP_BATCH_ROWS) == (50, 10)
    with pytest.raises(ValueError):
        BUDGET.minimum_volume_bytes(measured(database_bytes=300_000_000), "checkpoint-bounded")


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param({"projected_relation_growth_bytes": 0}, id="zero-projected"),
        pytest.param({"database_bytes": True}, id="boolean-database"),
        pytest.param({"baseline_database_bytes": -1}, id="negative-baseline"),
        pytest.param({"conservative_planning_bytes": 22344}, id="under-data-floor"),
        pytest.param({"projected_relation_growth_bytes": 12345.0}, id="float-projected"),
    ],
)
def test_missing_noninteger_and_below_data_models_are_rejected(changes):
    with pytest.raises(ValueError):
        BUDGET.minimum_volume_bytes(measured(**changes), "checkpoint-bounded")


@pytest.mark.parametrize(
    "profile",
    [
        pytest.param("capacity", id="capacity"),
        pytest.param("profile", id="profile"),
        pytest.param("connections", id="connections"),
        pytest.param("webhooks", id="webhooks"),
        pytest.param("api", id="api"),
    ],
)
def test_checkpoint_configuration_is_explicit_and_aggregate_only(profile):
    assert BUDGET.expected_postgres_settings("checkpoint-bounded") == {
        "fsync": "on",
        "full_page_writes": "on",
        "shared_buffers": "32MB",
        "max_connections": "20",
        "max_wal_size": "64MB",
        "min_wal_size": "32MB",
        "archive_mode": "off",
        "replication_slots": 0,
    }
    command = BUDGET.owned_postgres_command("aggregate", "checkpoint-bounded")
    assert "max_wal_size=64MB" in command
    assert "min_wal_size=32MB" in command
    assert "fsync=on" in command
    assert "full_page_writes=on" in command
    assert not any("statement_timeout" in part for part in command)
    assert BUDGET.owned_postgres_command("capacity", "conservative") is None
    assert BUDGET.owned_postgres_command("profile", "conservative") is None
    with pytest.raises(ValueError):
        BUDGET.owned_postgres_command(profile, "checkpoint-bounded")
