from unittest.mock import Mock
from uuid import uuid4

import pytest
from fincopilot_api.identity import Principal
from fincopilot_api.tenancy import (
    BrandSettings,
    TenantAccessDenied,
    TenantConfiguration,
    verified_tenant_transaction,
)
from pydantic import ValidationError


def configuration(**changes):
    value = {"tenant_id": uuid4(), "tenant_version": 1, "membership_version": 1,
        "settings_version": 1, "brand": {"display_name": "Synthetic brand", "logo_asset": "orbit",
        "accent_color": "#245cbd", "canvas_color": "#f6f8fb", "text_color": "#16283f"},
        "features": {"workspace_management": True}}
    return {**value, **changes}


@pytest.mark.parametrize("changes", [
    {"logo_asset": "https://external.example.invalid/logo.svg"},
    {"logo_asset": "javascript:alert(1)"}, {"display_name": "<script>bad</script>"},
    {"display_name": "\u200b"}, {"display_name": "\nbrand"}, {"display_name": " "},
    {"accent_color": "red; background:url(https://external.example.invalid)"},
    {"canvas_color": "#fff"}, {"text_color": "rgb(1,2,3)"}, {"issuer": "https://evil.invalid"},
])
def test_brand_rejects_executable_remote_or_unbounded_configuration(changes):
    with pytest.raises(ValidationError):
        BrandSettings.model_validate({**configuration()["brand"], **changes})


@pytest.mark.parametrize("features", [{"lending": True}, {"ai": True}, {"bank_connections": True},
    {"workspace_management": 1}, {"workspace_management": "true"}, {"workspace_management": None}])
def test_features_cannot_release_unknown_modules_or_coerce_permissions(features):
    with pytest.raises(ValidationError):
        TenantConfiguration.model_validate(configuration(features=features))


@pytest.mark.parametrize("features", [{}, {"workspace_management": True}, {"workspace_management": False}])
def test_only_known_boolean_feature_metadata_is_valid(features):
    result = TenantConfiguration.model_validate(configuration(features=features))
    assert result.features == features


@pytest.mark.parametrize("tenant", [None, "unverified-selector"])
async def test_missing_or_untyped_selection_never_opens_a_transaction(tenant):
    factory = Mock()
    with pytest.raises(TenantAccessDenied):
        async with verified_tenant_transaction(factory, Principal(id=uuid4(), email=None), tenant):
            pytest.fail("Unverified context was yielded")
    factory.assert_not_called()
