"""Output minimization and denominator safety before serialization."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fincopilot_api.tenant_statistics_routes import TenantMetrics, TenantStatistics
from pydantic import ValidationError


def complete():
    fields = dict.fromkeys(TenantMetrics.model_fields, 0)
    fields.update(
        clients=20, previous_clients=10, new_clients=10, accounts=20, personal=10, unknown_usage=10
    )
    return {
        "tenant_id": uuid4(),
        "definition": "synthetic-v1",
        "source": "mock",
        "state": "ready",
        "as_of": datetime.now(UTC),
        "metrics": fields,
    }


@pytest.mark.parametrize("state", ["suppressed", "unknown", "stale", "partial", "unavailable"])
def test_hidden_projection_cannot_contain_browser_values(state):
    data = complete()
    data["state"] = state
    if state == "unavailable":
        data["as_of"] = None
    with pytest.raises(ValidationError):
        TenantStatistics.model_validate(data)
    data["metrics"] = None
    assert TenantStatistics.model_validate(data).model_dump()["metrics"] is None


@pytest.mark.parametrize(
    "change",
    [
        {"personal": 9},
        {"personal": True},
        {"active_7d": 10},
        {"fresh": 10},
        {"accounts": 30},
        {"departed_clients": 10},
        {"success": 20, "error": 10},
        {"onboarded": 30},
        {"source_id": str(uuid4())},
    ],
)
def test_inconsistent_or_sensitive_output_is_not_released(change):
    data = complete()
    assert TenantStatistics.model_validate(data).state == "ready"
    data["metrics"].update(change)
    with pytest.raises(ValidationError):
        TenantStatistics.model_validate(data)
