"""Stable category semantics without financial-type inference or manual overwrites."""

from copy import deepcopy

import pytest
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.taxonomy import V1, Category, project_category, validate_catalogue


def snapshot():
    return {
        "taxonomy_version": 1,
        "source_revision": 1,
        "legacy_digest": "original",
        "legacy": None,
        "decision": None,
        "candidates": [],
        "candidates_overflow": False,
        "bank_category": None,
    }


def candidate(label="Restaurants", code="expenses.food.dining", binding="synthetic-source"):
    return {
        "id": "observation",
        "binding_id": binding,
        "schema_version": "synthetic-v1",
        "route_revision": 1,
        "provider": "mock",
        "category": label,
        "mapped_code": code,
        "mapping_revision": 1 if code else None,
        "mapping_release_id": "mapping" if code else None,
    }


@pytest.mark.parametrize(
    "categories",
    [
        (Category("uncategorized", None, "Unknown"), Category("uncategorized", None, "Duplicate")),
        (Category("uncategorized", "missing", "Unknown"),),
        (
            Category("uncategorized", "other", "Unknown"),
            Category("other", "uncategorized", "Cycle"),
        ),
        (Category("bad code", None, "Bad"), Category("uncategorized", None, "Unknown")),
    ],
)
def test_invalid_hierarchy_cannot_be_published(categories):
    with pytest.raises(FinancialValidation):
        validate_catalogue(categories)


def test_explicit_catalogue_is_stable_and_separate_from_economic_and_tax_types():
    codes = validate_catalogue(V1)
    assert codes["expenses.food.dining"].parent == "expenses.food"
    assert codes["transfers.card_payment"].label == "Credit card payment"
    data = snapshot()
    data["candidates"] = [candidate(code="transfers.card_payment")]
    before = deepcopy(data)
    result = project_category(data)
    assert result.category_code == "transfers.card_payment" and not result.confirmed
    assert (
        data == before
        and not hasattr(result, "economic_type")
        and not hasattr(result, "tax_review_status")
    )


@pytest.mark.parametrize("label", ["Restaurants", "restaurants", "An unknown vendor category"])
def test_no_literal_enum_or_casefold_is_guessed(label):
    data = snapshot()
    data["candidates"] = [candidate(label, None)]
    result = project_category(data)
    assert (
        result.state == "unmapped"
        and result.category_code == "uncategorized"
        and result.raw_label == label
    )


def test_mapped_suggestion_carries_policy_provenance_and_unknown_upstream_revision():
    data = snapshot()
    data["candidates"] = [candidate()]
    result = project_category(data)
    assert result.state == "suggested" and result.needs_review and not result.confirmed
    assert result.mapping_release_id == "mapping" and result.mapping_revision == 1
    assert result.source_schema == "synthetic-v1" and result.source_alignment == "unknown"


@pytest.mark.parametrize("authority", ["user_confirmed", "accountant_reviewed"])
def test_confirmed_legacy_label_survives_newer_provider_mapping(authority):
    data = snapshot()
    data["legacy"] = {
        "id": "manual",
        "category": "Private custom label",
        "source_revision": 1,
        "provenance": authority,
    }
    data["candidates"] = [candidate()]
    result = project_category(data)
    assert (
        result.confirmed
        and result.raw_label == "Private custom label"
        and result.state == "confirmed_legacy"
    )
    assert result.source == authority and not result.needs_review


def test_material_bank_change_keeps_confirmation_but_requires_re_review():
    data = snapshot()
    data["source_revision"] = 2
    data["decision"] = {
        "id": "decision",
        "source_revision": 1,
        "category_code": "expenses.equipment",
        "legacy_digest": "original",
    }
    result = project_category(data)
    assert result.confirmed and result.category_code == "expenses.equipment" and result.needs_review
    assert result.decision_source_revision == 1 and result.source_revision == 2


def test_conflicting_manual_evidence_needs_owner_resolution():
    data = snapshot()
    data["decision"] = {
        "id": "decision",
        "source_revision": 1,
        "category_code": "expenses.equipment",
        "legacy_digest": "old",
    }
    assert project_category(data).reason == "manual_conflict"
    data["decision"]["legacy_digest"] = "original"
    assert (
        project_category(data).category_code == "expenses.equipment"
        and project_category(data).confirmed
    )


@pytest.mark.parametrize("mode", ["source", "label", "overflow"])
def test_ambiguous_provider_results_do_not_choose_by_arrival_or_fake_confidence(mode):
    data = snapshot()
    data["candidates"] = [candidate(), candidate()]
    if mode == "source":
        data["candidates"][1]["binding_id"] = "another-source"
    elif mode == "label":
        data["candidates"][1]["category"] = "Different"
    else:
        data["candidates_overflow"] = True
    assert project_category(data).state == "conflict" and not project_category(data).confirmed


def test_unknown_bank_label_is_retained_without_a_false_schema_mapping():
    data = snapshot()
    data["bank_category"] = "Unverified bank label"
    result = project_category(data)
    assert (
        result.source == "bank_provider"
        and result.raw_label == "Unverified bank label"
        and result.category_code == "uncategorized"
    )
