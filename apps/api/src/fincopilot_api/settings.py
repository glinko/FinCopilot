"""Validated development boundaries; dotenv and secrets never enter diagnostics."""
import re
from typing import Literal, Self
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url


class ConfigurationError(Exception):
    pass


class EnvironmentSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="FINCOPILOT_", env_file=None, extra="ignore", hide_input_in_errors=True
    )
    app_env: Literal["development"]
    data_mode: Literal["synthetic"]
    instance_id: str = Field(pattern=r"^[a-f0-9]{32}$")


def validate_database_url(value: SecretStr, identity: str) -> SecretStr:
    try:
        url = make_url(value.get_secret_value())
        if not (
            url.drivername == "postgresql+psycopg"
            and url.username == identity
            and url.password and re.fullmatch(r"[a-f0-9]{64}", url.password)
            and url.host in {"postgres", "127.0.0.1", "localhost"}
            and url.port == 5432
            and url.database == "fincopilot_demo"
            and not url.query
        ):
            raise ValueError
    except Exception:
        raise ValueError("Unsafe development database configuration") from None
    return value


class Settings(EnvironmentSettings):
    database_url: SecretStr
    redis_url: SecretStr
    oidc_client_secret: SecretStr
    session_encryption_key: SecretStr
    app_origin: Literal["http://localhost:13000", "https://localhost:13000"] = "http://localhost:13000"
    oidc_issuer: Literal["http://localhost:18080/realms/fincopilot-dev"] = "http://localhost:18080/realms/fincopilot-dev"
    cors_origins: tuple[str, ...] = ("http://localhost:13000",)
    readiness_timeout: float = Field(default=2.0, ge=0.5, le=5.0)

    @property
    def secure_cookies(self) -> bool:
        return self.app_origin.startswith("https://")

    @field_validator("oidc_client_secret", "session_encryption_key")
    @classmethod
    def generated_identity_secret(cls, value: SecretStr) -> SecretStr:
        if not re.fullmatch(r"[a-f0-9]{64}", value.get_secret_value()):
            raise ValueError("Identity secret must be independently generated")
        return value

    @model_validator(mode="after")
    def distinct_identity_keys(self) -> Self:
        if self.oidc_client_secret.get_secret_value() == self.session_encryption_key.get_secret_value():
            raise ValueError("Session and client secrets must differ")
        return self

    @field_validator("database_url")
    @classmethod
    def database_is_runtime(cls, value: SecretStr) -> SecretStr:
        return validate_database_url(value, "fincopilot_app")

    @field_validator("redis_url")
    @classmethod
    def redis_is_private(cls, value: SecretStr) -> SecretStr:
        try:
            url = urlsplit(value.get_secret_value())
            if not (
                url.scheme == "redis" and url.hostname in {"redis", "127.0.0.1", "localhost"}
                and url.port == 6379 and url.username in {None, ""}
                and url.password and re.fullmatch(r"[a-f0-9]{64}", url.password)
                and url.path == "/0" and not url.query and not url.fragment
            ):
                raise ValueError
        except Exception:
            raise ValueError("Unsafe development cache configuration") from None
        return value

    @field_validator("cors_origins")
    @classmethod
    def cors_is_explicit(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if value != ("http://localhost:13000",):
            raise ValueError("Only the current local development frontend origin is supported")
        return value


class MigrationSettings(EnvironmentSettings):
    migration_database_url: SecretStr

    @model_validator(mode="after")
    def migration_identity(self) -> Self:
        validate_database_url(self.migration_database_url, "fincopilot_migrator")
        return self


def load_settings() -> Settings:
    try:
        return Settings()  # type: ignore[call-arg]
    except ValidationError:
        raise ConfigurationError("Backend configuration invalid; required development settings missing or unsafe.") from None


def load_migration_settings() -> MigrationSettings:
    try:
        return MigrationSettings()  # type: ignore[call-arg]
    except ValidationError:
        raise ConfigurationError("Migration configuration invalid; development target or role is unsafe.") from None
