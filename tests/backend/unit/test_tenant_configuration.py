"""P2-49 closed, version-bound commands. No user or provider rights."""

from uuid import uuid4

import pytest
from fincopilot_api.tenant_configuration_routes import ConfigurationChange
from pydantic import ValidationError


def command(**overrides):
    return {
        "request_id": uuid4(),
        "proof": "a" * 64,
        "expected_revision": 0,
        "tenant_revision": 1,
        "draft_revision": 0,
        "action": "save",
        "reason": "policy",
        "snapshot": {
            "brand": {
                "display_name": "Harbor",
                "accent_color": "#245cbd",
                "canvas_color": "#f6f8fb",
                "text_color": "#16283f",
                "allowed_methods": ["username_password"],
            },
            "capabilities": {"customer_registration": True, "dashboard_analytics": True},
        },
        **overrides,
    }


@pytest.mark.parametrize(
    "section,extra",
    [
        ("brand", {"display_name": "x" * 101}),
        ("brand", {"display_name": "unsafe\u202e"}),
        ("brand", {"logo_asset": "https://not-allowed.invalid/"}),
        ("brand", {"logo_revision": True}),
        ("brand", {"privacy_path": "javascript:alert(1)"}),
        ("brand", {"allowed_methods": ["phone"]}),
        ("brand", {"allowed_methods": ["username_password", "google"]}),
        ("brand", {"canvas_color": "#16283f"}),
        ("brand", {"font": "<style>"}),
        ("capabilities", {"customer_registration": False}),
        ("capabilities", {"dashboard_analytics": 1}),
        ("capabilities", {"provider": True}),
        ("capabilities", {"paid": True}),
        ("capabilities", {"ai": True}),
        ("capabilities", {"mode": "CLASSIC"}),
        ("capabilities", {"issuer": "https://example.invalid"}),
        ("capabilities", {"mock": False}),
    ],
)
def test_closed_catalog_and_asset_fields(section, extra):
    body = command()
    body["snapshot"][section].update(extra)
    with pytest.raises(ValidationError):
        ConfigurationChange.model_validate(body)


@pytest.mark.parametrize(
    "changes",
    [
        {"action": "restore", "snapshot": None, "restore_revision": 1, "reason": "policy"},
        {"action": "restore", "snapshot": None, "reason": "recovery"},
        {"action": "publish"},
        {"action": "save", "restore_revision": 1},
        {"action": "preview", "snapshot": None},
        {"action": "save", "terms": {"version": 1}},
        {"proof": "missing"},
        {"draft_revision": True},
    ],
)
def test_rejects_ambiguous_changes(changes):
    with pytest.raises(ValidationError):
        ConfigurationChange.model_validate(command(**changes))


@pytest.mark.parametrize("mode", ["closed", "invite_only", "approval_required", "open_customer"])
def test_enrollment_mode_is_an_approved_template(mode):
    body = command()
    body["snapshot"]["brand"]["enrollment_mode"] = mode
    obj = ConfigurationChange.model_validate(body)
    assert obj.snapshot.brand.enrollment_mode == mode
