"""Process-local operations allowlist and freshness behavior."""

import math
from unittest.mock import Mock

import pytest
from fincopilot_api.operations_routes import project_technical
from fincopilot_api.telemetry.metrics import Telemetry


@pytest.mark.parametrize(
    "time,level,expected",
    [
        (40, 0, "unavailable"),
        (40, 1, "ready"),
        (39, 1, "stale"),
        (10, 0, "stale"),
        (0, 1, "unknown"),
        (101, 1, "unknown"),
        (100, -1, "unknown"),
        (math.nan, 1, "unknown"),
        (100, 2, "unknown"),
        (100, math.inf, "unknown"),
    ],
)
def test_status_freshness(time, level, expected):
    data = Telemetry("api")
    data.checked.labels("api", "database").set(time)
    data.dependencies.labels("api", "database").set(level)
    assert project_technical(data, 100).database == expected


def test_no_raw_identifiers_or_cross_process_health():
    data = Telemetry("api")
    bad = "tenant@example.invalid SQL synthetic secret"
    data.dependencies.labels("api", bad).set(1)
    data.checked.labels("api", bad).set(99)
    data.budget_denials.labels(bad).inc()
    data.dependencies.labels("worker", "database").set(1)
    data.checked.labels("worker", "database").set(99)
    unknown = project_technical(data, 100)
    assert set(unknown.model_dump().values()) == {"api", "development", "unknown"}
    data.budget_denied("synthetic_read")
    assert project_technical(data, 100).process_budget_denials == "observed"
    assert bad not in project_technical(data, 100).model_dump_json()


def test_failed_collector_never_returns_exception_text(monkeypatch):
    data = Telemetry("api")
    for gauge in (data.dependencies, data.checked, data.budget_denials):
        monkeypatch.setattr(
            gauge, "collect", Mock(side_effect=ValueError("hidden technical fault"))
        )
    assert set(project_technical(data, 100).model_dump().values()) == {
        "api",
        "development",
        "unknown",
    }
