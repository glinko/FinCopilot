"""Closed presentation catalogue, no formulas or user mode overrides."""

from uuid import uuid4

import pytest
from fincopilot_api.dashboard_presets import (
    DashboardNavigationChange,
    DashboardPreset,
    DashboardPresetChange,
)
from pydantic import ValidationError


def sample(template="overview"):
    return {
        "template": template,
        "density": "standard",
        "widgets": [
            {"key": "financial_metrics", "visible": True},
            {"key": "safe_to_spend", "visible": template != "review_focus"},
            {"key": "insights", "visible": template != "cash_focus"},
        ],
    }


@pytest.mark.parametrize("template", ["overview", "cash_focus", "review_focus", "custom"])
@pytest.mark.parametrize("density", ["standard", "compact"])
def test_valid(template, density):
    body = sample(template)
    body["density"] = density
    assert DashboardPreset.model_validate(body).model_dump() == body


@pytest.mark.parametrize(
    "patch",
    [
        {"template": "sql"},
        {"formula": "SUM(money)"},
        {"mode": "MODERN"},
        {"ai": True},
        {"density": "free"},
        {"widgets": []},
        {"widgets": sample()["widgets"][:1] * 3},
        {"widgets": sample("review_focus")["widgets"]},
        {"widgets": [{**w, "visible": False} for w in sample()["widgets"]], "template": "custom"},
        {"widgets": [{**w, "visible": 1} for w in sample()["widgets"]]},
        {"widgets": [{**w, "url": "https://example.invalid"} for w in sample()["widgets"]]},
    ],
)
def test_unknown_or_incompatible_fields(patch):
    with pytest.raises(ValidationError):
        DashboardPreset.model_validate({**sample(), **patch})


@pytest.mark.parametrize(
    "patch",
    [
        {"action": "restore", "restore_revision": 1},
        {"action": "publish"},
        {"draft_revision": True},
        {"proof": "short"},
        {"action": "execute"},
        {"request_id": "invalid"},
    ],
)
def test_command_contract(patch):
    body = {
        "expected_revision": 1,
        "draft_revision": 1,
        "proof": "a" * 64,
        "action": "save",
        "request_id": uuid4(),
        "preset": sample(),
    }
    with pytest.raises(ValidationError):
        DashboardPresetChange.model_validate({**body, **patch})


@pytest.mark.parametrize(
    "patch",
    [
        {"schema_version": True},
        {"schema_version": 2},
        {"expanded": ["statistics_analyst"] * 2},
        {"expanded": ["operator"]},
        {"active_tool": "raw_export"},
    ],
)
def test_navigation_contract(patch):
    body = {
        "expected_revision": 0,
        "proof": "b" * 64,
        "request_id": uuid4(),
        "schema_version": 1,
        "expanded": [],
        "active_tool": None,
    }
    with pytest.raises(ValidationError):
        DashboardNavigationChange.model_validate({**body, **patch})
