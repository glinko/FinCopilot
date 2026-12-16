"""Single-run native contact controls. Never grant offline access to the client."""

import importlib.util
import re
from uuid import UUID


def require(condition):
    if not condition:
        raise ValueError("Owned contact fixture state mismatch")


class ContactProof:
    def __init__(self, harness):
        self.owner = harness
        self.binding = None
        self.stage = "new"
        spec = importlib.util.spec_from_file_location(
            "owned_membership", harness.root / "scripts/identity-contact-membership.py"
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.member = module.ContactMembership(harness._compose, harness.nonce, harness._run)

    def offline(self, expected):
        # Only counts leave the isolated issuer DB. Require a real matching user
        # so a missing realm or a different database cannot prove revocation.
        subject = self.binding[1]
        nonce = self.owner.nonce
        require(str(UUID(subject)) == subject and re.fullmatch("[a-f0-9]{32}", nonce))
        self.owner._guard()
        result = self.owner._compose(
            "exec",
            "-T",
            "postgres",
            "psql",
            "-U",
            "keycloak_dev",
            "-d",
            "keycloak_dev",
            "-XAtq",
            "-v",
            "ON_ERROR_STOP=1",
            stdin=f"""BEGIN READ ONLY;
            SELECT count(s.user_session_id)
              FROM user_entity u LEFT JOIN offline_user_session s
                ON s.user_id=u.id AND s.realm_id=u.realm_id AND s.offline_flag='1'
             WHERE u.id='{subject}' AND u.realm_id='fc-{nonce}'
             GROUP BY u.id;
            COMMIT;""",
        )
        require(result.strip() == str(expected))

    def advance(self, op, row):
        h = self.owner
        handle = row["actor_handle"]
        binding = row["binding"]
        require(h._email_lifecycle and h._started and not h._finished)
        require(
            binding["run_id"] == h._run
            and binding["actor_id"] == handle
            and binding["purpose"] == "security_notice"
            and row["recipient"] in h._capture_aliases
        )
        state = h._issuer_state(row)
        require(state["ok"] is True and state["email_verified"] is True)
        current = (handle, state["subject"], state["local_user_id"], binding["tenant_id"])
        require(all(str(UUID(value)) == value for value in current))
        require(
            type(state["memberships"]) is int
            and state["memberships"] == int(op == "contact_membership_finish")
        )
        if op == "contact_offline_prepare":
            require(self.stage == "new")
            self.binding = current
            self.stage = "preparing"
            self.offline(0)
            h._admin("offline_fixture", subject=current[1], enabled=True)
            self.stage = "armed"
        elif op == "contact_membership_begin":
            require(self.stage == "armed" and self.binding == current)
            self.stage = "preparing_membership"
            h._admin("offline_fixture", subject=current[1], enabled=False)
            self.offline(1)
            require(self.member.begin(*current) == {"ok": True, "prepared": True})
            self.stage = "pending"
        elif op == "contact_membership_finish":
            require(self.stage == "pending" and self.binding == current)
            self.stage = "checking"
            self.offline(0)
            require(
                self.member.finish(*current)
                == {
                    "ok": True,
                    "membership_preserved": True,
                    "financial_authority_absent": True,
                    "cleaned": True,
                }
            )
            self.stage = "confirmed"
        else:
            require(False)
        return {"ok": True}

    def close(self):
        self.member.close()

    def after_restart(self):
        require(self.stage == "confirmed" and self.member.verified is True)
        self.offline(0)
        self.stage = "verified"
        return True
