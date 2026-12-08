"""Bounded, deterministic CSV parsing. No storage, clocks, I/O or floating money."""

import csv
import hashlib
import io
import re
from dataclasses import dataclass
from datetime import datetime

from fincopilot_financial_domain.models import SourceFacts
from fincopilot_financial_domain.money import Money

from fincopilot_api.manual_import_contracts import MAX_BYTES, MAX_ROWS, CsvIssue, CsvMapping


@dataclass(frozen=True, repr=False)
class ParsedRow:
    position: int
    facts: SourceFacts
    source_hash: str | None


@dataclass(frozen=True, repr=False)
class ParsedCsv:
    rows: tuple[ParsedRow, ...]
    issues: tuple[CsvIssue, ...]


SENSITIVE = re.compile(
    r"(?:ssn|socialsecurity(?:number|no)?|accountnumber|cardnumber|routingnumber|password|secret|cvv|cvc|taxid|ein)$"
)

SENSITIVE_NUMBER = re.compile(r"\b\d{3}-\d{2}-\d{4}\b|\b\d{12,19}\b")


def unsafe_text(value: str) -> bool:
    stripped = value.lstrip()
    return (
        not stripped
        or stripped[0] in "=+-@"
        or any(ord(c) < 32 and c != " " for c in value)
        or SENSITIVE_NUMBER.search(value) is not None
    )


def exact_minor(value: str, separator: str) -> int:
    """No rounding/thousands/exponent inference; exactly zero to two decimals."""
    pattern = r"-?(?:0|[1-9][0-9]{0,16})(?:" + re.escape(separator) + r"[0-9]{1,2})?"
    if not re.fullmatch(pattern, value):
        raise ValueError("invalid_amount")
    negative = value.startswith("-")
    whole, _, fraction = value.removeprefix("-").partition(separator)
    return int(whole + fraction.ljust(2, "0")) * (-1 if negative else 1)


def parse_csv(content: str, mapping: CsvMapping, currency: str) -> ParsedCsv:
    def failure(reason: str) -> ParsedCsv:
        return ParsedCsv((), (CsvIssue.model_validate({"row": None, "reason": reason}),))

    try:
        if len(content.encode("utf-8")) > MAX_BYTES:
            return failure("file_limit")
    except UnicodeError:
        return failure("invalid_csv")
    if "\0" in content:
        return failure("invalid_csv")
    try:
        reader = csv.reader(
            io.StringIO(content.removeprefix("\ufeff"), newline=""),
            delimiter=mapping.delimiter,
            strict=True,
        )
        header = next(reader)
        if (
            not 1 <= len(header) <= 20
            or len(set(header)) != len(header)
            or any(not h or len(h) > 64 or unsafe_text(h) for h in header)
        ):
            return failure("invalid_header")
        if any(SENSITIVE.search(re.sub(r"[^a-z0-9]", "", h.lower())) for h in header):
            return failure("sensitive_field")
        selected = [mapping.date_column, mapping.amount_column, mapping.description_column]
        selected += [
            v for v in (mapping.currency_column, mapping.source_id_column) if v is not None
        ]
        if not set(selected).issubset(header):
            return failure("mapping_missing")
        unused = [i for i, column in enumerate(header) if column not in selected]
        rows: list[ParsedRow] = []
        issues: list[CsvIssue] = []
        for number, cells in enumerate(reader, 1):
            if number > MAX_ROWS:
                return failure("file_limit")
            if len(cells) != len(header) or any(len(cell) > 255 for cell in cells):
                issues.append(CsvIssue(row=number, reason="invalid_row"))
                continue
            if any(SENSITIVE_NUMBER.search(cells[i]) for i in unused):
                issues.append(CsvIssue(row=number, reason="sensitive_field"))
                continue
            value = dict(zip(header, cells, strict=True))
            try:
                raw_date = value[mapping.date_column]
                try:
                    day = datetime.strptime(raw_date, mapping.date_format).date()
                    if day.strftime(mapping.date_format) != raw_date:
                        raise ValueError
                except ValueError:
                    raise ValueError("invalid_date") from None
                amount = exact_minor(value[mapping.amount_column], mapping.decimal_separator)
                if mapping.currency_column and value[mapping.currency_column] != currency:
                    raise ValueError("invalid_currency")
                description = value[mapping.description_column]
                if len(description) > 200 or unsafe_text(description):
                    raise ValueError("invalid_text")
                source = value[mapping.source_id_column] if mapping.source_id_column else None
                if source is not None and unsafe_text(source):
                    raise ValueError("invalid_source_id")
                try:
                    facts = SourceFacts(
                        Money(amount, currency, 2), mapping.sign, day, merchant_name=description
                    )
                except ValueError:
                    raise ValueError("invalid_amount") from None
                rows.append(
                    ParsedRow(
                        number,
                        facts,
                        hashlib.sha256(source.encode()).hexdigest() if source is not None else None,
                    )
                )
            except ValueError as error:
                reason = str(error)
                if reason not in {
                    "invalid_date",
                    "invalid_amount",
                    "invalid_currency",
                    "invalid_text",
                    "invalid_source_id",
                }:
                    reason = "invalid_row"
                issues.append(CsvIssue.model_validate({"row": number, "reason": reason}))
        if not rows and not issues:
            return failure("invalid_csv")
        return ParsedCsv(tuple(rows), tuple(issues))
    except (csv.Error, StopIteration, UnicodeError):
        return failure("invalid_csv")
