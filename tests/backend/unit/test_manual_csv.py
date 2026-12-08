"""Actual parser and pre-decode request bounds, independent of SQL fixtures."""

import httpx2 as httpx
import pytest
from fastapi import FastAPI
from fincopilot_api.manual_csv import exact_minor, parse_csv
from fincopilot_api.manual_import_contracts import MAX_BYTES, CsvMapping
from fincopilot_api.manual_import_routes import router


def mapping(**changes):
    return CsvMapping.model_validate(
        {
            "sign": "debit_negative",
            "date_column": "date",
            "amount_column": "amount",
            "description_column": "description",
            **changes,
        }
    )


def test_exact_amounts_signs_decimal_dates_and_no_rounding():
    parsed = parse_csv(
        "date;description;amount;currency\n01/12/2026;Synthetic purchase;90071992547409,93;EUR\n",
        mapping(
            delimiter=";",
            decimal_separator=",",
            date_format="%d/%m/%Y",
            sign="debit_positive",
            currency_column="currency",
        ),
        "EUR",
    )
    assert not parsed.issues and len(parsed.rows) == 1
    row = parsed.rows[0]
    assert row.facts.source_amount.amount_minor == 9007199254740993
    assert row.facts.normalized().amount_minor == -9007199254740993
    assert row.facts.transaction_date.isoformat() == "2026-12-01"
    assert exact_minor("-0.01", ".") == -1 and exact_minor("1", ".") == 100
    for value in ("1.001", "1e2", "NaN", "1,234.50", "+1", " 1", "01.0", "1."):
        with pytest.raises(ValueError):
            exact_minor(value, ".")


@pytest.mark.parametrize(
    "content,reason",
    [
        ("date,date,amount\n", "invalid_header"),
        ("date,description,amount,SSN\n2026-12-01,Store,-1,x\n", "sensitive_field"),
        ("date,description,amount\n2026-12-01,=HYPERLINK(unsafe),-1\n", "invalid_text"),
        ("date,description,amount\n12/01/2026,Store,-1\n", "invalid_date"),
        ("date,description,amount\n2026-12-01,Store,1.001\n", "invalid_amount"),
        ("date,description,amount\n2026-12-01,Store,-1,extra\n", "invalid_row"),
        ('date,description,amount\n"unfinished', "invalid_csv"),
        ("x" * (MAX_BYTES + 1), "file_limit"),
    ],
    ids=[
        "duplicate-header",
        "sensitive-header",
        "formula-description",
        "date-format",
        "fractional-minor",
        "row-shape",
        "malformed-csv",
        "oversize",
    ],
)
def test_untrusted_input_is_rejected_with_closed_reasons(content, reason):
    parsed = parse_csv(content, mapping(), "USD")
    assert reason in {issue.reason for issue in parsed.issues}
    assert all(set(issue.model_dump()) == {"row", "reason"} for issue in parsed.issues)


def test_records_and_utf8_limits_and_original_identical_purchases():
    header = "date,description,amount\n"
    line = "2026-12-01,Synthetic store,-1.00\n"
    parsed = parse_csv(header + line * 100, mapping(), "USD")
    assert not parsed.issues and len(parsed.rows) == 100
    assert [row.position for row in parsed.rows] == list(range(1, 101))
    assert all(row.source_hash is None for row in parsed.rows)
    assert parse_csv(header + line * 101, mapping(), "USD").issues[0].reason == "file_limit"
    assert parse_csv("é" * MAX_BYTES, mapping(), "USD").issues[0].reason == "file_limit"


def test_source_reference_is_hashed_currency_is_explicit_and_mapping_distinct():
    content = "date,description,amount,currency,id\n2026-12-01,Store,-1.00,USD,synth-id\n"
    parsed = parse_csv(content, mapping(source_id_column="id", currency_column="currency"), "USD")
    assert len(parsed.rows[0].source_hash) == 64
    assert "synth-id" not in repr(parsed.rows[0])
    assert (
        parse_csv(content, mapping(currency_column="currency"), "EUR").issues[0].reason
        == "invalid_currency"
    )
    with pytest.raises(ValueError):
        mapping(amount_column="date")


async def test_stream_limit_precedes_json_decode_or_authentication():
    app = FastAPI()
    app.include_router(router)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            "/api/v1/manual/csv/preview", content=b"x" * (MAX_BYTES * 6 + 16385)
        )
    assert response.status_code == 413
    assert "x" * 20 not in response.text


@pytest.mark.parametrize(
    "source",
    ["000-00-0000", "0000000000000000", "=sensitive_formula", " "],
    ids=["ssn-shape", "account-shape", "formula-shape", "blank"],
)
def test_forbidden_source_id_is_not_hashed_or_echoed(source):
    parsed = parse_csv(
        "date,description,amount,id\n2026-12-01,Synthetic shop,-1.00," + source + "\n",
        mapping(source_id_column="id"),
        "USD",
    )
    assert not parsed.rows
    assert parsed.issues[0].reason == "invalid_source_id"
    if source.strip():
        assert source.strip() not in parsed.issues[0].model_dump_json()


def test_router_schema_references_real_typed_contracts():
    app = FastAPI()
    app.include_router(router)
    document = app.openapi()
    assert set(document["paths"]) == {
        "/api/v1/manual/accounts",
        "/api/v1/manual/csv/preview",
        "/api/v1/manual/csv/confirm",
    }
    assert document["paths"]["/api/v1/manual/csv/confirm"]["post"]["requestBody"]["content"][
        "application/json"
    ]["schema"]["$ref"].endswith("/CsvConfirmRequest")
    assert (
        "manual"
        in document["components"]["schemas"]["AccountView"]["properties"]["provider"]["enum"]
    )


@pytest.mark.parametrize(
    "header,value",
    [
        ("unused", "000-00-0000"),
        ("unused", "0000000000000000"),
        ("Social Security Number", "000000000"),
        ("Social Security No", "000000000"),
    ],
    ids=["unmapped-ssn", "unmapped-account", "named-social-number", "named-social-no"],
)
def test_prohibited_values_in_unmapped_columns_are_rejected_without_echo(header, value):
    parsed = parse_csv(
        "date,description,amount," + header + "\n2026-12-01,Synthetic,-1.00," + value + "\n",
        mapping(),
        "USD",
    )
    assert not parsed.rows
    assert [issue.reason for issue in parsed.issues] == ["sensitive_field"]
    assert value not in repr(parsed)


def test_ordinary_unmapped_columns_do_not_restrict_exact_large_financial_amounts():
    parsed = parse_csv(
        "date,description,amount,unused\n2026-12-01,Synthetic,-90071992547409.93,ordinary metadata\n",
        mapping(),
        "USD",
    )
    assert not parsed.issues
    assert parsed.rows[0].facts.normalized().amount_minor == -9007199254740993
