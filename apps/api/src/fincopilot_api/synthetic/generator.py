"""Versioned, integer-only source generator. Never imports evaluation labels."""
import calendar
import hashlib
from dataclasses import dataclass, replace
from datetime import date, datetime, timezone
from typing import Literal
from uuid import uuid5

from fincopilot_financial_domain.models import (
    AccountInput,
    BalanceInput,
    Ownership,
    SourceFacts,
    Usage,
)
from fincopilot_financial_domain.money import Money

from fincopilot_api.providers.contracts import ProviderBalance, ProviderTransaction
from fincopilot_api.synthetic.contracts import (
    ConnectionSpec,
    Dataset,
    DatasetConfig,
    NamespaceFixture,
    RevisionDelivery,
)
from fincopilot_api.synthetic.personas import PERSONAS


@dataclass(frozen=True, slots=True)
class EventRecord:
    """Construction reference stays internal; public external IDs are opaque."""
    connection_key: str
    reference: str
    row: ProviderTransaction


def month_start(reference: date, offset: int) -> date:
    absolute = reference.year * 12 + reference.month - 1 + offset
    year, month = divmod(absolute, 12)
    return date(year, month + 1, 1)


def _jitter(config: DatasetConfig, label: str, bound: int) -> int:
    raw = hashlib.sha256((str(config.dataset_id) + ":" + label).encode()).digest()
    return int.from_bytes(raw[:8], "big") % bound


