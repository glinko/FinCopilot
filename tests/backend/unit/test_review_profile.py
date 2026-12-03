import pytest
from fincopilot_api.settings import MigrationSettings, Settings
from pydantic import ValidationError


def review_values(settings):
    return {**settings.model_dump(), "app_env": "review",
            "app_origin": "https://fincopilot.rootnode.cv",
            "oidc_issuer": "https://fincopilot.rootnode.cv/identity/realms/fincopilot-review",
            "cors_origins": ("https://fincopilot.rootnode.cv",),
            "database_url": settings.database_url.get_secret_value().replace("fincopilot_demo", "fincopilot_review")}


def test_review_profile_is_explicit_and_secure(settings):
    result = Settings(**review_values(settings))
    assert result.secure_cookies and result.project_guard == "fincopilot-review"
    assert result.internal_issuer == "http://keycloak:8080/identity/realms/fincopilot-review"
    assert settings.internal_issuer.endswith("/realms/fincopilot-dev")


@pytest.mark.parametrize("replacement", [
    {"app_origin": "http://localhost:13000"},
    {"cors_origins": ("*",)}, {"oidc_issuer": "http://localhost:18080/realms/fincopilot-dev"},
    {"app_env": "production"}, {"portal_storage": "relative"},
    {"portal_file_limit": 20_000_001}, {"portal_user_quota": 600_000_000},
])
def test_review_never_relaxes_development_guards(settings, replacement):
    with pytest.raises(ValidationError):
        Settings(**{**review_values(settings), **replacement})


def test_review_cannot_point_at_development_database(settings):
    values = review_values(settings)
    values["database_url"] = settings.database_url
    with pytest.raises(ValidationError):
        Settings(**values)
    with pytest.raises(ValidationError):
        MigrationSettings(app_env="review", data_mode="synthetic", instance_id="a"*32,
            migration_database_url="postgresql+psycopg://fincopilot_migrator:"+"a"*64+"@postgres:5432/fincopilot_demo")
