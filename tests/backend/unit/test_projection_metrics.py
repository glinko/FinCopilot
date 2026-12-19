from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fincopilot_api import insight_rules
from fincopilot_api.telemetry.events import span
from fincopilot_api.telemetry.metrics import Telemetry


@pytest.mark.asyncio
async def test_projection_age_requires_verified_capture_and_current_clock(monkeypatch):
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    marker = str(uuid4())
    proof = SimpleNamespace(
        metric_id=marker, status="partial", missing_requirements=("history",), currency="USD"
    )

    async def contributions(*args):
        return SimpleNamespace(items=(), truncated=False)

    async def readiness(*args):
        return [proof], None

    monkeypatch.setattr(insight_rules.economic_contributions, "contributions", contributions)
    monkeypatch.setattr(insight_rules.income_cashflow, "_readiness", readiness)
    telemetry = Telemetry("api")
    with span(telemetry, uuid4()):
        for age, expected in [(30, "active"), (-1, "invalidated"), (60, "invalidated")]:
            view = insight_rules.InsightView.model_construct(
                rule_id="data_quality_issue",
                effective_state="active",
                content={
                    "evaluated_at": (now - timedelta(seconds=age)).isoformat(),
                    "facts": {
                        "metric_id": marker,
                        "status": "partial" if age != 60 else "ready",
                        "reasons": "history",
                        "currency": "USD",
                    },
                },
            )
            result = await insight_rules._deliver(None, None, view, now, None)
            assert result.effective_state == expected
    metric = "fincopilot_analytics_projection_age_seconds"
    assert telemetry.registry.get_sample_value(metric + "_count") == 1
    assert telemetry.registry.get_sample_value(metric + "_sum") == 30
    assert marker.encode() not in telemetry.render()
