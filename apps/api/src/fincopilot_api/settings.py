"""Validated development boundaries; dotenv and secrets never enter diagnostics."""

import re
from pathlib import Path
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
    app_env: Literal["development", "review"]
    data_mode: Literal["synthetic"]
    instance_id: str = Field(pattern=r"^[a-f0-9]{32}$")


def validate_database_url(
    value: SecretStr, identity: str, environment: str = "development"
) -> SecretStr:
    try:
        url = make_url(value.get_secret_value())
        if not (
            url.drivername == "postgresql+psycopg"
            and url.username == identity
            and url.password
            and re.fullmatch(r"[a-f0-9]{64}", url.password)
            and url.host in {"postgres", "127.0.0.1", "localhost"}
            and url.port == 5432
            and url.database
            == ("fincopilot_review" if environment == "review" else "fincopilot_demo")
            and not url.query
        ):
            raise ValueError
    except Exception:
        raise ValueError("Unsafe development database configuration") from None
    return value


class Settings(EnvironmentSettings):
    privacy_control_file: Path | None = None
    webhook_config_file: Path | None = None
    sandbox_connector_file: Path | None = None
    customer_enrollment_control_file: Path | None = None
    sandbox_credential_revocation: bool = False
    sandbox_phone: bool = False
    sandbox_social: bool = False
    database_url: SecretStr
    redis_url: SecretStr
    oidc_client_secret: SecretStr
    session_encryption_key: SecretStr
    app_origin: Literal[
        "http://localhost:13000", "https://localhost:13000", "https://fincopilot.rootnode.cv"
    ] = "http://localhost:13000"
    oidc_issuer: Literal[
        "http://localhost:18080/realms/fincopilot-dev",
        "https://fincopilot.rootnode.cv/identity/realms/fincopilot-review",
    ] = "http://localhost:18080/realms/fincopilot-dev"
    cors_origins: tuple[str, ...] = ("http://localhost:13000",)
    readiness_timeout: float = Field(default=2.0, ge=0.5, le=5.0)

    portal_root: Path | None = None
    portal_storage: Path | None = None
    portal_scanner_socket: Path | None = None
    portal_file_limit: int = Field(default=20_000_000, ge=1, le=20_000_000)
    portal_user_quota: int = Field(default=100_000_000, ge=1, le=500_000_000)
    portal_project_quota: int = Field(default=500_000_000, ge=1, le=1_000_000_000)

    @property
    def internal_issuer(self) -> str:
        return (
            "http://keycloak:8080/identity/realms/fincopilot-review"
            if self.app_env == "review"
            else "http://keycloak:8080/realms/fincopilot-dev"
        )

    @property
    def project_guard(self) -> str:
        return "fincopilot-review" if self.app_env == "review" else "fincopilot-dev"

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
        if (
            self.oidc_client_secret.get_secret_value()
            == self.session_encryption_key.get_secret_value()
        ):
            raise ValueError("Session and client secrets must differ")
        return self

    @field_validator("redis_url")
    @classmethod
    def redis_is_private(cls, value: SecretStr) -> SecretStr:
        try:
            url = urlsplit(value.get_secret_value())
            if not (
                url.scheme == "redis"
                and url.hostname in {"redis", "127.0.0.1", "localhost"}
                and url.port == 6379
                and url.username in {None, ""}
                and url.password
                and re.fullmatch(r"[a-f0-9]{64}", url.password)
                and url.path == "/0"
                and not url.query
                and not url.fragment
            ):
                raise ValueError
        except Exception:
            raise ValueError("Unsafe development cache configuration") from None
        return value

    @model_validator(mode="after")
    def profile_boundaries(self) -> Self:
        validate_database_url(self.database_url, "fincopilot_app", self.app_env)
        if self.sandbox_social and (
            self.app_env != "development"
            or self.data_mode != "synthetic"
            or self.sandbox_phone
            or not self.sandbox_credential_revocation
        ):
            raise ValueError("Social verification requires a separate owned revocation fixture")
        if self.sandbox_phone and (
            self.app_env != "development"
            or self.data_mode != "synthetic"
            or not self.sandbox_credential_revocation
        ):
            raise ValueError("Phone verification requires an owned synthetic revocation fixture")
        if self.sandbox_credential_revocation and self.app_env != "development":
            raise ValueError("Credential revocation candidate requires an owned local fixture")
        if self.app_env == "review":
            if (
                self.app_origin != "https://fincopilot.rootnode.cv"
                or self.oidc_issuer
                != "https://fincopilot.rootnode.cv/identity/realms/fincopilot-review"
                or self.cors_origins != (self.app_origin,)
            ):
                raise ValueError("Review requires the canonical HTTPS origin and review realm")
        elif (
            self.app_origin not in {"http://localhost:13000", "https://localhost:13000"}
            or self.oidc_issuer != "http://localhost:18080/realms/fincopilot-dev"
            or self.cors_origins != ("http://localhost:13000",)
        ):
            raise ValueError("Development requires the original local identity profile")
        for value in [self.portal_root, self.portal_storage, self.portal_scanner_socket]:
            if value is not None and (not value.is_absolute() or ".." in value.parts):
                raise ValueError("Portal paths must be explicit absolute operator paths")
        if self.portal_user_quota > self.portal_project_quota:
            raise ValueError("User quota exceeds project quota")
        return self


class MigrationSettings(EnvironmentSettings):
    migration_database_url: SecretStr

    @model_validator(mode="after")
    def migration_identity(self) -> Self:
        validate_database_url(self.migration_database_url, "fincopilot_migrator", self.app_env)
        return self


def load_settings() -> Settings:
    try:
        return Settings()  # type: ignore[call-arg]
    except ValidationError:
        raise ConfigurationError(
            "Backend configuration invalid; required development settings missing or unsafe."
        ) from None


def load_migration_settings() -> MigrationSettings:
    try:
        return MigrationSettings()  # type: ignore[call-arg]
    except ValidationError:
        raise ConfigurationError(
            "Migration configuration invalid; development target or role is unsafe."
        ) from None
