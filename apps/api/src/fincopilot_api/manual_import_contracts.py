"""Local synthetic imports, explicit mapping and exact monetary presentation."""

from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import Field, StrictBool, StrictInt, model_validator

from fincopilot_api.contracts import ApiModel
from fincopilot_api.finance_contracts import AccountView

MAX_BYTES = 131072
MAX_ROWS = 100


class ManualAccountCreate(ApiModel):
    workspace_id: UUID
    request_id: UUID
    name: str = Field(min_length=1, max_length=100)
    currency: Literal["USD", "EUR"]
    account_type: Literal["checking", "savings", "credit_card", "loan", "other"] = "checking"
    ownership: Literal["individual", "joint", "business", "unknown"] = "unknown"
    usage: Literal["personal", "business", "mixed", "unknown"] = "unknown"


class CsvMapping(ApiModel):
    delimiter: Literal[",", ";", "\t"] = ","
    date_format: Literal["%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y"] = "%Y-%m-%d"
    decimal_separator: Literal[".", ","] = "."
    sign: Literal["debit_negative", "debit_positive"]
    date_column: str = Field(min_length=1, max_length=64)
    amount_column: str = Field(min_length=1, max_length=64)
    description_column: str = Field(min_length=1, max_length=64)
    currency_column: str | None = Field(default=None, min_length=1, max_length=64)
    source_id_column: str | None = Field(default=None, min_length=1, max_length=64)

    @model_validator(mode="after")
    def distinct_columns(self) -> "CsvMapping":
        values = [self.date_column, self.amount_column, self.description_column]
        values += [v for v in (self.currency_column, self.source_id_column) if v is not None]
        if len(set(values)) != len(values):
            raise ValueError("Select distinct columns")
        return self


class CsvPreviewRequest(ApiModel):
    account_id: UUID
    csv_text: str = Field(min_length=1, max_length=MAX_BYTES)
    mapping: CsvMapping


class CsvConfirmRequest(CsvPreviewRequest):
    request_id: UUID
    preview_digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    confirmed: StrictBool
    acknowledged_rows: list[StrictInt] = Field(default_factory=list, max_length=MAX_ROWS)


IssueReason = Literal[
    "file_limit",
    "invalid_csv",
    "invalid_header",
    "sensitive_field",
    "mapping_missing",
    "invalid_row",
    "invalid_date",
    "invalid_amount",
    "invalid_currency",
    "invalid_text",
    "invalid_source_id",
    "source_id_conflict",
]


class CsvIssue(ApiModel):
    row: int | None
    reason: IssueReason


class CsvPreviewRow(ApiModel):
    row: int
    date: date
    amount_minor: str
    currency: Literal["USD", "EUR"]
    description: str
    has_source_id: bool
    already_imported: bool = False
    possible_duplicates: list[UUID] = Field(default_factory=list, max_length=6)
    repeated_in_file: bool = False


class CsvPreview(ApiModel):
    tenant_id: UUID
    account: AccountView
    digest: str
    rows: list[CsvPreviewRow] = Field(max_length=MAX_ROWS)
    issues: list[CsvIssue] = Field(max_length=MAX_ROWS + 1)
    requires_acknowledgment: list[int] = Field(max_length=MAX_ROWS)
    source_kind: Literal["manual_csv"] = "manual_csv"


class CsvImportReceipt(ApiModel):
    tenant_id: UUID
    account_id: UUID
    request_id: UUID
    created: int
    unchanged: int
    transactions: list[UUID] = Field(max_length=MAX_ROWS)
    source_kind: Literal["manual_csv"] = "manual_csv"
