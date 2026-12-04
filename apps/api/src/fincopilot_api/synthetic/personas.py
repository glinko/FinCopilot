"""Six fictional source configurations, without economic/tax classification labels."""
from dataclasses import dataclass

from fincopilot_api.synthetic.contracts import WorkspaceSpec


@dataclass(frozen=True, slots=True)
class Persona:
    workspaces: tuple[WorkspaceSpec, ...]
    connection_workspaces: tuple[tuple[str, str], ...]


PERSONAS = {
    "salaried": Persona((WorkspaceSpec("personal", "Sample Employee", "personal"),), (("personal", "personal"),)),
    "family": Persona((WorkspaceSpec("household", "Sample Household", "household"),
        WorkspaceSpec("private_a", "Sample Private A", "personal"), WorkspaceSpec("private_b", "Sample Private B", "personal")),
        (("household", "household"), ("private_a", "private_a"), ("private_b", "private_b"))),
    "freelancer": Persona((WorkspaceSpec("personal", "Sample Freelancer Personal", "personal"),
        WorkspaceSpec("business", "Sample Studio", "business", "sole_proprietorship")),
        (("personal", "personal"), ("business", "business"))),
    "small_business": Persona((WorkspaceSpec("personal", "Sample Owner Personal", "personal"),
        WorkspaceSpec("business", "Sample Workshop LLC", "business", "llc")),
        (("personal", "personal"), ("business", "business"))),
    "financial_stress": Persona((WorkspaceSpec("personal", "Sample Low Reserve", "personal"),), (("personal", "personal"),)),
    "multiple_businesses": Persona((WorkspaceSpec("personal", "Sample Owner", "personal"),
        WorkspaceSpec("business_a", "Sample North LLC", "business", "llc"),
        WorkspaceSpec("business_b", "Sample South LLC", "business", "llc")),
        (("personal", "personal"), ("business_a", "business_a"), ("business_b", "business_b"))),
}
