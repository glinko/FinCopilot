"""Independent bounded input checks for the manual-only economic review seam."""

from uuid import uuid4

import pytest
from fincopilot_api.economic_relationships import RelationshipDraft, RelationshipReview
from pydantic import ValidationError


def draft(**updates):
    return {
        "kind": "refund",
        "source_id": uuid4(),
        "target_id": uuid4(),
        "matched_amount_minor": "3000",
        "currency": "USD",
        "currency_exponent": 2,
        "evidence_revision": "a" * 64,
        **updates,
    }


@pytest.mark.parametrize(
    "amount",
    [
        pytest.param("0", id="zero"),
        pytest.param("-1", id="negative"),
        pytest.param("1.0", id="decimal"),
        pytest.param("01", id="leading-zero"),
        pytest.param("1e3", id="exponent"),
        pytest.param(1, id="integer-not-string"),
        pytest.param(True, id="boolean-not-string"),
        pytest.param(str(2**63), id="beyond-positive-money-bound"),
    ],
)
def test_relationship_amount_requires_exact_positive_bounded_integer_text(amount):
    with pytest.raises(ValidationError):
        RelationshipDraft.model_validate(draft(matched_amount_minor=amount))


@pytest.mark.parametrize(
    "updates",
    [
        pytest.param({"kind": "pending_posted"}, id="no-second-identity-writer"),
        pytest.param({"currency": "GBP"}, id="unsupported-currency"),
        pytest.param({"currency_exponent": 3}, id="incompatible-exponent"),
        pytest.param({"evidence_revision": "a" * 63}, id="truncated-evidence"),
        pytest.param({"evidence_revision": "G" * 64}, id="nonhex-evidence"),
        pytest.param({"auto_confirm_eligible": True}, id="no-client-auto-authority"),
        pytest.param({"verified_source_link": True}, id="no-client-proof-issuer"),
    ],
)
def test_relationship_draft_rejects_unsupported_or_client_asserted_authority(updates):
    with pytest.raises(ValidationError):
        RelationshipDraft.model_validate(draft(**updates))


def test_relationship_draft_rejects_self_link_and_retains_exact_money():
    source = uuid4()
    with pytest.raises(ValidationError):
        RelationshipDraft.model_validate(draft(source_id=source, target_id=source))
    selected = RelationshipDraft.model_validate(draft(matched_amount_minor="9007199254740993"))
    assert selected.matched_amount_minor == "9007199254740993"
    assert selected.currency == "USD" and selected.currency_exponent == 2


def test_manual_relationship_amount_uses_existing_positive_money_boundary():
    maximum = str(2**63 - 1)
    assert (
        RelationshipDraft.model_validate(draft(matched_amount_minor=maximum)).matched_amount_minor
        == maximum
    )
    values = {
        "expected_revision": 1,
        "evidence_revision": "b" * 64,
        "state": "confirmed",
        "request_id": uuid4(),
        "matched_amount_minor": maximum,
    }
    assert RelationshipReview.model_validate(values).matched_amount_minor == maximum
    with pytest.raises(ValidationError):
        RelationshipReview.model_validate({**values, "matched_amount_minor": str(2**63)})


@pytest.mark.parametrize(
    "updates",
    [
        pytest.param({"expected_revision": 0}, id="zero-revision"),
        pytest.param({"expected_revision": True}, id="boolean-revision"),
        pytest.param({"expected_revision": "1"}, id="coerced-revision"),
        pytest.param({"confirmed": "true"}, id="coerced-confirmation"),
        pytest.param({"state": "candidate"}, id="not-an-explicit-decision"),
        pytest.param({"matched_amount_minor": "0"}, id="zero-adjustment"),
    ],
)
def test_manual_review_requires_strict_cas_and_explicit_decision_shape(updates):
    with pytest.raises(ValidationError):
        RelationshipReview.model_validate(
            {
                "expected_revision": 1,
                "evidence_revision": "b" * 64,
                "state": "confirmed",
                "request_id": uuid4(),
                **updates,
            }
        )
