"""Definition contracts and independently stored reference arithmetic only."""

import json
import re
from dataclasses import FrozenInstanceError
from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.metric_catalog import (
    BASES,
    CURRENCY_POLICY,
    METRICS,
    OCCURRENCE,
    PERIOD,
    SNAPSHOT,
    metric_definition,
    reporting_date_in_period,
)
from fincopilot_financial_domain.money import Money

ROOT = Path(__file__).resolve().parents[3]
GOLDEN = json.loads((ROOT / "tests/evaluation/phase2_metric_golden_v1.json").read_text())


def money(value):
    assert type(value["amount_minor"]) is str
    assert re.fullmatch(r"-?(?:0|[1-9][0-9]*)", value["amount_minor"])
    return Money(int(value["amount_minor"]), value["currency"], value["currency_exponent"])


def test_metric_catalog_covers_every_source_id_and_is_immutable():
    source = (ROOT / "docs/phases/PHASE_02_FINANCIAL_ANALYTICS.md").read_text()
    section = source.split("## 2.8. Financial metric catalog", 1)[1].split("### 2.8.1.", 1)[0]
    required = {
        identity
        for line in section.splitlines()
        if line.startswith("| `")
        for identity in re.findall(r"`([a-z_]+)`", line.split("|", 2)[1])
    }
    assert len(required) == 20
    assert set(METRICS) == required | {"granted_business_expenses"}
    for identity, definition in METRICS.items():
        assert definition.metric_id == identity and definition.definition_version == "1"
        assert definition.bases and definition.bases <= BASES
        assert definition.currency_policy == CURRENCY_POLICY
        assert definition.date_policy in {PERIOD, SNAPSHOT, OCCURRENCE}
        assert definition.source_statuses <= {"posted", "pending"}
        assert definition.amount_policy and definition.scope_policy and definition.result_shape
        assert definition.inclusions and definition.exclusions
        assert {
            "current_identity_scope_and_consent",
            "authority_revision",
            "canonical_identity",
        } <= definition.evidence_requirements
    with pytest.raises(TypeError):
        METRICS["invented"] = METRICS["net_spending"]
    with pytest.raises(FrozenInstanceError):
        METRICS["net_spending"].definition_version = "2"


@pytest.mark.parametrize(
    "identity,basis",
    [
        ("not_known", None),
        (None, None),
        ("net_spending", "recipient_contribution"),
        ("granted_business_expenses", "cash_movement"),
        ("observed_cash_current", "economic_purpose"),
    ],
)
def test_metric_catalog_unknown_or_wrong_basis_never_selects_a_fallback(identity, basis):
    with pytest.raises(FinancialValidation):
        metric_definition(identity, basis=basis)


def test_metric_catalog_historical_golden_reconciles_source_and_two_separate_axes():
    fixture = GOLDEN["historical"]
    records = fixture["records"]
    amounts = {row["id"]: money(row).amount_minor for row in records}
    expected = fixture["expected"]
    assert len(amounts) == len(records) == 10
    assert all(
        row["status"] == "posted"
        and row["canonical_current"]
        and row["source_revision"] == row["decision_revision"] == 1
        for row in records
    )
    assert sum(amounts[row["id"]] for row in records if row["economic_type"] == "income") == int(
        expected["economic_income"]
    )
    assert -sum(amounts[row["id"]] for row in records if row["economic_type"] == "expense") == int(
        expected["gross_spending"]
    )
    assert sum(amounts[row["id"]] for row in records if row["economic_type"] == "refund") == int(
        expected["spending_refunds"]
    )
    assert int(expected["gross_spending"]) - int(expected["spending_refunds"]) == int(
        expected["net_spending"]
    )
    assert int(expected["economic_income"]) - int(expected["net_spending"]) == int(
        expected["economic_surplus"]
    )
    cash = [row for row in records if fixture["accounts"][row["account"]]["cash_asset"]]
    assert sum(max(0, amounts[row["id"]]) for row in cash) == int(expected["cash_inflows"])
    assert sum(max(0, -amounts[row["id"]]) for row in cash) == int(expected["cash_outflows"])
    assert sum(amounts[row["id"]] for row in cash) == int(expected["net_cash_movement"])
    financing = [amounts[row["id"]] for row in cash if row["economic_type"] == "financing"]
    assert sum(max(0, value) for value in financing) == int(expected["financing_inflows"])
    assert sum(max(0, -value) for value in financing) == int(expected["financing_outflows"])
    for account, value in expected["account_net_cash_movement"].items():
        assert sum(amounts[row["id"]] for row in cash if row["account"] == account) == int(value)
    for context in ("personal", "business"):
        spending = [row for row in records if row["economic_type"] in {"expense", "refund"}]
        assert -sum(amounts[row["id"]] for row in spending if row["purpose"] == context) == int(
            expected["purpose_net_spending"][context]
        )
        assert -sum(
            amounts[row["id"]]
            for row in spending
            if fixture["accounts"][row["account"]]["context"] == context
        ) == int(expected["account_activity_net_spending"][context])
    assert sum(map(int, expected["purpose_net_spending"].values())) == int(expected["net_spending"])
    assert sum(map(int, expected["account_activity_net_spending"].values())) == int(
        expected["net_spending"]
    )
    transfers = [amounts[row["id"]] for row in records if row["economic_type"] == "transfer"]
    assert {
        "signed_minor": str(sum(transfers)),
        "inflows_minor": str(sum(max(0, x) for x in transfers)),
        "outflows_minor": str(sum(max(0, -x) for x in transfers)),
        "count": len(transfers),
    } == expected["cross_context_transfers"]
    assert all(
        relation["revision"] == 1 and set(relation["records"]) <= set(amounts)
        for relation in fixture["verified_relationships"]
    )


