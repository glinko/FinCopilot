from datetime import datetime
from decimal import Decimal

import pytest
from fincopilot_api.contracts import ExactAmount, PaginationParams, UtcDatetime
from pydantic import TypeAdapter, ValidationError


def test_decimal_string_round_trip_preserves_precision():
    adapter = TypeAdapter(ExactAmount)
    value = "12345678901234567890.123456789000"
    assert adapter.dump_json(adapter.validate_json('"' + value + '"')) == ('"' + value + '"').encode()
    assert adapter.dump_json(Decimal("1E-12")) == b'"0.000000000001"'
    assert adapter.json_schema(mode="serialization")["type"] == "string"


@pytest.mark.parametrize("value", [0.1, 1, True, "NaN", "Infinity", "1e10", "01.20", " 1.00"])
def test_inexact_or_ambiguous_amounts_rejected(value):
    with pytest.raises(ValidationError):
        TypeAdapter(ExactAmount).validate_python(value)


def test_timestamps_normalize_explicit_timezone_to_utc():
    adapter = TypeAdapter(UtcDatetime)
    assert adapter.dump_json(adapter.validate_python("2026-12-02T01:30:00-05:00")) == b'"2026-12-02T06:30:00Z"'


@pytest.mark.parametrize("value", [0, 1.5, "2026-12-02T06:30:00", datetime(2026, 12, 2)])
def test_ambiguous_timestamps_rejected(value):
    with pytest.raises(ValidationError):
        TypeAdapter(UtcDatetime).validate_python(value)


@pytest.mark.parametrize("values", [{"limit": 0}, {"limit": 101}, {"offset": -1}, {"offset": 10001}])
def test_pagination_bounds(values):
    with pytest.raises(ValidationError):
        PaginationParams(**values)
