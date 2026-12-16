"""L0 protected operator contracts only; actual PostgreSQL proof is separate."""

import importlib.util
import traceback
from pathlib import Path
from uuid import uuid4

import pytest

PATH = Path(__file__).resolve().parents[3] / "scripts/customer-enrollment-control.py"
SPEC = importlib.util.spec_from_file_location("customer_enrollment_control", PATH)
CONTROL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONTROL)


def arguments(**changes):
    return {
        "nonce": "1" * 32,
        "run_id": str(uuid4()),
        "admin_subject": str(uuid4()),
        "customer_subject": str(uuid4()),
        **changes,
    }


def test_closed_operator_uses_existing_migration_identity_and_postcommit_marker():
    observed = []

    def compose(*args, stdin):
        observed.append((args, stdin))
        return "P241_BEGIN_OK\n"

    trusted = arguments()
    result = CONTROL.main("begin", compose=compose, **trusted)
    assert set(result) == {"instance_id", "run_id", "tenants"}
    assert result["instance_id"] == trusted["nonce"] and result["run_id"] == trusted["run_id"]
    assert len(result["tenants"]) == 4
    args, sql = observed[0]
    assert args == (
        "exec",
        "-T",
        "postgres",
        "psql",
        "-U",
        "fincopilot_migrator",
        "-d",
        "fincopilot_demo",
        "-XAtq",
        "-v",
        "ON_ERROR_STOP=1",
        "-v",
        "VERBOSITY=sqlstate",
        "-v",
        "SHOW_CONTEXT=never",
    )
    assert sql.index("COMMIT;") < sql.index("SELECT 'P241_BEGIN_OK'")
    assert "app.platform_management_enroll" in sql
    assert "VALUES(t.id,admin_actor,'tenant_admin')" in sql
    assert "VALUES(t.id,customer_actor" not in sql
    assert trusted["customer_subject"] in sql and "fincopilot-dev" in sql


@pytest.mark.parametrize("phase", ["unknown", "erase", "end;DELETE FROM app.users;", None])
def test_unknown_phase_never_reaches_compose(phase):
    def compose(*args, **kwargs):
        pytest.fail("Unrecognized operation reached a resource")

    with pytest.raises(CONTROL.EnrollmentControlError):
        CONTROL.main(phase, compose=compose, **arguments())


@pytest.mark.parametrize(
    "change",
    [
        {"nonce": "bad"},
        {"nonce": "G" * 32},
        {"run_id": "foreign"},
        {"admin_subject": "x';SELECT 1;--"},
        {"customer_subject": None},
        {"custody_closed": "true"},
    ],
)
def test_foreign_or_injected_descriptors_never_reach_compose(change):
    observed = []
    with pytest.raises(CONTROL.EnrollmentControlError):
        CONTROL.main(
            "begin", compose=lambda *args, **kwargs: observed.append(args), **arguments(**change)
        )
    assert observed == []


def test_same_actor_and_unconfirmed_cleanup_are_not_accepted():
    observed = []
    trusted = arguments()
    with pytest.raises(CONTROL.EnrollmentControlError):
        CONTROL.main(
            "begin",
            compose=lambda *args, **kwargs: observed.append(args),
            **{**trusted, "customer_subject": trusted["admin_subject"]},
        )
    for closed in (False, None, 1):
        with pytest.raises(CONTROL.EnrollmentControlError):
            CONTROL.main(
                "end",
                compose=lambda *args, **kwargs: observed.append(args),
                **trusted,
                custody_closed=closed,
            )
    assert observed == []


@pytest.mark.parametrize(
    "output", ["", "BEGIN\nP241_END_OK", "P241_BEGIN_OK", "P241_END_OK\nraw", None]
)
def test_uncommitted_wrong_or_extra_result_never_claims_cleanup(output):
    with pytest.raises(CONTROL.EnrollmentControlError):
        CONTROL.main(
            "end", compose=lambda *args, **kwargs: output, **arguments(), custody_closed=True
        )


def test_confirmed_end_checks_only_owned_empty_scope_and_preserves_identities():
    observed = []

    def compose(*args, stdin):
        observed.append(stdin)
        return "P241_END_OK\n"

    result = CONTROL.main("end", compose=compose, **arguments(), custody_closed=True)
    assert result == {
        "ok": True,
        "cleaned": True,
        "custody_closed": True,
        "customer_memberships": 0,
    }
    sql = observed[0]
    assert "ciphertext IS NOT NULL OR delivery_state='sending'" in sql
    assert "app.platform_management_revoke" in sql
    assert "WHERE tenant_id=ANY(ids)" in sql and "WHERE id=ANY(ids)" in sql
    for table in (
        "users",
        "accounts",
        "connections",
        "transactions",
        "consents",
        "staff_analysis_agreements",
    ):
        assert "DELETE FROM app." + table + " " not in sql
    assert "statement_timeout" not in sql and "lock_timeout" not in sql
    assert sql.index("COMMIT;") < sql.index("SELECT 'P241_END_OK'")


def test_resource_failure_is_generic_and_does_not_export_raw_operator_output():
    def compose(*args, **kwargs):
        raise RuntimeError("private-customer-enrollment-canary")

    with pytest.raises(CONTROL.EnrollmentControlError) as failure:
        CONTROL.main("begin", compose=compose, **arguments())
    formatted = "".join(traceback.TracebackException.from_exception(failure.value).format())
    assert "private-customer-enrollment-canary" not in formatted
    assert failure.value.__cause__ is None and failure.value.__suppress_context__
