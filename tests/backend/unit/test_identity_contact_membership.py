"""Private synthetic membership adapter tests. No VM or database access."""

import importlib.util
from pathlib import Path
from uuid import uuid4

import pytest

SPEC = importlib.util.spec_from_file_location(
    "owned_contact_membership",
    Path(__file__).resolve().parents[3] / "scripts/identity-contact-membership.py",
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
ERROR = MODULE.ContactMembershipError
NONCE = "a" * 32
RUN = str(uuid4())
BINDING = tuple(str(uuid4()) for _ in range(4))
PREPARED = "127:3\nP242_BEGIN_OK\n"


def fixture(*responses):
    calls = []
    replies = iter(responses)

    def compose(*args, stdin):
        calls.append((args, stdin))
        reply = next(replies)
        if isinstance(reply, Exception):
            raise reply
        return reply

    return MODULE.ContactMembership(compose, NONCE, RUN), calls


def test_guarded_single_contact_fixture_and_opaque_receipts():
    proof, calls = fixture(PREPARED, "P242_FINISH_OK\n")
    assert not proof.verified
    with pytest.raises(ERROR):
        proof.finish(*BINDING)
    assert proof.begin(*BINDING) == {"ok": True, "prepared": True}
    assert not proof.verified
    with pytest.raises(ERROR):
        proof.begin(*BINDING)
    assert proof.finish(*BINDING) == {
        "ok": True,
        "membership_preserved": True,
        "financial_authority_absent": True,
        "cleaned": True,
    }
    assert proof.verified
    proof.close()
    with pytest.raises(ERROR):
        proof.finish(*BINDING)
    assert len(calls) == 2
    for args, sql in calls:
        assert args[:8] == (
            "exec",
            "-T",
            "postgres",
            "psql",
            "-U",
            "fincopilot_migrator",
            "-d",
            "fincopilot_demo",
        )
        assert {"ON_ERROR_STOP=1", "VERBOSITY=sqlstate", "SHOW_CONTEXT=never"} <= set(args)
        assert not any(value in str(args) for value in (*BINDING, NONCE, RUN))
        for marker in (
            "current_database()<>'fincopilot_demo'",
            "rolsuper OR rolbypassrls",
            "app.platform_management_environment()",
            "'development','synthetic','fincopilot-dev'",
            NONCE,
            RUN,
            "oidc_subject=",
            "oidc_issuer=",
            "slug='fincopilot'",
            *BINDING[1:],
        ):
            assert marker in sql
        for table in (
            "memberships",
            "workspaces",
            "consents",
            "business_projections",
            "staff_analysis_delegations",
            "staff_analysis_source_rights",
            "analytics_job_grants",
            "platform_management_grants",
        ):
            assert sql.count(f"FROM app.{table} ") == 2
        assert sql.index("COMMIT;") < sql.index("SELECT 'P242_")
    start, finish = (call[1] for call in calls)
    assert start.index("Unexpected membership") < start.index("INSERT INTO app.tenant_memberships")
    assert "DELETE FROM" not in start
    assert "INSERT INTO" not in finish
    assert finish.count("DELETE FROM") == 1
    assert "m.xmin::text" in start and "m.xmin::text" in finish
    assert finish.index("IS DISTINCT FROM '127:3'") < finish.index("DELETE FROM")
    assert "id=fixture AND user_id=customer" in finish
    assert (
        "tenant_id=organization AND role='tenant_user' AND version=1 AND status='active'" in finish
    )
    assert "IF NOT FOUND THEN RAISE EXCEPTION 'Missing fixture'" in finish


@pytest.mark.parametrize("index", range(4))
def test_reject_cross_actor_and_sql_inputs(index):
    proof, calls = fixture(PREPARED, "P242_CLOSE_OK")
    wrong = list(BINDING)
    wrong[index] = "'; SELECT 1; --"
    with pytest.raises(ERROR):
        proof.begin(*wrong)
    assert not calls
    proof.begin(*BINDING)
    wrong[index] = str(uuid4())
    with pytest.raises(ERROR):
        proof.finish(*wrong)
    assert len(calls) == 1
    proof.close()
    assert not proof.verified
    assert "IS DISTINCT FROM '127:3'" in calls[-1][1]


@pytest.mark.parametrize("bad", [None, "", "A" * 32, "a" * 33, "';--"])
def test_invalid_instance_and_run(bad):
    with pytest.raises(ERROR):
        MODULE.ContactMembership(print, bad, RUN)
    with pytest.raises(ERROR):
        MODULE.ContactMembership(print, NONCE, bad)


@pytest.mark.parametrize(
    "bad",
    [
        None,
        True,
        "P242_BEGIN_OK",
        "127:3",
        "127:0\nP242_BEGIN_OK",
        "127:3\nP242_BEGIN_OK\nextra",
        RuntimeError(BINDING[2]),
    ],
)
def test_lost_begin_reply_keeps_only_cleanup_custody(bad):
    proof, calls = fixture(bad, "P242_CLOSE_OK")
    with pytest.raises(ERROR) as failure:
        proof.begin(*BINDING)
    assert BINDING[2] not in str(failure.value)
    with pytest.raises(ERROR):
        proof.finish(*BINDING)
    proof.close()
    proof.close()
    assert not proof.verified and len(calls) == 2
    assert "DELETE FROM app.tenant_memberships WHERE id=fixture AND user_id=customer" in calls[1][1]


def test_failed_commit_or_cleanup_is_not_verification():
    proof, calls = fixture(PREPARED, "P242_CLOSE_OK", RuntimeError(BINDING[2]))
    proof.begin(*BINDING)
    with pytest.raises(ERROR):
        proof.finish(*BINDING)
    with pytest.raises(ERROR) as failure:
        proof.close()
    assert BINDING[2] not in str(failure.value)
    assert not proof.verified and len(calls) == 3
