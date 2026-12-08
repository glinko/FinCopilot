"""Immutable canonical identities/observations independent of storage and HTTP."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fincopilot_financial_domain.models import (
    AccountInput,
    Allocation,
    BalanceInput,
    ClassificationInput,
    Provenance,
    SourceFacts,
)


@dataclass(frozen=True, slots=True)
class Connection:
    id: UUID
    workspace_id: UUID
    namespace: UUID
    external_id: str
    provider: Literal["mock"] = "mock"


@dataclass(frozen=True, slots=True)
class Account:
    id: UUID
    connection_id: UUID
    source_workspace_id: UUID
    details: AccountInput
    provider: Literal["mock", "quiltt", "manual"] = "mock"


@dataclass(frozen=True, slots=True)
class TransactionVersion:
    id: UUID
    transaction_id: UUID
    revision: int
    facts: SourceFacts


@dataclass(frozen=True, slots=True)
class Transaction:
    id: UUID
    account_id: UUID
    source_workspace_id: UUID
    external_id: str
    source_revision: int
    allocation_revision: int
    classification_revision: int
    allocation_state: Literal["unresolved", "finalized", "needs_review"]
    facts: SourceFacts


@dataclass(frozen=True, slots=True)
class AllocationSet:
    id: UUID
    transaction_id: UUID
    revision: int
    source_revision: int
    entries: tuple[Allocation, ...]


@dataclass(frozen=True, slots=True)
class Classification:
    id: UUID
    transaction_id: UUID
    revision: int
    source_revision: int
    decision: ClassificationInput
    provenance: Provenance
    confidence: Decimal | None


@dataclass(frozen=True, slots=True)
class BalanceSnapshot:
    id: UUID
    account_id: UUID
    snapshot_ref: str
    value: BalanceInput
