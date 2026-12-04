"""Offline evaluation-only expected outcomes. Never imported by the application.

These are labeled fictional scenarios, not financial/tax algorithms or permission
grants. A business-purpose label does not assert deductibility.
"""
from dataclasses import dataclass

from fincopilot_api.synthetic.contracts import DatasetConfig
from fincopilot_api.synthetic.generator import _build
from fincopilot_api.synthetic.personas import PERSONAS
from fincopilot_financial_domain.money import Money


@dataclass(frozen=True, slots=True)
class ExpectedAllocation:
    workspace_key: str
    purpose: str
    amount: Money


@dataclass(frozen=True, slots=True)
class ExpectedTransaction:
    connection_key: str
    account_id: str
    external_id: str
    economic_type: str
    purpose: str
    allocations: tuple[ExpectedAllocation, ...]


def evaluation_truth(config: DatasetConfig) -> tuple[ExpectedTransaction, ...]:
    _, events, _ = _build(config)
    persona = PERSONAS[config.persona]
    connection_workspaces = dict(persona.connection_workspaces)
    workspace_types = {w.key: w.type for w in persona.workspaces}
    result: list[ExpectedTransaction] = []
    for event in events:
        ref, row = event.reference, event.row
        workspace = connection_workspaces[event.connection_key]
        purpose = "business" if workspace_types[workspace] == "business" else "personal"
        economic = "expense"
        if ref in {"salary", "salary_a", "salary_b", "receipts"}:
            economic = "income"
            if config.persona == "freelancer":
                purpose = "business"
        elif ref in {"reserve_in", "reserve_out"} or ref.startswith("household_funding_"):
            purpose, economic = "transfer", "transfer"
        elif ref.startswith("card_repay"):
            purpose, economic = "transfer", "credit_card_repayment"
        elif ref.startswith("owner_"):
            purpose, economic = "transfer", "owner_related"
        elif ref.startswith("loan_draw") or ref.startswith("intercompany_"):
            purpose, economic = "transfer", "financing"
        elif ref.startswith("loan_repay"):
            purpose, economic = "transfer", "financing"
        elif ref == "refund":
            economic = "refund"
        elif ref == "business_wrong_source":
            purpose = "business"
        elif ref == "personal_wrong_source":
            purpose = "personal"
        elif ref in {"pending_only", "removed"}:
            purpose, economic = "unknown", "unknown"
        if ref == "mixed_purchase":
            purpose = "mixed"
            allocations = (ExpectedAllocation("business", "business", Money(-6001, "USD", 2)),
                ExpectedAllocation("personal", "personal", Money(-4000, "USD", 2)))
        else:
            allocation_purpose = purpose if purpose in {"personal", "business"} else "unknown"
            target = "business" if ref == "business_wrong_source" else "personal" if ref == "personal_wrong_source" else workspace
            allocations = (ExpectedAllocation(target, allocation_purpose, row.facts.normalized()),)
        result.append(ExpectedTransaction(event.connection_key, row.account_id, row.external_id,
            economic, purpose, allocations))
    return tuple(result)