def test_metric_catalog_snapshots_remain_per_owner_and_as_of_not_period_flows():
    fixture = GOLDEN["snapshots"]
    observations = fixture["observations"]
    assert len({row["account"] for row in observations}) == len(observations)
    assert len({row["observed_at"] for row in observations}) == 3
    for identity, field in (
        ("observed_cash_current", "current_minor"),
        ("observed_cash_available", "available_minor"),
        ("observed_liabilities", "obligation_minor"),
    ):
        assert metric_definition(identity).date_policy == SNAPSHOT
        for owner, value in fixture["expected"][identity].items():
            assert sum(
                int(row[field]) for row in observations if row["owner"] == owner and field in row
            ) == int(value)
    assert int(fixture["expected"]["observed_cash_current"]["person"]) - int(
        fixture["expected"]["observed_liabilities"]["person"]
    ) == int(fixture["expected"]["observed_net_position"]["person"])


def test_metric_catalog_multiple_currencies_and_large_string_money_stay_exact():
    currencies = GOLDEN["currencies"]
    for row in currencies["inputs"]:
        assert (
            money(row).to_json()["amount_minor"] == currencies["expected_groups"][row["currency"]]
        )
    with pytest.raises(FinancialValidation):
        money(currencies["inputs"][0]) + money(currencies["inputs"][1])
    assert currencies["combined_total"] is None
    precision = GOLDEN["precision"]
    assert (money(precision["first"]) - money(precision["second"])).to_json() == precision[
        "expected_difference"
    ]
    assert money(precision["first"]).to_json() == precision["first"]
    with pytest.raises(FinancialValidation):
        Money(float(precision["first"]["amount_minor"]), "USD", 2)


def test_metric_catalog_date_only_half_open_period_never_accepts_timestamp_coercion(monkeypatch):
    fixture = GOLDEN["dates"]
    start, end = date.fromisoformat(fixture["start"]), date.fromisoformat(fixture["end_exclusive"])
    for timezone_name in fixture["presentation_timezones"]:
        monkeypatch.setenv("TZ", timezone_name)
        for row in fixture["cases"]:
            value = date.fromisoformat(row["date"])
            assert reporting_date_in_period(value, start, end) is row["included"]
            assert value.isoformat() == row["date"]
    for value, begin, finish in (
        (datetime(2026, 11, 1, tzinfo=timezone.utc), start, end),
        (start, end, start),
        (start, start, start),
        ("2026-11-01", start, end),
    ):
        with pytest.raises(FinancialValidation):
            reporting_date_in_period(value, begin, finish)


def test_metric_catalog_pending_removed_and_unresolved_oracles_do_not_hide_opposite_flows():
    fixture = GOLDEN["activity"]
    for identity, status in (("unresolved_activity", "posted"), ("pending_activity", "pending")):
        assert metric_definition(identity).source_statuses == {status}
        values = [
            int(row["amount_minor"])
            for row in fixture["records"]
            if row["status"] == status and row["canonical_current"]
        ]
        assert {
            "signed_minor": str(sum(values)),
            "inflows_minor": str(sum(max(0, x) for x in values)),
            "outflows_minor": str(sum(max(0, -x) for x in values)),
            "count": len(values),
        } == fixture["expected"][identity]
    recurring = GOLDEN["recurring"]
    for state in ("confirmed", "inferred"):
        assert -sum(
            int(row["amount_minor"]) for row in recurring["occurrences"] if row["state"] == state
        ) == int(recurring["expected"]["recurring_commitments"][state + "_outflows_minor"])


