import pytest
from fincopilot_api.settings import Settings


@pytest.fixture
def settings():
    return Settings(
        app_env="development", data_mode="synthetic", instance_id="a" * 32,
        database_url="postgresql+psycopg://fincopilot_app:" + "a" * 64 + "@127.0.0.1:5432/fincopilot_demo",
        redis_url="redis://:" + "b" * 64 + "@127.0.0.1:6379/0",
        oidc_client_secret="c" * 64, session_encryption_key="d" * 64,
    )
