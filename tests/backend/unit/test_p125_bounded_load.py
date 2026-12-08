"""Bounded reference reads/config fences, without claiming native load evidence."""

import ast
import importlib.util
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

import pytest
from sqlalchemy import text

DIRECTORY = Path(__file__).resolve().parents[1] / "integration"
spec = importlib.util.spec_from_file_location(
    "p125_capacity_budget_unit", DIRECTORY / "p125_capacity_budget.py"
)
budget_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(budget_module)


def functions(**changes):
    # Execute the actual test query/config functions, avoiding unrelated global
    # PostgreSQL/BFF fixtures during small deterministic unit validation.
    names = {"reference_statement", "exact_aggregate", "protected_plan", "aggregate_budget"}
    source = ast.parse((DIRECTORY / "p125_load_cases.py").read_text())
    selected = ast.Module(
        body=[node for node in source.body if getattr(node, "name", None) in names], type_ignores=[]
    )
    namespace = {
        "text": text,
        "REFERENCE_PAGE_ROWS": budget_module.REFERENCE_PAGE_ROWS,
        "minimum_volume_bytes": budget_module.minimum_volume_bytes,
        "expected_postgres_settings": budget_module.expected_postgres_settings,
        **changes,
    }
    exec(compile(selected, "<actual-p125-query-functions>", "exec"), namespace)
    return namespace


@pytest.mark.parametrize("filtered", ["none", "first_window", "all", "mixed"])
async def test_protected_fold_exhausts_all_records_with_actual_fifty_row_statements(filtered):
    rows = []
    for i in range(151):
        status = "posted"
        current = True
        if filtered == "all" or (filtered == "first_window" and i < 50):
            status = "pending"
        elif filtered == "mixed":
            # Reconciled/removed/pending and inaccessible/missing current version
            # must neither count nor hide later candidate windows.
            status = ["posted", "pending", "removed", None][i % 4]
            current = i % 5 != 0
        rows.append(
            (UUID(int=i + 1), "USD" if i % 2 == 0 else "EUR", 2, -(100 + i), status, current)
        )
    calls = []

    class Session:
        async def execute(self, query, parameters):
            assert "LIMIT :page_size" in str(query)
            assert parameters["page_size"] == 50
            assert "app.reconciliation_current" in str(query)
            assert "WITH page AS MATERIALIZED" in str(query)
            assert "t.tenant_id=:tenant" in str(query)
            assert "LEFT JOIN LATERAL" in str(query)
            assert "IS NULL OR" not in str(query)
            assert ("AND t.id>CAST(:after AS uuid)" in str(query)) == (
                parameters["after"] is not None
            )
            calls.append(parameters)
            after = parameters["after"]
            selected = [row for row in rows if after is None or row[0] > after][
                : parameters["page_size"]
            ]
            return SimpleNamespace(all=lambda: selected)

    @asynccontextmanager
    async def transaction(*args):
        yield SimpleNamespace(session=Session(), scope=SimpleNamespace(tenant_id=UUID(int=888)))

    loaded = functions(tenant_transaction=transaction)
    result = await loaded["exact_aggregate"](
        [None, None, None, SimpleNamespace(id=UUID(int=999))], maximum=151
    )
    expected = [row for row in rows if row[4] == "posted" and row[5]]
    assert result == [
        (
            currency,
            2,
            len([r for r in expected if r[1] == currency]),
            sum(r[3] for r in expected if r[1] == currency),
        )
        for currency in ("EUR", "USD")
        if any(row[1] == currency for row in expected)
    ]
    assert len(calls) == 5 and calls[-1]["after"] == rows[-1][0]


async def test_protected_plan_uses_the_same_fifty_row_boundary():
    class Session:
        async def scalar(self, query, parameters):
            assert "EXPLAIN (FORMAT JSON)" in str(query) and "LIMIT :page_size" in str(query)
            assert parameters["page_size"] == 50
            return [{"Plan": {"Node Type": "Limit", "Plan Rows": 50, "Total Cost": 123.0}}]

    @asynccontextmanager
    async def transaction(*args):
        yield SimpleNamespace(session=Session(), scope=SimpleNamespace(tenant_id=UUID(int=888)))

    loaded = functions(tenant_transaction=transaction)
    assert await loaded["protected_plan"](
        [None, None, None, SimpleNamespace(id=UUID(int=999))]
    ) == {
        "scope": "authorized_owner_rls",
        "node_types": ["Limit"],
        "estimated_rows": 50,
        "estimated_cost": 123.0,
    }


class Engine:
    def __init__(self, settings):
        self.settings = settings

    def connect(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def execute(self, query, parameters):
        assert "current_setting(name)" in str(query)
        return SimpleNamespace(
            all=lambda: [(name, self.settings[name]) for name in parameters["names"]]
        )

    def scalar(self, query):
        assert str(query) == "SELECT count(*) FROM pg_replication_slots"
        return self.settings["replication_slots"]


def capacity():
    return {
        "baseline_database_bytes": 16586419,
        "database_bytes": 42792627,
        "projected_relation_growth_bytes": 2620620800,
        "conservative_planning_bytes": 9581588819,
    }


@pytest.mark.parametrize("model", ["conservative", "checkpoint-bounded"])
def test_volume_model_requires_actual_postgres_settings_and_sufficient_budget(model):
    settings = budget_module.expected_postgres_settings(model)
    required = budget_module.minimum_volume_bytes(capacity(), model)
    loaded = functions()
    result = loaded["aggregate_budget"](Engine(settings), capacity(), required, model)
    assert result == {
        "budget_model": model,
        "minimum_volume_bytes": required,
        "actual_postgres_settings": settings,
    }
    with pytest.raises(AssertionError):
        loaded["aggregate_budget"](Engine(settings), capacity(), required - 1, model)
    for key in settings:
        changed = {**settings, key: 1 if key == "replication_slots" else "unexpected"}
        with pytest.raises(AssertionError, match="Actual PostgreSQL settings"):
            loaded["aggregate_budget"](Engine(changed), capacity(), required, model)