def test_metric_catalog_recipient_oracle_uses_negative_expense_parts_and_private_identity():
    fixture = GOLDEN["recipient"]
    definition = metric_definition(fixture["metric_id"], basis="recipient_contribution")
    assert definition.versioned_id == fixture["runtime_reference"] == "granted_business_expenses_v1"
    allowed = {
        "id",
        "business_id",
        "amount_minor",
        "currency",
        "currency_exponent",
        "date",
        "merchant",
        "purpose",
    }
    projections = {row["id"]: row for row in fixture["projections"]}
    assert all(set(row) == allowed and int(row["amount_minor"]) < 0 for row in projections.values())
    unique = {}
    for proof in fixture["private_verification"]:
        row = projections[proof["projection"]]
        assert (
            proof["current_authority"]
            and proof["source_revision"]
            == proof["allocation_revision"]
            == proof["grant_revision"]
            == 1
        )
        key = proof["canonical_contribution"]
        amount = money(row)
        assert key not in unique or unique[key] == amount
        unique[key] = amount
    signed = sum(value.amount_minor for value in unique.values())
    assert str(signed) == fixture["expected"]["raw_signed_minor"]
    assert str(-signed) == fixture["expected"]["expense_magnitude_minor"]
    assert len(unique) == fixture["expected"]["canonical_contributions"] == 2
    distinct = fixture["distinct_verified_identical_visible_items"]
    assert len(set(distinct["canonical_contributions"])) == 2
    assert -int(distinct["amount_minor"]) * 2 == int(distinct["expected_expense_magnitude_minor"])
    conflict = fixture["conflicting_same_key"]
    assert (
        int(conflict["changed_amount_minor"])
        != unique[conflict["canonical_contribution"]].amount_minor
    )
    assert conflict["expected_value_minor"] is fixture["revoked"]["expected_value_minor"] is None
    assert "conflicting_same_key_contribution" in definition.exclusions
    assert "revoked_or_stale_grant" in definition.exclusions


def test_metric_catalog_refund_keeps_its_own_date_and_negative_net_spending():
    fixture = GOLDEN["refund_only_period"]
    start = date.fromisoformat(fixture["period"]["start"])
    end = date.fromisoformat(fixture["period"]["end_exclusive"])
    rows = [
        row
        for row in fixture["records"]
        if reporting_date_in_period(date.fromisoformat(row["date"]), start, end)
    ]
    assert [row["id"] for row in rows] == ["actual_refund"]
    gross = -sum(int(row["amount_minor"]) for row in rows if row["economic_type"] == "expense")
    refunds = sum(int(row["amount_minor"]) for row in rows if row["economic_type"] == "refund")
    assert {
        "gross_spending": str(gross),
        "spending_refunds": str(refunds),
        "net_spending": str(gross - refunds),
        "economic_income": "0",
    } == fixture["expected"]


def test_metric_catalog_liquidity_reference_traces_pin_primary_separate_conditional_and_unknown():
    # Independent arithmetic over stored vectors: not the future P2-12 engine,
    # its authority/coverage validator, or evidence that a plan is ready in PG.
    fixture = GOLDEN["liquidity"]
    for vector in fixture["vectors"]:
        definition = metric_definition(vector["metric_id"], basis="cash_movement")
        assert "all_future_inflows_including_confirmed_income" in definition.exclusions
        assert "current_only_fallback" in definition.exclusions
        assert "unknown_critical_inputs_as_zero" in definition.exclusions
        assert 0 < vector["horizon_days"] <= 30
        if vector["available_minor"] is None:
            assert vector["expected_primary"] == {"estimate_minor": None, "status": "not_ready"}
            continue
        for variant in ("primary", "conditional"):
            expected = vector.get("expected_" + variant)
            if expected is None:
                continue
            balance = int(vector["available_minor"])
            floor = int(vector["reserve_minor"])
            headrooms = [balance - floor]
            events = sorted(
                vector["events"], key=lambda event: (event["day"], int(event["amount_minor"]) >= 0)
            )
            for event in events:
                if (
                    event["day"] > vector["horizon_days"]
                    or event["already_reflected"]
                    or (variant == "primary" and int(event["amount_minor"]) > 0)
                ):
                    continue
                balance += int(event["amount_minor"])
                headrooms.append(balance - floor)
            minimum = min(headrooms)
            assert {
                "ending_minor": str(balance),
                "minimum_headroom_minor": str(minimum),
                "estimate_minor": str(max(0, minimum)),
                "shortfall_minor": str(max(0, -minimum)),
            } == expected
        if "expected_daily_floor_minor" in vector:
            assert int(vector["expected_primary"]["estimate_minor"]) // vector[
                "horizon_days"
            ] == int(vector["expected_daily_floor_minor"])
