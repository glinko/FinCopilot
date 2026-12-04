"""Bounded deterministic source fixtures; no evaluation outcomes in these contracts."""
import json
from dataclasses import asdict, dataclass
from datetime import date, datetime
from typing import Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from fincopilot_financial_domain.models import AccountInput, SourceFacts
from fincopilot_financial_domain.money import Money

from fincopilot_api.providers.contracts import ProviderBalance, ProviderTransaction

GENERATOR_VERSION = "synthetic-v1"
PERSONA_KEYS = ("salaried", "family", "freelancer", "small_business", "financial_stress", "multiple_businesses")


@dataclass(frozen=True, slots=True)
class DatasetConfig:
    persona: str
    months: int
    seed: int
    reference_date: date
    version: str = GENERATOR_VERSION
    income_minor: int = 400000
    expense_minor: int = 200000

    def __post_init__(self) -> None:
        if self.persona not in PERSONA_KEYS or type(self.months) is not int or not 1 <= self.months <= 24:
            raise ValueError("Unsupported persona or history bound")
        if type(self.seed) is not int or not 0 <= self.seed <= 2147483647:
            raise ValueError("Seed must be a bounded integer")
        if type(self.reference_date) is not date or not 2000 <= self.reference_date.year <= 2100:
            raise ValueError("Explicit bounded reference date required")
        if self.version != GENERATOR_VERSION:
            raise ValueError("Unsupported generator version")
        if any(type(value) is not int or not 1000 <= value <= 10000000
               for value in (self.income_minor, self.expense_minor)):
            raise ValueError("Income/expense parameters require bounded integer minor units")

    def canonical(self) -> dict[str, str | int]:
        return {"persona": self.persona, "months": self.months, "seed": self.seed,
            "reference_date": self.reference_date.isoformat(), "version": self.version,
            "income_minor": self.income_minor, "expense_minor": self.expense_minor}

    @property
    def dataset_id(self) -> UUID:
        return uuid5(NAMESPACE_URL, "fincopilot:synthetic:" + json.dumps(self.canonical(), sort_keys=True, separators=(",", ":")))


@dataclass(frozen=True, slots=True)
class WorkspaceSpec:
    key: str
    name: str
    type: Literal["personal", "household", "business"]
    entity_type: Literal["unknown", "sole_proprietorship", "llc", "corporation", "partnership", "other"] = "unknown"


@dataclass(frozen=True, slots=True)
class RevisionDelivery:
    account_id: str
    external_id: str
    facts: tuple[SourceFacts, ...]


@dataclass(frozen=True, slots=True)
class ConnectionSpec:
    key: str
    workspace_key: str
    accounts: tuple[AccountInput, ...]
    balances: tuple[ProviderBalance, ...]
    transactions: tuple[ProviderTransaction, ...]
    opening_balances: tuple[tuple[str, Money], ...]
    deliveries: tuple[RevisionDelivery, ...]


@dataclass(frozen=True, slots=True)
class NamespaceFixture:
    """Test-context declarations; never memberships or access grants at runtime."""
    tenant_key: str
    configuration_key: str
    principal_key: str
    membership_keys: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Dataset:
    config: DatasetConfig
    dataset_id: UUID
    history_start: date
    history_end: date
    observed_at: datetime
    workspaces: tuple[WorkspaceSpec, ...]
    connections: tuple[ConnectionSpec, ...]
    namespace_fixtures: tuple[NamespaceFixture, ...]

    def public_json(self) -> dict[str, object]:
        """Explicit allowlist: no sidecar, purpose, classification or expected outputs."""
        return {"config": self.config.canonical(), "dataset_id": str(self.dataset_id),
            "history_start": self.history_start.isoformat(), "history_end": self.history_end.isoformat(),
            "observed_at": self.observed_at.isoformat(), "workspaces": [asdict(w) for w in self.workspaces],
            "namespace_fixtures": [{**asdict(n), "membership_keys": list(n.membership_keys)} for n in self.namespace_fixtures],
            "connections": [{"key": c.key, "workspace_key": c.workspace_key,
                "accounts": [asdict(a) for a in c.accounts],
                "opening_balances": [{"account_id": key, "amount": value.to_json()} for key, value in c.opening_balances],
                "balances": [{"account_id": b.account_id, "snapshot_ref": b.snapshot_ref,
                    "value": {key: None if value is None else value.isoformat() if isinstance(value, datetime) else value.to_json()
                        for key, value in (("current", b.value.current), ("available", b.value.available),
                            ("credit_limit", b.value.credit_limit), ("available_credit", b.value.available_credit),
                            ("observed_at", b.value.observed_at))}} for b in c.balances],
                "transactions": [{"account_id": t.account_id, "external_id": t.external_id,
                    "facts": t.facts.to_json()} for t in c.transactions],
                "deliveries": [{"account_id": d.account_id, "external_id": d.external_id,
                    "facts": [f.to_json() for f in d.facts]} for d in c.deliveries]}
                for c in self.connections]}

    def canonical_bytes(self) -> bytes:
        return json.dumps(self.public_json(), sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
