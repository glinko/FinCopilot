"""Bank-field adapters only; no calls, authorization grants, ingestion or enrichment."""

from decimal import Decimal

from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.normalization import (
    MAX_PAGE,
    NormalizationBatch,
    NormalizationContext,
    RawTransaction,
    normalize_page,
)

from fincopilot_api.providers.contracts import ProviderTransaction
from fincopilot_api.providers.quiltt import VERSION, Transaction


def _scope(context: NormalizationContext, adapter: str, environment: str) -> None:
    if (context.source.adapter, context.source.environment) != (adapter, environment):
        raise FinancialValidation("Normalization adapter scope mismatch")


def normalize_quiltt(context: NormalizationContext, rows: object) -> NormalizationBatch:
    """Current selected GraphQL bank fields; FinGoal never supplies bank facts."""
    _scope(context, "quiltt", "sandbox")
    if not isinstance(rows, (tuple, list)) or len(rows) > MAX_PAGE:
        return normalize_page(context, None)
    selected: list[RawTransaction | None] = []
    for item in rows:
        if isinstance(item, Transaction):
            bank = {
                "id": item.id,
                "account": {"id": item.account.id},
                "amount": item.amount,
                "currencyCode": item.currency_code,
                "date": item.date,
                "entryType": item.entry_type,
                "status": item.status,
                "provider": item.provider,
                "description": item.description,
            }
        elif type(item) is dict:
            bank = item
        else:
            selected.append(None)
            continue
        account = bank.get("account")
        external_account = account.get("id") if type(account) is dict else None
        amount = bank.get("amount")
        # The GraphQL JSON numeric scalar is decoded exactly by the transport.
        # String decimals are supported by the common core, not this wire shape.
        if type(amount) not in (int, Decimal):
            amount = None
        entry = bank.get("entryType")
        status = bank.get("status")
        selected.append(
            RawTransaction(
                external_id=bank.get("id"),
                external_account_id=external_account,
                amount=amount,
                currency=bank.get("currencyCode"),
                transaction_date=bank.get("date"),
                status="pending"
                if status == "PENDING"
                else "posted"
                if status == "POSTED"
                else None,
                entry_type="debit"
                if entry == "DEBIT"
                else "credit"
                if entry == "CREDIT"
                else "unknown",
                source_sign="debit_negative",
                amount_unit="major",
                schema_version=f"quiltt/{VERSION}",
                description=bank.get("description"),
                upstream_provider=bank.get("provider"),
            )
        )
    return normalize_page(context, selected)


def normalize_mock(context: NormalizationContext, rows: object) -> NormalizationBatch:
    """The existing Mock port already carries exact SourceFacts; never scale twice."""
    _scope(context, "mock", "synthetic")
    if not isinstance(rows, (tuple, list)) or len(rows) > MAX_PAGE:
        return normalize_page(context, None)
    selected: list[RawTransaction | None] = []
    for item in rows:
        if not isinstance(item, ProviderTransaction):
            selected.append(None)
            continue
        facts = item.facts
        value = facts.normalized().amount_minor
        selected.append(
            RawTransaction(
                external_id=item.external_id,
                external_account_id=item.account_id,
                amount=facts.source_amount.amount_minor,
                currency=facts.source_amount.currency,
                currency_exponent=facts.source_amount.currency_exponent,
                transaction_date=facts.transaction_date,
                status=facts.status,
                source_sign=facts.source_sign,
                amount_unit="minor",
                schema_version="mock/source-facts-v1",
                entry_type="debit" if value < 0 else "credit" if value > 0 else None,
                merchant_name=facts.merchant_name,
                provider_category=facts.provider_category,
                upstream_provider="mock",
            )
        )
    return normalize_page(context, selected)
