"""Explicit protected Sandbox reader registry; never loaded by the default API."""

import json
import os
import re
import stat
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import UUID

from pydantic import ConfigDict, Field, SecretStr, ValidationError, field_validator, model_validator

from fincopilot_api.balance_sync import BalanceReader, BalanceScope
from fincopilot_api.enrichment import EnrichmentReader, EnrichmentScope
from fincopilot_api.initial_sync import BankReader, CursorVault, SyncClaim
from fincopilot_api.providers.profile_client import QuilttProfileClient
from fincopilot_api.providers.quiltt import (
    DataModel,
    QuilttClient,
    QuilttConfig,
    ServerProfile,
    unique_object,
)
from fincopilot_api.providers.sync_pages import (
    QuilttBalanceReader,
    QuilttBankReader,
    QuilttEnrichmentReader,
)
from fincopilot_api.worker.store import TerminalFailure


class SyncSource(DataModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    tenant_id: UUID
    binding_id: UUID
    environment_id: str = Field(pattern=r"^env_[A-Za-z0-9]{1,100}$")
    provider: QuilttConfig

    @model_validator(mode="after")
    def checked(self) -> "SyncSource":
        self.provider.require_reviewed_scope(self.tenant_id, self.environment_id)
        return self

    def require_reviewed_scope(self, configuration_id: UUID | None) -> None:
        # Recheck even when an internal caller used Pydantic's unchecked model_copy.
        try:
            if self.provider.reviewed_sandbox and configuration_id is None:
                raise ValueError
            self.provider.require_reviewed_scope(
                self.tenant_id, self.environment_id, configuration_id=configuration_id
            )
        except ValueError:
            raise TerminalFailure("reader_configuration_denied") from None


class SyncRuntime(DataModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    cursor_key: SecretStr = Field(repr=False)
    sources: tuple[SyncSource, ...] = Field(min_length=1, max_length=16)

    @field_validator("cursor_key")
    @classmethod
    def key(cls, value: SecretStr) -> SecretStr:
        if re.fullmatch(r"[a-f0-9]{64}", value.get_secret_value()) is None:
            raise ValueError("Invalid cursor key")
        return value

    @model_validator(mode="after")
    def unique_sources(self) -> "SyncRuntime":
        if len({(s.tenant_id, s.binding_id) for s in self.sources}) != len(self.sources):
            raise ValueError("Duplicate sync source")
        return self

    def vault(self) -> CursorVault:
        return CursorVault(bytes.fromhex(self.cursor_key.get_secret_value()))

    @asynccontextmanager
    async def enrichment_reader(self, scope: EnrichmentScope) -> AsyncIterator[EnrichmentReader]:
        source = next(
            (
                s
                for s in self.sources
                if (s.tenant_id, s.binding_id) == (scope.tenant, scope.binding)
            ),
            None,
        )
        if (
            source is None
            or (scope.adapter, scope.environment) != ("quiltt", "sandbox")
            or source.provider.reference != scope.configuration_ref
            or source.provider.expected_connectivity_origin.lower() != scope.connectivity_origin
        ):
            raise TerminalFailure("reader_configuration_denied")
        source.require_reviewed_scope(scope.configuration_id)
        profiles = QuilttProfileClient(source.provider, source.environment_id)
        client = QuilttClient(source.provider)
        try:
            await profiles.verify_environment()
            yield QuilttEnrichmentReader(
                client,
                ServerProfile(
                    configuration_ref=scope.configuration_ref, profile_id=scope.profile_id
                ),
            )
        finally:
            await client.aclose()
            await profiles.aclose()

    @asynccontextmanager
    async def balance_reader(self, scope: BalanceScope) -> AsyncIterator[BalanceReader]:
        source = next(
            (
                s
                for s in self.sources
                if (s.tenant_id, s.binding_id) == (scope.tenant, scope.binding)
            ),
            None,
        )
        if (
            source is None
            or (scope.adapter, scope.environment) != ("quiltt", "sandbox")
            or source.provider.reference != scope.configuration_ref
            or source.provider.expected_connectivity_origin.lower() != scope.connectivity_origin
        ):
            raise TerminalFailure("reader_configuration_denied")
        source.require_reviewed_scope(scope.configuration_id)
        profiles = QuilttProfileClient(source.provider, source.environment_id)
        client = QuilttClient(source.provider)
        try:
            await profiles.verify_environment()
            yield QuilttBalanceReader(
                client,
                ServerProfile(
                    configuration_ref=scope.configuration_ref, profile_id=scope.profile_id
                ),
            )
        finally:
            await client.aclose()
            await profiles.aclose()

    @asynccontextmanager
    async def reader(self, claim: SyncClaim) -> AsyncIterator[BankReader]:
        source = next(
            (
                s
                for s in self.sources
                if (s.tenant_id, s.binding_id) == (claim.tenant, claim.binding)
            ),
            None,
        )
        if (
            source is None
            or (claim.adapter, claim.environment) != ("quiltt", "sandbox")
            or source.provider.reference != claim.configuration_ref
            or source.provider.expected_connectivity_origin.lower() != claim.connectivity_origin
        ):
            raise TerminalFailure("reader_configuration_denied")
        source.require_reviewed_scope(claim.configuration_id)
        profiles = QuilttProfileClient(source.provider, source.environment_id)
        client = QuilttClient(source.provider)
        try:
            await profiles.verify_environment()
            yield QuilttBankReader(
                client,
                ServerProfile(
                    configuration_ref=claim.configuration_ref, profile_id=claim.profile_id
                ),
            )
        finally:
            await client.aclose()
            await profiles.aclose()


def load_sync_runtime(path: Path) -> SyncRuntime:
    try:
        if (
            not hasattr(os, "O_NOFOLLOW")
            or not path.is_absolute()
            or path.is_symlink()
            or ".." in path.parts
        ):
            raise ValueError
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            info = os.fstat(descriptor)
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_size > 32768
                or stat.S_IMODE(info.st_mode) & 0o077
                or info.st_uid not in {0, os.geteuid()}
            ):
                raise ValueError
            with os.fdopen(descriptor, "rb", closefd=False) as stream:
                data = json.loads(stream.read(32769), object_pairs_hook=unique_object)
            return SyncRuntime.model_validate(data)
        finally:
            os.close(descriptor)
    except (ValueError, OSError, ValidationError):
        raise TerminalFailure("sync_configuration_invalid") from None
