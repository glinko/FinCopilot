"""Typed finite-source attestation; no access grant or freshness-age policy."""

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.models import text_value
from fincopilot_financial_domain.quality import aware

MOCK_ORIGIN = "mock-bounded-snapshot-v1"


@dataclass(frozen=True, slots=True, repr=False)
class HistoryAccountCount:
    external_id: str
    records: int

    def __post_init__(self) -> None:
        text_value(self.external_id, 128)
        if type(self.records) is not int or not 0 <= self.records <= 100:
            raise FinancialValidation("Invalid bounded source inventory")


@dataclass(frozen=True, slots=True, repr=False)
class HistoryAttestation:
    snapshot_digest: str
    manifest_digest: str
    start: date
    end_exclusive: date
    observed_at: datetime
    account_counts: tuple[HistoryAccountCount, ...]
    origin: str = MOCK_ORIGIN

    def __post_init__(self) -> None:
        if self.origin != MOCK_ORIGIN or any(
            type(value) is not str or re.fullmatch(r"[a-f0-9]{64}", value) is None
            for value in (self.snapshot_digest, self.manifest_digest)
        ):
            raise FinancialValidation("Unsupported history evidence origin")
        aware(self.observed_at)
        if (
            type(self.start) is not date
            or type(self.end_exclusive) is not date
            or not timedelta(0) < self.end_exclusive - self.start <= timedelta(days=3660)
            or self.end_exclusive > self.observed_at.date() + timedelta(days=1)
            or type(self.account_counts) is not tuple
            or not 1 <= len(self.account_counts) <= 100
            or any(not isinstance(value, HistoryAccountCount) for value in self.account_counts)
            or len({value.external_id for value in self.account_counts}) != len(self.account_counts)
            or sum(value.records for value in self.account_counts) > 100
        ):
            raise FinancialValidation("Invalid bounded history attestation")

    def to_json(self) -> dict[str, object]:
        return {
            "origin": self.origin,
            "snapshot_digest": self.snapshot_digest,
            "manifest_digest": self.manifest_digest,
            "start": self.start.isoformat(),
            "end_exclusive": self.end_exclusive.isoformat(),
            "observed_at": self.observed_at.astimezone(timezone.utc).isoformat(),
            "account_counts": [
                {"external_id": value.external_id, "records": value.records}
                for value in sorted(self.account_counts, key=lambda value: value.external_id)
            ],
        }
