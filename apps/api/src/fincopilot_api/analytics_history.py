"""Current Owner-only history evidence from the fixed private database reader."""

from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from typing import Literal
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.history_coverage import MOCK_ORIGIN
from fincopilot_financial_domain.quality import AccountEvidence, aware
from sqlalchemy import text

from fincopilot_api.analytics_read_context import (
    AnalyticsReadContext,
    require_reader,
)


@dataclass(frozen=True, slots=True, repr=False)
class HistoryEvidence:
    state: Literal["unknown", "partial", "complete"]
    reason: str
    generation: int
    revision: str
    origin: str | None
    start: date | None
    end_exclusive: date | None
    observed_at: datetime | None

    @classmethod
    def from_database(cls, value: object) -> "HistoryEvidence":
        if type(value) is not dict or set(value) != {
            "state",
            "reason",
            "generation",
            "revision",
            "origin",
            "start",
            "end_exclusive",
            "observed_at",
        }:
            raise FinancialValidation("Invalid trusted history response")
        if (
            value["state"] not in {"unknown", "partial", "complete"}
            or value["reason"]
            not in {
                "no_acquisition",
                "new_acquisition",
                "unattested",
                "acquiring",
                "inconsistent",
                "normalization_issues",
                "inventory_gap",
                "verified",
                "source_changed",
            }
            or type(value["generation"]) is not int
            or value["generation"] < 0
            or type(value["revision"]) is not str
            or len(value["revision"]) != 64
            or any(c not in "0123456789abcdef" for c in value["revision"])
        ):
            raise FinancialValidation("Invalid trusted history response")
        if value["state"] == "unknown":
            if any(
                value[k] is not None for k in ("origin", "start", "end_exclusive", "observed_at")
            ):
                raise FinancialValidation("Invalid unknown history response")
            return cls(
                value["state"],
                value["reason"],
                value["generation"],
                value["revision"],
                None,
                None,
                None,
                None,
            )
        try:
            if value["origin"] != MOCK_ORIGIN or value["generation"] < 1:
                raise ValueError
            start = date.fromisoformat(value["start"])
            end = date.fromisoformat(value["end_exclusive"])
            observed = datetime.fromisoformat(value["observed_at"])
            aware(observed)
            if not 0 < (end - start).days <= 3660 or end > observed.date() + timedelta(days=1):
                raise ValueError
        except (ValueError, TypeError):
            raise FinancialValidation("Invalid trusted history response") from None
        return cls(
            value["state"],
            value["reason"],
            value["generation"],
            value["revision"],
            value["origin"],
            start,
            end,
            observed,
        )

    def apply(self, evidence: AccountEvidence) -> AccountEvidence:
        # No local write time, amount or class is changed. The P1 quality contract
        # uses inclusive end dates; acquisition proof stores an exclusive end.
        return replace(
            evidence,
            source_synced_at=self.observed_at,
            history_status=self.state,
            history_start=self.start,
            history_end=self.end_exclusive - timedelta(days=1) if self.end_exclusive else None,
            history_generation_verified=self.state in {"partial", "complete"},
        )


async def current(context: AnalyticsReadContext, account_id: UUID) -> HistoryEvidence:
    require_reader(context, context.scope)
    value = await context.session.scalar(
        text("SELECT app.analytics_history_evidence(:account)"), {"account": account_id}
    )
    require_reader(context, context.scope)
    return HistoryEvidence.from_database(value)
