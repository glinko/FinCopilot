"""One synthetic tenant_user across native email confirmation on the owned L1 stand.

The parent binds the actor to the current run and verified issuer state. This
adapter accepts no browser SQL, tenant selection, credentials or contact data.
"""

import re
from uuid import UUID, uuid4


class ContactMembershipError(Exception):
    pass


def _require(condition):
    if not condition:
        raise ContactMembershipError("Owned membership proof unavailable") from None


def _identifier(value):
    try:
        _require(type(value) is str and str(UUID(value)) == value and UUID(value).int != 0)
        return value
    except ValueError:
        _require(False)


class ContactMembership:
    def __init__(self, compose, nonce, run_id):
        _require(callable(compose) and type(nonce) is str and re.fullmatch("[a-f0-9]{32}", nonce))
        self._compose = compose
        self._nonce = nonce
        self._run = _identifier(run_id)
        self._member = str(uuid4())
        self._binding = None
        self._stamp = None
        self._active = False
        self.verified = False

    def begin(self, actor_handle, subject, local_user_id, tenant_id):
        _require(self._binding is None)
        self._binding = tuple(
            _identifier(v) for v in (actor_handle, subject, local_user_id, tenant_id)
        )
        # An interrupted reply can occur after COMMIT. Retain cleanup custody.
        self._active = True
        result = self._execute("begin")
        match = re.fullmatch(r"([0-9]{1,10}:[1-9][0-9]{0,9})\nP242_BEGIN_OK", result)
        _require(match)
        self._stamp = match[1]
        return {"ok": True, "prepared": True}

    def finish(self, actor_handle, subject, local_user_id, tenant_id):
        _require(self._active and self._stamp is not None)
        _require(
            tuple(_identifier(v) for v in (actor_handle, subject, local_user_id, tenant_id))
            == self._binding
        )
        _require(self._execute("finish") == "P242_FINISH_OK")
        self._active = False
        self.verified = True
        return {
            "ok": True,
            "membership_preserved": True,
            "financial_authority_absent": True,
            "cleaned": True,
        }

    def close(self):
        if self._active:
            _require(self._execute("close") == "P242_CLOSE_OK")
            self._active = False

    def _execute(self, phase):
        try:
            result = self._compose(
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
                stdin=self._statement(phase),
            )
            _require(type(result) is str and len(result) <= 80)
            return result.strip()
        except Exception:
            _require(False)

    def _statement(self, phase):
        _require(phase in ("begin", "finish", "close"))
        _, subject, user, tenant = self._binding
        prefix = f"""
BEGIN;
DO $owned_contact$
DECLARE guard infra.environment_guard;
 customer uuid := '{user}'; organization uuid := '{tenant}'; fixture uuid := '{self._member}';
BEGIN
 IF session_user<>'fincopilot_migrator' OR current_user<>'fincopilot_migrator'
  OR current_database()<>'fincopilot_demo'
  OR EXISTS(SELECT 1 FROM pg_roles WHERE rolname=current_user AND (rolsuper OR rolbypassrls))
 THEN RAISE EXCEPTION 'Owned operator unavailable'; END IF;
 guard=app.platform_management_environment();
 IF (guard.environment,guard.data_mode,guard.project,guard.instance_id)
  IS DISTINCT FROM ('development','synthetic','fincopilot-dev','{self._nonce}')
 THEN RAISE EXCEPTION 'Owned instance unavailable'; END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('contact-membership:{self._run}',0));
 PERFORM 1 FROM app.tenants WHERE id=organization AND slug='fincopilot' AND status='active' FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Owned tenant unavailable'; END IF;
 PERFORM 1 FROM app.users WHERE id=customer AND oidc_subject='{subject}'
  AND oidc_issuer='http://localhost:18080/realms/fincopilot-dev' FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Owned subject unavailable'; END IF;
 PERFORM 1 FROM app.tenant_memberships WHERE user_id=customer FOR UPDATE;
"""
        empty = """
 IF EXISTS(SELECT 1 FROM app.tenant_memberships WHERE user_id=customer)
 THEN RAISE EXCEPTION 'Unexpected membership'; END IF;
"""
        financial = """
 IF EXISTS(SELECT 1 FROM app.memberships WHERE user_id=customer)
  OR EXISTS(SELECT 1 FROM app.workspaces WHERE owner_user_id=customer)
  OR EXISTS(SELECT 1 FROM app.consents WHERE grantor_user_id=customer)
  OR EXISTS(SELECT 1 FROM app.business_projections WHERE customer IN (recipient_id,grantor_id))
  OR EXISTS(SELECT 1 FROM app.staff_analysis_delegations WHERE customer IN (recipient_id,customer_id,grantor_id))
  OR EXISTS(SELECT 1 FROM app.staff_analysis_source_rights WHERE customer_id=customer)
  OR EXISTS(SELECT 1 FROM app.analytics_job_grants WHERE authorizer_id=customer)
  OR EXISTS(SELECT 1 FROM app.platform_management_grants WHERE user_id=customer)
 THEN RAISE EXCEPTION 'Unexpected authority'; END IF;
"""
        stamp = """SELECT m.xmin::text||':'||t.version::text
 FROM app.tenant_memberships m JOIN app.tenants t ON t.id=m.tenant_id"""
        marker = ""
        if phase == "begin":
            body = (
                empty
                + """
 INSERT INTO app.tenant_memberships(id,tenant_id,user_id,role)
 VALUES(fixture,organization,customer,'tenant_user');
"""
            )
            marker = f"""{stamp} WHERE m.id='{self._member}' AND m.user_id='{user}'
 AND m.tenant_id='{tenant}' AND m.role='tenant_user' AND m.version=1 AND m.status='active';"""
        else:
            body = ""
            if self._stamp is not None:
                # xmin detects a delete/reinsert even when role and version match.
                body = f"""
 IF EXISTS(SELECT 1 FROM app.tenant_memberships WHERE id=fixture)
  AND ({stamp} WHERE m.id=fixture) IS DISTINCT FROM '{self._stamp}'
 THEN RAISE EXCEPTION 'Membership changed'; END IF;
"""
            body += """
 DELETE FROM app.tenant_memberships WHERE id=fixture AND user_id=customer
  AND tenant_id=organization AND role='tenant_user' AND version=1 AND status='active';
"""
            if phase == "finish":
                body += " IF NOT FOUND THEN RAISE EXCEPTION 'Missing fixture'; END IF;\n"
            body += empty
        return (
            prefix
            + financial
            + body
            + financial
            + f"""
END $owned_contact$;
{marker}
COMMIT;
SELECT 'P242_{phase.upper()}_OK';
"""
        )
