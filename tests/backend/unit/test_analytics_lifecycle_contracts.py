"""Date-only selections and explicit, bounded protected analytics commands."""

from datetime import date, datetime, timezone
from uuid import UUID

import pytest
from fincopilot_api.analytics_lifecycle_contracts import (
    InsightResponse,
    PlanningCalendarResponse,
    RecurringSeriesResponse,
)
from fincopilot_api.analytics_lifecycle_routes import ExplicitRequest, InsightRefresh, PageRequest
from fincopilot_api.analytics_scope import AnalyticsQuery
from pydantic import ValidationError


def query(**changes):
    return {
        "view": "personal",
        "workspace_ids": [str(UUID(int=1))],
        "start": "2026-11-01",
        "end_exclusive": "2026-12-01",
        **changes,
    }


@pytest.mark.parametrize(
    "start",
    [
        1793491200,
        1793491200.0,
        "2026-11-01T00:00:00Z",
        datetime(2026, 11, 1, tzinfo=timezone.utc),
        True,
    ],
)
def test_analytics_dates_are_calendar_dates_not_instants_or_epoch_coercions(start):
    with pytest.raises(ValidationError):
        AnalyticsQuery.model_validate(query(start=start))
    assert AnalyticsQuery.model_validate(query(start=date(2026, 11, 1))).start == date(2026, 11, 1)


@pytest.mark.parametrize(
    "changes",
    [
        {},
        {"confirmed": False},
        {"confirmed": 1},
        {"confirmed": "true"},
        {"confirmed": True, "policy": "forged"},
    ],
)
def test_durable_refresh_requires_explicit_true_without_authority_override(changes):
    with pytest.raises(ValidationError):
        ExplicitRequest.model_validate({"query": query(), **changes})
    assert ExplicitRequest.model_validate({"query": query(), "confirmed": True}).confirmed


@pytest.mark.parametrize("limit", [0, 26, True, "25", 25.0])
def test_lifecycle_pages_require_bounded_integer_limits(limit):
    with pytest.raises(ValidationError):
        PageRequest.model_validate({"query": query(), "limit": limit})


@pytest.mark.parametrize(
    "changes",
    [
        {"previous_start": "2026-10-01"},
        {"previous_start": "2026-11-01", "previous_end_exclusive": "2026-12-01"},
        {
            "previous_start": "2026-10-01",
            "previous_end_exclusive": "2026-10-02",
            "comparison_mode": "equal_elapsed",
        },
    ],
)
def test_insight_comparisons_cannot_assert_overlapping_or_inconsistent_windows(changes):
    with pytest.raises(ValidationError):
        InsightRefresh.model_validate({"query": query(), "confirmed": True, **changes})


def test_lifecycle_nested_financial_payloads_have_explicit_closed_shapes():
    for model in (PlanningCalendarResponse, RecurringSeriesResponse, InsightResponse):
        schema = model.model_json_schema()
        assert schema["additionalProperties"] is False
        for shape in schema["$defs"].values():
            if shape.get("type") == "object":
                # Insight facts are a bounded producer's string template mapping;
                # every record/object shape is otherwise closed.
                assert shape.get("additionalProperties") is False
    assert InsightResponse.model_fields["content"].annotation is not dict


def test_insight_refresh_allows_absent_comparison_without_inventing_dates():
    value = InsightRefresh.model_validate(
        {
            "query": query(),
            "confirmed": True,
            "previous_start": None,
            "previous_end_exclusive": None,
        }
    )
    assert value.periods() is None