def _build(config: DatasetConfig) -> tuple[dict[str, tuple[AccountInput, ...]], tuple[EventRecord, ...], tuple[RevisionDelivery, ...]]:
    persona = PERSONAS[config.persona]
    accounts: dict[str, tuple[AccountInput, ...]] = {}
    records: list[EventRecord] = []
    deliveries: list[RevisionDelivery] = []
    first_connection = persona.connection_workspaces[0][0]
    for key, workspace_key in persona.connection_workspaces:
        workspace = next(w for w in persona.workspaces if w.key == workspace_key)
        business = workspace.type == "business"
        ownership: Ownership = "business" if business else "joint" if workspace.type == "household" else "individual"
        # Usage does not determine economic purpose; deliberate wrong-account rows below.
        usage: Usage = "business" if business else "personal"
        values = [AccountInput("cash", "Sample Operating Account", "USD", 2, "checking", ownership, usage)]
        if key == first_connection:
            values.extend((AccountInput("reserve", "Sample Reserve", "USD", 2, "savings", ownership, usage),
                AccountInput("card", "Sample Credit Account", "USD", 2, "credit_card", ownership, usage),
                AccountInput("euro", "Sample Euro Account", "EUR", 2, "checking", ownership, usage)))
            if config.persona == "financial_stress":
                values.append(AccountInput("loan", "Sample Loan", "USD", 2, "loan", ownership, usage))
        if config.persona == "small_business" and business:
            values.append(AccountInput("loan", "Sample LLC Loan", "USD", 2, "loan", "business", "business"))
        accounts[key] = tuple(values)

    def add(connection: str, account: str, ref: str, index: int, day: int, amount: int,
            merchant: str | None = "Sample Market", status: Literal["pending", "posted", "removed"] = "posted") -> ProviderTransaction:
        start = month_start(config.reference_date, index - config.months + 1)
        maximum = min(calendar.monthrange(start.year, start.month)[1],
            config.reference_date.day if start.year == config.reference_date.year and start.month == config.reference_date.month else 31)
        when = start.replace(day=min(day, maximum))
        currency = next(a.currency for a in accounts[connection] if a.external_id == account)
        facts = SourceFacts(Money(amount, currency, 2), "debit_negative", when, status, merchant)
        external = uuid5(config.dataset_id, f"{connection}:{account}:{ref}:{index}").hex
        row = ProviderTransaction(account, external, facts)
        records.append(EventRecord(connection, ref, row))
        return row

    for index in range(config.months):
        current_month = month_start(config.reference_date, index - config.months + 1).month
        for key, workspace_key in persona.connection_workspaces:
            business = next(w.type for w in persona.workspaces if w.key == workspace_key) == "business"
            family_private = config.persona == "family" and key != "household"
            income = config.income_minor
            if config.persona == "freelancer":
                income = income * (40 + _jitter(config, f"receipts:{index}:{key}", 141)) // 100
                if index % 5 == 2:
                    income = 0
            if config.persona == "financial_stress":
                income = income * 45 // 100
            if config.persona == "family" and key == "household":
                add(key, "cash", "salary_a", index, 2, income, "Sample Employer A")
                add(key, "cash", "salary_b", index, 3, income * 3 // 4, "Sample Employer B")
            elif income and not family_private:
                add(key, "cash", "receipts" if business or config.persona == "freelancer" else "salary", index, 2, income, "Sample Counterparty")
            if family_private:
                add(key, "cash", "private_spend", index, 12, -6000, "Sample Personal Store")
            else:
                add(key, "cash", "operating" if business else "housing", index, 5, -(config.expense_minor * (60 if business else 70) // 100), "Sample Premises")
                seasonal = config.expense_minor * (25 if current_month in {11, 12} else 20) // 100
                add(key, "cash", "supplies" if business else "groceries", index, 12, -seasonal, "Sample Shared Merchant")
            add(key, "cash", "subscription", index, 15, -(1500 if index < config.months // 2 else 1800), "Sample Cloud")
            if config.persona == "family" and key == "household":
                add(key, "cash", "childcare", index, 18, -35000, "Sample Childcare")
                add(key, "cash", "vehicle", index, 19, -18000, "Sample Vehicle Service")
            if config.persona == "multiple_businesses" and business:
                add(key, "cash", "shared_merchant", index, 19, -4321, "Sample Common Supplier")
        if config.persona == "family":
            for private_key, amount in (("private_a", 10000), ("private_b", 12000)):
                add("household", "cash", "household_funding_out_" + private_key, index, 6,
                    -amount, "Sample Household Transfer")
                add(private_key, "cash", "household_funding_in", index, 6,
                    amount, "Sample Household Transfer")
        reserve_transfer = max(1, config.expense_minor // 1000) if config.persona == "financial_stress" else 12000
        add(first_connection, "cash", "reserve_out", index, 8, -reserve_transfer, "Sample Reserve Transfer")
        add(first_connection, "reserve", "reserve_in", index, 8, reserve_transfer, "Sample Reserve Transfer")
        card_spend = 12000 if config.persona == "financial_stress" else 15000
        card_repay = 5000 if config.persona == "financial_stress" else card_spend
        add(first_connection, "card", "card_purchase", index, 10, -card_spend, "Sample Card Merchant")
        add(first_connection, "cash", "card_repay_cash", index, 20, -card_repay, "Sample Card Payment")
        add(first_connection, "card", "card_repay_card", index, 20, card_repay, "Sample Card Payment")
        add(first_connection, "euro", "euro_fee", index, 16, -1000, "Sample Euro Service")
        if config.persona in {"freelancer", "small_business", "multiple_businesses"}:
            target = "business_a" if config.persona == "multiple_businesses" else "business"
            add(first_connection, "cash", "owner_contribution_out", index, 9, -20000, "Sample Owner Contribution")
            add(target, "cash", "owner_contribution_in", index, 9, 20000, "Sample Owner Contribution")
            add(target, "cash", "owner_distribution_out", index, 23, -10000, "Sample Owner Distribution")
            add(first_connection, "cash", "owner_distribution_in", index, 23, 10000, "Sample Owner Distribution")
        if config.persona == "freelancer":
            add("personal", "cash", "mixed_purchase", index, 17, -10001, "Sample Mixed Store")
            add("personal", "cash", "business_wrong_source", index, 18, -9500, "Sample Studio Supplier")
            add("business", "cash", "personal_wrong_source", index, 19, -3500, "Sample Personal Merchant")
        if config.persona == "small_business":
            if index == 0:
                add("business", "cash", "loan_draw_cash", index, 4, 500000, "Sample Financing")
                add("business", "loan", "loan_draw_debt", index, 4, -500000, "Sample Financing")
            add("business", "cash", "loan_repay_cash", index, 22, -15000, "Sample Loan Payment")
            add("business", "loan", "loan_repay_debt", index, 22, 15000, "Sample Loan Payment")
        if config.persona == "financial_stress":
            add(first_connection, "cash", "loan_repay_cash", index, 22, -8000, "Sample Loan Payment")
            add(first_connection, "loan", "loan_repay_debt", index, 22, 8000, "Sample Loan Payment")
        if config.persona == "multiple_businesses":
            add("business_a", "cash", "intercompany_out", index, 21, -11000, "Sample Intercompany Advance")
            add("business_b", "cash", "intercompany_in", index, 21, 11000, "Sample Intercompany Advance")
    index = config.months - 1
    add(first_connection, "cash", "shock", index, 24, -100000, "Sample Emergency Repair")
    add(first_connection, "cash", "refund", index, 25, 2500, "Sample Market")
    add(first_connection, "cash", "uncertain_a", index, 26, -777, "Sample Same Merchant")
    add(first_connection, "cash", "uncertain_b", index, 26, -777, "Sample Same Merchant")
    add(first_connection, "cash", "pending_only", index, 28, -2345, None, "pending")
    row = add(first_connection, "cash", "pending_to_posted", index, 27, -1234)
    deliveries.append(RevisionDelivery(row.account_id, row.external_id, (replace(row.facts, status="pending"), row.facts)))
    row = add(first_connection, "cash", "corrected", index, 27, -1334)
    deliveries.append(RevisionDelivery(row.account_id, row.external_id, (replace(row.facts, source_amount=Money(-1234, "USD", 2)), row.facts)))
    row = add(first_connection, "cash", "removed", index, 27, -876, status="removed")
    deliveries.append(RevisionDelivery(row.account_id, row.external_id, (replace(row.facts, status="posted"), row.facts)))
    row = add(first_connection, "cash", "retry", index, 28, -654)
    deliveries.append(RevisionDelivery(row.account_id, row.external_id, (row.facts, row.facts)))
    return accounts, tuple(records), tuple(deliveries)


def generate(config: DatasetConfig) -> Dataset:
    if not isinstance(config, DatasetConfig):
        raise ValueError("Validated synthetic configuration required")
    accounts, records, deliveries = _build(config)
    observed = datetime.combine(config.reference_date, datetime.min.time(), tzinfo=timezone.utc)
    connections: list[ConnectionSpec] = []
    for key, workspace_key in PERSONAS[config.persona].connection_workspaces:
        rows = tuple(sorted((e.row for e in records if e.connection_key == key),
            key=lambda row: (row.facts.transaction_date, row.account_id, row.external_id)))
        if len(rows) > 1000:
            raise ValueError("Generated connection exceeds accepted importer bound")
        openings: list[tuple[str, Money]] = []
        balances: list[ProviderBalance] = []
        for index, account in enumerate(accounts[key]):
            if account.account_type in {"credit_card", "loan"}:
                opening = -250000 if config.persona == "financial_stress" else -30000
                if account.account_type == "loan":
                    opening = -200000 if config.persona == "financial_stress" else 0
            else:
                if config.persona == "financial_stress":
                    # USD reserves are bounded against the USD expense parameter.
                    # EUR has its own 1000-minor monthly fee; no FX is inferred.
                    opening = 100 if account.currency == "EUR" else max(
                        1, config.expense_minor // (100 if account.external_id == "reserve" else 20))
                else:
                    opening = 70000 if account.currency == "EUR" else config.income_minor * 2
            openings.append((account.external_id, Money(opening, account.currency, 2)))
            current = opening + sum(row.facts.normalized().amount_minor for row in rows
                if row.account_id == account.external_id and row.facts.status == "posted")
            money = Money(current, account.currency, 2)
            liability = account.account_type in {"credit_card", "loan"}
            limit = Money(500000, account.currency, 2) if account.account_type == "credit_card" else None
            credit = Money(max(0, 500000 + current), account.currency, 2) if limit else None
            available = None if liability or index == 0 else money
            balances.append(ProviderBalance(account.external_id, f"synthetic-{config.dataset_id.hex}-{key}-{account.external_id}",
                BalanceInput(money, available, limit, credit, observed)))
        own_deliveries = tuple(d for d in deliveries if any(t.external_id == d.external_id for t in rows))
        connections.append(ConnectionSpec(key, workspace_key, accounts[key], tuple(balances), rows, tuple(openings), own_deliveries))
    fixtures = (NamespaceFixture("first_party", "configuration_a", "member_a", ("first_party",)),
        NamespaceFixture("independent", "configuration_b", "member_b", ("independent",)),
        NamespaceFixture("first_party", "configuration_a", "dual_member", ("first_party", "independent")),
        NamespaceFixture("independent", "configuration_b", "dual_member", ("first_party", "independent")))
    return Dataset(config, config.dataset_id, month_start(config.reference_date, 1 - config.months),
        config.reference_date, observed, PERSONAS[config.persona].workspaces, tuple(connections), fixtures)
