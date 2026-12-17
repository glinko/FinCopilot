"""Private brand command input never carries configuration or feature controls."""

import pytest
from fincopilot_api.organization_settings import OrganizationSettingsChange
from pydantic import ValidationError

BASE = {
    "expected_version": 1,
    "proof": "a" * 64,
    "display_name": "North & South",
    "logo_asset": "orbit",
}


@pytest.mark.parametrize(
    "invalid",
    [
        {"display_name": name}
        for name in (
            "",
            "   ",
            " Cloud",
            "Cloud  ",
            "x" * 101,
            "X\u202eZ",
            "A\nB",
            "<b>North</b>",
            "example.org",
            "https://example.invalid",
            "red{color:blue}",
            "javascript:alert(1)",
            "name@example.org",
            "----",
        )
    ]
    + [
        {"logo_asset": "https://example.invalid/icon"},
        {"issuer": "other"},
        {"features": {}},
        {"actor_id": "other"},
        {"expected_version": True},
        {"expected_version": 0},
        {"proof": "bad"},
        {"accent_color": "#ffffff"},
    ],
)
def test_unknown_or_unsafe_change_rejected(invalid):
    with pytest.raises(ValidationError):
        OrganizationSettingsChange.model_validate({**BASE, **invalid})


@pytest.mark.parametrize("name", ["North & South", "Company, Inc.", "Smith’s (US)", "Studio 1"])
def test_private_display_name_and_logo_can_be_changed(name):
    value = OrganizationSettingsChange.model_validate(
        {**BASE, "display_name": name, "logo_asset": None}
    )
    assert value.display_name == name
    assert value.model_dump()["logo_asset"] is None
