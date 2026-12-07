"""Provider-independent category identities and a side-effect-free category projection."""

import re
from dataclasses import dataclass, field
from typing import Any

from fincopilot_financial_domain.errors import FinancialValidation


@dataclass(frozen=True, slots=True)
class Category:
    code: str
    parent: str | None
    label: str


V1 = (
    Category("activity", None, "Financial activity"),
    Category("income", "activity", "Income"),
    Category("income.salary", "income", "Salary"),
    Category("income.contractor", "income", "Contractor income"),
    Category("income.business", "income", "Business revenue"),
    Category("income.interest", "income", "Interest"),
    Category("income.other", "income", "Other income"),
    Category("expenses", "activity", "Expenses"),
    Category("expenses.housing", "expenses", "Housing"),
    Category("expenses.food", "expenses", "Food"),
    Category("expenses.food.groceries", "expenses.food", "Groceries"),
    Category("expenses.food.dining", "expenses.food", "Dining"),
    Category("expenses.transportation", "expenses", "Transportation"),
    Category("expenses.utilities", "expenses", "Utilities"),
    Category("expenses.healthcare", "expenses", "Healthcare"),
    Category("expenses.shopping", "expenses", "Shopping"),
    Category("expenses.entertainment", "expenses", "Entertainment"),
    Category("expenses.insurance", "expenses", "Insurance"),
    Category("expenses.professional_services", "expenses", "Professional services"),
    Category("expenses.software", "expenses", "Software and technology"),
    Category("expenses.equipment", "expenses", "Equipment"),
    Category("expenses.marketing", "expenses", "Marketing"),
    Category("expenses.office", "expenses", "Office expenses"),
    Category("expenses.other", "expenses", "Other expenses"),
    Category("transfers", "activity", "Transfers"),
    Category("transfers.internal", "transfers", "Internal account transfer"),
    Category("transfers.card_payment", "transfers", "Credit card payment"),
    Category("transfers.owner_contribution", "transfers", "Owner contribution"),
    Category("transfers.owner_distribution", "transfers", "Owner distribution"),
    Category("transfers.other", "transfers", "Other transfers"),
    Category("financing", "activity", "Financing"),
    Category("financing.loan_proceeds", "financing", "Loan proceeds"),
    Category("financing.principal_repayment", "financing", "Principal repayment"),
    Category("financing.fees", "financing", "Financing fees"),
    Category("adjustments", "activity", "Adjustments"),
    Category("adjustments.refund", "adjustments", "Refunds"),
    Category("adjustments.reversal", "adjustments", "Reversals"),
    Category("adjustments.correction", "adjustments", "Corrections"),
    Category("uncategorized", "activity", "Uncategorized"),
)


def validate_catalogue(categories: tuple[Category, ...]) -> dict[str, Category]:
    by_code = {c.code: c for c in categories}
    if len(by_code) != len(categories) or "uncategorized" not in by_code:
        raise FinancialValidation("Invalid category catalogue")
    for category in categories:
        if not re.fullmatch(r"[a-z][a-z0-9_.]{0,62}", category.code) or not category.label.strip():
            raise FinancialValidation("Invalid category identity")
        active = {category.code}
        parent = category.parent
        while parent is not None:
            if parent not in by_code or parent in active:
                raise FinancialValidation("Invalid category hierarchy")
            active.add(parent)
            parent = by_code[parent].parent
    return by_code


CATEGORIES = validate_catalogue(V1)


@dataclass(frozen=True, slots=True)
class CategoryProjection:
    state: str
    category_code: str
    category_label: str
    taxonomy_version: int
    source: str
    source_revision: int
    confirmed: bool = False
    needs_review: bool = True
    reason: str | None = None
    raw_label: str | None = field(default=None, repr=False)
    mapping_revision: int | None = None
    mapping_release_id: str | None = None
    source_binding: str | None = None
    source_schema: str | None = None
    route_revision: int | None = None
    decision_source_revision: int | None = None
    rule_version: str = "category-projection-v1"
    evidence_ids: tuple[str, ...] = ()
    source_alignment: str = "unknown"


def project_category(snapshot: dict[str, Any]) -> CategoryProjection:
    """Use an authorized local snapshot; never writes or performs provider requests."""
    revision = snapshot["source_revision"]
    if snapshot["taxonomy_version"] != 1 or type(revision) is not int or revision < 1:
        raise FinancialValidation("Unsupported category snapshot")

    def result(state: str, code: str = "uncategorized", **values: Any) -> CategoryProjection:
        if code not in CATEGORIES or code == "activity":
            raise FinancialValidation("Unknown category identity")
        return CategoryProjection(
            state, code, CATEGORIES[code].label, 1, source_revision=revision, **values
        )

    decision, legacy = snapshot.get("decision"), snapshot.get("legacy")
    if decision is not None:
        if decision["legacy_digest"] != snapshot["legacy_digest"]:
            return result(
                "conflict",
                source="manual",
                reason="manual_conflict",
                evidence_ids=(decision["id"],),
            )
        return result(
            "confirmed",
            decision["category_code"],
            source="user_confirmed",
            confirmed=True,
            needs_review=decision["source_revision"] != revision,
            reason="source_changed" if decision["source_revision"] != revision else None,
            evidence_ids=(decision["id"],),
            decision_source_revision=decision["source_revision"],
        )
    if legacy and legacy["category"] is not None:
        if legacy["provenance"] in {"user_confirmed", "accountant_reviewed"}:
            return result(
                "confirmed_legacy",
                source=legacy["provenance"],
                raw_label=legacy["category"],
                confirmed=True,
                needs_review=legacy["source_revision"] != revision,
                reason="source_changed"
                if legacy["source_revision"] != revision
                else "legacy_label_unmapped",
                evidence_ids=(legacy["id"],),
                decision_source_revision=legacy["source_revision"],
            )
        if legacy["provenance"] == "internal_rule" and legacy["source_revision"] == revision:
            return result(
                "unmapped",
                source="internal_rule",
                raw_label=legacy["category"],
                reason="legacy_label_unmapped",
                evidence_ids=(legacy["id"],),
            )
    candidates = snapshot.get("candidates", [])
    if snapshot.get("candidates_overflow"):
        return result("conflict", source="provider", reason="candidate_limit")
    if candidates:
        sources = {(r["binding_id"], r["schema_version"], r["route_revision"]) for r in candidates}
        labels = {(r["category"], r["mapped_code"]) for r in candidates}
        if len(sources) != 1 or len(labels) != 1:
            return result("conflict", source="provider", reason="provider_conflict")
        row = candidates[0]
        mapped = row["mapped_code"] is not None
        return result(
            "suggested" if mapped else "unmapped",
            row["mapped_code"] or "uncategorized",
            source=row["provider"],
            raw_label=row["category"],
            mapping_revision=row["mapping_revision"],
            mapping_release_id=row["mapping_release_id"],
            source_binding=row["binding_id"],
            source_schema=row["schema_version"],
            route_revision=row["route_revision"],
            reason="upstream_revision_unknown" if mapped else "unknown_provider_label",
            evidence_ids=tuple(sorted(r["id"] for r in candidates)),
        )
    return result(
        "unmapped" if snapshot.get("bank_category") is not None else "unknown",
        source="bank_provider" if snapshot.get("bank_category") is not None else "unknown",
        raw_label=snapshot.get("bank_category"),
        reason="unknown_provider_label",
    )
