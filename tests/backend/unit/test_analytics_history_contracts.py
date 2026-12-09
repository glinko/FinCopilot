"""Coverage provenance and explicit synthetic freshness are different predicates."""

from datetime import timedelta

import pytest
from fincopilot_api.analytics_history import HistoryEvidence
from fincopilot_api.providers.mock import DAY, OBSERVED
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.quality import (
    AccountEvidence,
    Policy,
    RecordEvidence,
    Request,
    assess,
)


def payload(**updates):
    return {
        "state": "complete",
        "reason": "verified",
        "generation": 3,
        "revision": "a" * 64,
        "origin": "mock-bounded-snapshot-v1",
        "start": DAY.isoformat(),
        "end_exclusive": (DAY + timedelta(days=1)).isoformat(),
        "observed_at": OBSERVED.isoformat(),
        **updates,
    }


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param({"extra": "not-permitted"}, id="closed-fields"),
        pytest.param({"generation": True}, id="boolean-generation"),
        pytest.param({"generation": -1}, id="negative-generation"),
        pytest.param({"revision": "A" * 64}, id="noncanonical-revision"),
        pytest.param({"state": "ready"}, id="not-a-coverage-state"),
        pytest.param({"origin": "claimed-hosted-proof"}, id="unsupported-origin"),
        pytest.param(
            {"observed_at": OBSERVED.replace(tzinfo=None).isoformat()}, id="naive-source-clock"
        ),
        pytest.param({"start": "not-a-date"}, id="invalid-start"),
        pytest.param({"end_exclusive": DAY.isoformat()}, id="empty-interval"),
        pytest.param(
            {"end_exclusive": (DAY + timedelta(days=2)).isoformat()}, id="future-coverage-bound"
        ),
        pytest.param({"state": "unknown", "reason": "unattested"}, id="unknown-cannot-carry-proof"),
    ],
)
def test_history_response_requires_closed_valid_bound_source_evidence(changes):
    with pytest.raises(FinancialValidation):
        HistoryEvidence.from_database(payload(**changes))


@pytest.mark.parametrize(
    "age,status",
    [
        pytest.param(timedelta(0), "ready", id="current-complete"),
        pytest.param(timedelta(hours=2), "ready", id="explicit-test-boundary"),
        pytest.param(timedelta(hours=2, microseconds=1), "not_ready", id="stale-complete"),
        pytest.param(-timedelta(seconds=1), "unknown", id="future-clock-complete"),
    ],
)
def test_raw_complete_snapshot_is_not_a_freshness_guarantee(age, status):
    """These ages are explicit test vectors, not a product policy or default."""
    proof = HistoryEvidence.from_database(payload())
    evaluated_at = OBSERVED + age
    account = AccountEvidence(
        "USD",
        2,
        True,
        evaluated_at,
        True,
        local_ingestion_at=evaluated_at,
        last_transaction_date=DAY,
    )
    source = proof.apply(account)
    assert proof.state == source.history_status == "complete"
    assert source.source_synced_at == OBSERVED
    assert source.local_ingestion_at == evaluated_at
    result = assess(
        (source,),
        (RecordEvidence(True, False, True, True, True, True),),
        Request(DAY, DAY, evaluated_at, "spending_breakdown"),
        Policy("independent-synthetic-history-age", timedelta(hours=1), timedelta(hours=2)),
    )
    assert result.status == status


def test_unknown_history_cannot_be_replaced_by_recent_local_write_or_transaction_day():
    unknown = HistoryEvidence.from_database(
        payload(
            state="unknown",
            reason="unattested",
            origin=None,
            start=None,
            end_exclusive=None,
            observed_at=None,
        )
    )
    original = AccountEvidence(
        "USD", 2, True, OBSERVED, True, local_ingestion_at=OBSERVED, last_transaction_date=DAY
    )
    mapped = unknown.apply(original)
    assert mapped.source_synced_at is None and mapped.history_generation_verified is False
    assert mapped.local_ingestion_at == OBSERVED and mapped.last_transaction_date == DAY
    result = assess(
        (mapped,),
        (),
        Request(DAY, DAY, OBSERVED, "spending_breakdown"),
        Policy("independent-synthetic-unknown", timedelta(hours=1), timedelta(hours=2)),
    )
    assert result.status == "unknown" and "qualified_period_history" in result.missing_requirements


def test_declared_interval_maps_exclusive_end_without_extending_comparability():
    proof = HistoryEvidence.from_database(payload())
    source = proof.apply(AccountEvidence("USD", 2))
    assert source.history_start == source.history_end == DAY
    assert source.history_generation_verified is True
    result = assess(
        (source,),
        (),
        Request(DAY - timedelta(days=1), DAY, OBSERVED, "spending_breakdown"),
        Policy("independent-synthetic-interval", timedelta(hours=1), timedelta(hours=2)),
    )
    assert (
        result.status == "not_ready" and "qualified_period_history" in result.missing_requirements
    )
