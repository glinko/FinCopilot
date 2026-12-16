"""Brand/enrollment upgrades must not acquire protected financial DDL custody."""

import re
from types import SimpleNamespace

import pytest
from fincopilot_api.migrations.versions import p240_0056_public_brand as brand
from fincopilot_api.migrations.versions import p241_0057_customer_enrollment as enrollment


@pytest.mark.parametrize(
    ("migration", "namespace"),
    [(brand, "public_brand_"), (enrollment, "customer_enrollment_")],
)
def test_upgrade_function_definitions_and_privileges_stay_in_new_namespace(
    monkeypatch, migration, namespace
):
    statements = []
    # Execute the real upgrade control flow and formatted ACL loops, not a copy
    # of its literal constants. No engine/DDL operation is available to this spy.
    monkeypatch.setattr(migration, "op", SimpleNamespace(execute=statements.append))
    migration.upgrade()
    assert statements and all(isinstance(statement, str) for statement in statements)
    functions = []
    for statement in statements:
        functions.extend(
            re.findall(
                r"\b(?:CREATE(?:\s+OR\s+REPLACE)?|ALTER|DROP)\s+(?:FUNCTION|PROCEDURE)"
                r"\s+([a-zA-Z_][a-zA-Z_0-9.]*)\s*\(",
                statement,
                re.IGNORECASE,
            )
        )
        functions.extend(
            re.findall(
                r"\bON\s+(?:FUNCTION|PROCEDURE)\s+([a-zA-Z_][a-zA-Z_0-9.]*)\s*\(",
                statement,
                re.IGNORECASE,
            )
        )
        assert not re.search(
            r"\b(?:DO\s+\$|pg_get_functiondef\s*\(|UPDATE\s+pg_(?:proc|authid)\b)",
            statement,
            re.IGNORECASE,
        ), "Dynamic/catalog DDL needs an explicit custody review"
    assert functions
    assert all(name.startswith("app." + namespace) for name in functions)


@pytest.mark.parametrize(
    ("migration", "namespace"),
    [(brand, "public_brand_"), (enrollment, "customer_enrollment_")],
)
def test_upgrade_existing_tables_and_function_identity_are_not_replaced(
    monkeypatch, migration, namespace
):
    statements = []
    monkeypatch.setattr(migration, "op", SimpleNamespace(execute=statements.append))
    migration.upgrade()
    sql = "\n".join(statements)
    assert not re.search(r"\bCREATE\s+OR\s+REPLACE\b|\bDROP\s+FUNCTION\b", sql, re.IGNORECASE)
    created = set(re.findall(r"\bCREATE\s+TABLE\s+([a-zA-Z_][a-zA-Z_0-9.]*)", sql, re.IGNORECASE))
    table_namespace = "customer_" if migration is enrollment else namespace
    assert created and all(name.startswith("app." + table_namespace) for name in created)
    altered = re.findall(r"\bALTER\s+TABLE\s+([a-zA-Z_][a-zA-Z_0-9.]*)", sql, re.IGNORECASE)
    assert altered
    assert set(altered) <= created
    table_privileges = re.findall(
        r"\b(?:REVOKE\s+ALL|GRANT\s+ALL)\s+ON\s+(?:TABLE\s+)?"
        r"([a-zA-Z_][a-zA-Z_0-9.]*)\s+(?:FROM|TO)\b",
        sql,
        re.IGNORECASE,
    )
    assert table_privileges
    assert set(table_privileges) <= created
