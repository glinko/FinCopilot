"""Pure operator routing contracts; selection never grants financial access."""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Literal
from uuid import UUID

from fincopilot_api.providers.contracts import ErrorCode, ProviderError


class Operation(StrEnum):
    ACCOUNTS = "accounts"
    BALANCES = "balances"
    TRANSACTIONS = "transactions"
    ENRICHMENT = "enrichment"


@dataclass(frozen=True, repr=False)
class ProviderRef:
    tenant_id: UUID
    adapter_id: str
    environment: Literal["synthetic", "sandbox"]
    configuration_ref: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.tenant_id, UUID)
            or self.environment not in {"synthetic", "sandbox"}
            or not all(
                isinstance(v, str) and re.fullmatch(r"[a-z][a-z0-9_-]{0,62}", v)
                for v in (self.adapter_id, self.configuration_ref)
            )
        ):
            raise ProviderError(ErrorCode.INVALID_REQUEST)


@dataclass(frozen=True, repr=False)
class RoutePlan:
    tenant_id: UUID
    revision: int
    accounts: ProviderRef
    balances: ProviderRef
    transactions: ProviderRef
    enrichment: ProviderRef | None = None
    enrichment_mode: Literal["none", "embedded", "external"] = "none"
    account_mapping_ref: UUID | None = None
    embedded_source: ProviderRef | None = None
    external_processing_approved: bool = False
    upstream_enrichment_enabled: bool | None = None

    def validate(
        self, available: Mapping[ProviderRef, frozenset[Operation]], expected_revision: int
    ) -> None:
        """Use trusted current capability/mapping metadata, then independently authorize each call.

        Mapping reference existence/ownership and current consent must be checked
        by the future DB dispatcher; a supplied UUID is not such verification.
        """
        if (
            type(expected_revision) is not int
            or type(self.revision) is not int
            or not 1 <= self.revision <= 2147483647
            or self.revision != expected_revision
        ):
            raise ProviderError(ErrorCode.DENIED)
        if not isinstance(self.tenant_id, UUID) or self.enrichment_mode not in {
            "none",
            "embedded",
            "external",
        }:
            raise ProviderError(ErrorCode.INVALID_REQUEST)
        sources = {self.accounts, self.balances, self.transactions}
        if len(sources) > 1 and not isinstance(self.account_mapping_ref, UUID):
            raise ProviderError(ErrorCode.DENIED)
        if self.enrichment_mode == "none" and self.enrichment is not None:
            raise ProviderError(ErrorCode.INVALID_REQUEST)
        if self.enrichment_mode != "none" and self.enrichment is None:
            raise ProviderError(ErrorCode.INVALID_REQUEST)
        if self.enrichment_mode == "embedded" and self.embedded_source != self.transactions:
            raise ProviderError(ErrorCode.DENIED)
        if self.enrichment_mode == "external" and (
            self.external_processing_approved is not True
            or self.upstream_enrichment_enabled is not False
        ):
            raise ProviderError(ErrorCode.DENIED)
        for operation in Operation:
            selected = self.select(operation)
            if selected is None:
                continue
            if selected.tenant_id != self.tenant_id:
                raise ProviderError(ErrorCode.DENIED)
            if operation not in available.get(selected, frozenset()):
                raise ProviderError(ErrorCode.UNSUPPORTED)

    def select(self, operation: Operation) -> ProviderRef | None:
        return {
            Operation.ACCOUNTS: self.accounts,
            Operation.BALANCES: self.balances,
            Operation.TRANSACTIONS: self.transactions,
            Operation.ENRICHMENT: self.enrichment,
        }[operation]
