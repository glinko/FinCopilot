"""Pure direct-Sandbox bank-field selection; no acquisition or financial authority."""

from decimal import Decimal

from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.normalization import (
    MAX_PAGE,
    NormalizationBatch,
    NormalizationContext,
    RawTransaction,
    normalize_page,
)

from fincopilot_api.providers.plaid import VERSION, Transaction


def normalize_plaid(context: NormalizationContext, rows: object) -> NormalizationBatch:
    """Normalize added/modified chunks only; removal and pending links stay separate.

    The wire amount is debit-positive. No account currency, enrichment, merchant
    guess or pending-to-posted identity is substituted for an actual source field.
    A valid chunk establishes neither complete history nor deletion evidence.
    """
    if not isinstance(context, NormalizationContext) or (
        context.source.adapter,
        context.source.environment,
    ) != ("plaid", "sandbox"):
        raise FinancialValidation("Normalization adapter scope mismatch")
    if (
        not isinstance(rows, (tuple, list))
        or type(rows) not in (tuple, list)
        or len(rows) > MAX_PAGE
    ):
        return normalize_page(context, None)
    selected: list[RawTransaction | None] = []
    for item in rows:
        if isinstance(item, Transaction):
            bank = item.model_dump(mode="python", by_alias=True)
        elif type(item) is dict:
            bank = item
        else:
            selected.append(None)
            continue
        amount = bank.get("amount")
        # Only exact JSON number decoding is valid for this wire contract.
        if type(amount) not in (int, Decimal):
            amount = None
        direction = None
        if type(amount) is int or type(amount) is Decimal and amount.is_finite():
            direction = "debit" if amount > 0 else "credit" if amount < 0 else None
        pending = bank.get("pending")
        selected.append(
            RawTransaction(
                external_id=bank.get("transaction_id"),
                external_account_id=bank.get("account_id"),
                amount=amount,
                currency="unofficial"
                if bank.get("unofficial_currency_code") is not None
                else bank.get("iso_currency_code"),
                transaction_date=bank.get("date"),
                status="pending" if pending is True else "posted" if pending is False else None,
                source_sign="debit_positive",
                amount_unit="major",
                schema_version=f"plaid/{VERSION}/transactions-sync-v1",
                entry_type=direction,
                description=bank.get("name"),
                # Plaid's merchant/category/enrichment output is not a bank-fact
                # authority or a manual user classification.
                merchant_name=None,
                provider_category=None,
                authorized_date=bank.get("authorized_date"),
                authorized_at=bank.get("authorized_datetime"),
                posted_date=bank.get("date") if pending is False else None,
                posted_at=bank.get("datetime") if pending is False else None,
                upstream_provider="PLAID",
            )
        )
    return normalize_page(context, selected)
