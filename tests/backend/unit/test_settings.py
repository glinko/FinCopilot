import os
import subprocess
import sys

import pytest
from fincopilot_api.settings import Settings
from pydantic import ValidationError


@pytest.mark.parametrize("replacement", [
    {"app_env": "production"}, {"data_mode": "live"},
    {"database_url": "postgresql+psycopg://fincopilot_migrator:" + "a" * 64 + "@localhost:5432/fincopilot_demo"},
    {"database_url": "postgresql+psycopg://fincopilot_app:" + "a" * 64 + "@bank.example.invalid:5432/production"},
    {"cors_origins": ("*",)}, {"cors_origins": ("https://external.example.invalid",)},
    {"redis_url": "redis://localhost:6379/0"},
])
def test_unsafe_configuration_rejected(settings, replacement):
    with pytest.raises(ValidationError):
        Settings(**{**settings.model_dump(), **replacement})


@pytest.mark.parametrize("invalid_url", [False, True])
def test_missing_or_invalid_startup_configuration_has_no_secret_output(invalid_url):
    secret = "private-configuration-must-never-be-printed"
    environment = {k: v for k, v in os.environ.items() if not k.startswith("FINCOPILOT_")}
    if invalid_url:
        environment.update({
            "FINCOPILOT_APP_ENV": "development", "FINCOPILOT_DATA_MODE": "synthetic",
            "FINCOPILOT_INSTANCE_ID": "a" * 32,
            "FINCOPILOT_DATABASE_URL": "postgresql://admin:" + secret + "@production.invalid/db",
        })
    result = subprocess.run([sys.executable, "-m", "fincopilot_api.cli", "serve"],
                            capture_output=True, text=True, env=environment, timeout=10)
    assert result.returncode == 2
    assert "configuration invalid" in result.stderr
    assert secret not in result.stdout + result.stderr
    assert "Traceback" not in result.stdout + result.stderr
    assert "production.invalid" not in result.stdout + result.stderr
