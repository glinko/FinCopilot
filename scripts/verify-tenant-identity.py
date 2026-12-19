#!/usr/bin/env python3
"""Hosted OIDC + tenant sessions on disposable resources; never the shared realm.

Builds separate test tags. Browser canonical localhost URLs are intercepted and
forwarded only to this run's random loopback ports; production URL validation stays
fixed. Synthetic secrets stay in restricted temporary config/process pipes,
never logs or recordings.
"""

import argparse
import copy
import hashlib
import importlib.util
import json
import os
import re
import secrets
import select
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from contextlib import nullcontext
from pathlib import Path
from uuid import UUID, uuid4

SPEC = importlib.util.spec_from_file_location("stack", Path(__file__).with_name("dev-stack.py"))
S = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(S)


def closed_parent_failure(error):
    """Closed exception type/source locations; never messages, values or raw paths."""
    classes = {
        AssertionError: "AssertionError",
        AttributeError: "AttributeError",
        BrokenPipeError: "BrokenPipeError",
        ConnectionError: "ConnectionError",
        FileNotFoundError: "FileNotFoundError",
        ImportError: "ImportError",
        IndexError: "IndexError",
        KeyError: "KeyError",
        ModuleNotFoundError: "ModuleNotFoundError",
        NameError: "NameError",
        OSError: "OSError",
        PermissionError: "PermissionError",
        RuntimeError: "RuntimeError",
        TimeoutError: "TimeoutError",
        TypeError: "TypeError",
        UnboundLocalError: "UnboundLocalError",
        ValueError: "ValueError",
        json.JSONDecodeError: "JSONDecodeError",
        subprocess.CalledProcessError: "CalledProcessError",
        subprocess.TimeoutExpired: "TimeoutExpired",
    }
    filenames = (
        "verify-tenant-identity.py",
        "dev-stack.py",
        "quiltt-hosted-fixture.py",
        "quiltt-hosted-import-carrier.py",
        "quiltt-hosted-import.py",
        "identity-capture-harness.py",
        "identity-revocation-leases.py",
        "credential-revocation-fixture.py",
        "identity-issuer-restart.py",
        "identity-contact-membership.py",
        "identity-contact-proof.py",
        "customer-enrollment-bridge.py",
        "probe-identity-provider.py",
    )
    known = {
        os.path.normcase(os.path.abspath(S.ROOT / "scripts" / name)): name for name in filenames
    }
    locations = []
    trace = BaseException.__getattribute__(error, "__traceback__")
    for _ in range(64):
        if trace is None:
            break
        # Compare exact repository-local source paths without opening/reading them.
        name = known.get(os.path.normcase(os.path.abspath(trace.tb_frame.f_code.co_filename)))
        line = trace.tb_lineno
        if name is not None and type(line) is int and 1 <= line <= 100000:
            location = [name, line]
            if location not in locations:
                locations.append(location)
                locations = locations[-8:]
        trace = trace.tb_next
    return {
        "event": "identity_parent_failed",
        "exception_type": classes.get(type(error), "Other"),
        "locations": locations,
    }


def print_parent_failure(error):
    try:
        print(json.dumps(closed_parent_failure(error), sort_keys=True), flush=True)
    except Exception:
        pass  # Best-effort diagnostics can never turn a failed operation into success.


def start_identity_services(compose):
    """Wait for the isolated issuer before starting its API/browser dependants."""
    compose("up", "-d", "--wait", "--wait-timeout", "240", "keycloak", timeout=270)
    compose(
        "up",
        "--no-deps",
        "-d",
        "--wait",
        "--wait-timeout",
        "240",
        "api",
        "web",
        "gateway",
        timeout=270,
    )


def write_realm_fixture(private, realm):
    """A private host directory protects a file readable by Keycloak's UID.

    Bind-mounting this one file bypasses its host parent directory. The image's
    UID1000 must read it even when the unprivileged host operator has another UID.
    No host-wide read access is granted through the enclosing owned0700 directory.
    """
    details = private.lstat()
    if (
        not stat.S_ISDIR(details.st_mode)
        or details.st_uid != os.getuid()
        or stat.S_IMODE(details.st_mode) != 0o700
    ):
        raise S.StackError("Realm fixture requires an owned private directory.")
    path = private / "realm.json"
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w") as stream:
        json.dump(realm, stream)
        # Explicitly defeat a restrictive umask only for this authorized bind.
        os.fchmod(stream.fileno(), 0o644)
    return path


STARTUP_SERVICES = ("postgres", "redis", "keycloak", "api", "web", "gateway")
STARTUP_STATES = frozenset(
    ("created", "running", "paused", "restarting", "removing", "exited", "dead")
)


def startup_summary(inspected, project, nonce):
    """Return only closed state fields, never config, health output or logs."""
    services = {}
    if not isinstance(inspected, list) or len(inspected) > len(STARTUP_SERVICES):
        raise ValueError("Invalid startup inventory")
    for item in inspected:
        labels = (item.get("Config") or {}).get("Labels") or {}
        name = labels.get("com.docker.compose.service")
        if (
            labels.get("cv.fincopilot.test-run") != nonce
            or labels.get("com.docker.compose.project") != project
            or name not in STARTUP_SERVICES
            or name in services
        ):
            raise ValueError("Unowned startup inventory")
        state = item.get("State") or {}
        status = state.get("Status")
        health = (state.get("Health") or {}).get("Status", "none")
        code, oom = state.get("ExitCode"), state.get("OOMKilled")
        if (
            status not in STARTUP_STATES
            or health not in ("none", "starting", "healthy", "unhealthy")
            or type(code) is not int
            or not -255 <= code <= 255
            or type(oom) is not bool
        ):
            raise ValueError("Unexpected startup state")
        services[name] = {
            "service": name,
            "state": status,
            "health": health,
            "exit_code": code,
            "oom_killed": oom,
        }
    return {
        "event": "identity_startup_failed",
        "services": [
            services.get(
                name,
                {
                    "service": name,
                    "state": "absent",
                    "health": "none",
                    "exit_code": None,
                    "oom_killed": False,
                },
            )
            for name in STARTUP_SERVICES
        ],
    }


def print_startup_diagnostics(project, nonce):
    try:
        ids = S.docker(
            "ps", "-aq", "--filter", "label=com.docker.compose.project=" + project
        ).split()
        inspected = json.loads(S.docker("inspect", *ids)) if ids else []
        summary = startup_summary(inspected, project, nonce)
    except Exception:
        summary = {"event": "identity_startup_failed", "services": "unavailable"}
    try:
        print(json.dumps(summary, sort_keys=True), flush=True)
    except Exception:
        # Diagnostics are best effort; a closed stdout must not hide startup's
        # original refusal or bypass the caller's owned-resource cleanup.
        pass


def build_review_image(kind, values):
    """Bind reusable runtime images to all current production source inputs.

    Browser scripts/README changes do not force a full Next rebuild. Tests and
    typechecks run from checkout separately; no product-source drift is allowed.
    """
    source_spec = importlib.util.spec_from_file_location(
        "review_source", Path(__file__).with_name("review-source.py")
    )
    source = importlib.util.module_from_spec(source_spec)
    source_spec.loader.exec_module(source)
    digest = source.image_fingerprint(S.ROOT, kind)
    tag = "fincopilot-" + kind + "-tenant-test:dev"
    ids = S.docker("image", "ls", "-q", tag, values=values).split()
    if ids:
        image = json.loads(S.docker("image", "inspect", tag, values=values))[0]
        # Docker28.0/API1.48 cannot inspect with --platform. Verify the
        # returned platform explicitly before trusting the source label.
        if (
            image.get("Os") == "linux"
            and image.get("Architecture") == "amd64"
            and ((image.get("Config") or {}).get("Labels") or {}).get("cv.fincopilot.review-source")
            == digest
        ):
            print(
                "Reused " + kind + " review image: production source fingerprint matches.",
                flush=True,
            )
            return
    S.docker(
        "build",
        "-f",
        "apps/" + kind + "/Dockerfile",
        "--target",
        "runtime",
        "--label",
        "cv.fincopilot.review-source=" + digest,
        "-t",
        tag,
        ".",
        values=values,
        timeout=1200,
    )


def validated_capture_summary(value):
    """Only closed outcome fields may leave the private browser/capture pipes."""
    allowed = {
        "capture_alone": {"unverified_and_unenrolled"},
        "wrong_capture_scope": {"denied"},
        "tampered_action": {"rejected_without_verification"},
        "normal_verification": {"email_verified_without_membership"},
        "reused_action": {"rejected", "already_verified_without_new_membership"},
        "resend_cooldown": {"new_message_denied"},
        "old_action_after_resend": {"verified", "not_verified"},
        "another_browser": {
            "confirmation_then_verified",
            "confirmation_without_verification",
            "verified_without_confirmation",
            "not_verified",
        },
        "expired_action": {"rejected_without_verification"},
        "primary_action_page": {
            "application_today",
            "application_login",
            "application_callback",
            "application_other",
            "issuer_confirmation",
            "issuer_info",
            "issuer_login",
            "issuer_restart",
            "issuer_error",
            "issuer_other",
            "unexpected_origin",
        },
    }
    boolean_observations = {
        "primary_action_email_verified",
        "primary_action_local_admission",
    }
    transport = {
        "wrong_authority_denied",
        "smtp_wrong_password_denied",
        "unknown_alias_denied",
        "oversized_message_denied",
        "smtp_capture_sent",
        "wrong_scope_denied",
        "smtp_capture_roundtrip",
        "expired_capture_denied",
        "internal_only",
        "no_host_ports",
    }
    remaining = {
        "delay_bounded",
        "drop_unknown_no_capture",
        "failure_unavailable_no_capture",
        "rate_limit_bounded",
        "unknown_bounded_no_capture",
        "aggregate_attempt_budget_enforced",
        "concurrent_issue_bounded",
        "guess_budget_across_connections",
        "production_config_rejected_before_bind",
        "real_mode_unavailable_without_fallback",
    }
    try:
        assert isinstance(value, dict) and set(value) == {
            "passed",
            "observations",
            "transport_checks",
            "remaining_checks",
        }
        assert value["passed"] is True
        assert set(value["observations"]) == set(allowed) | boolean_observations
        assert all(value["observations"][key] in choices for key, choices in allowed.items())
        assert value["observations"]["primary_action_email_verified"] is True
        assert type(value["observations"]["primary_action_local_admission"]) is bool
        assert set(value["transport_checks"]) == transport
        assert all(value["transport_checks"][key] is True for key in transport)
        assert set(value["remaining_checks"]) == remaining
        assert all(value["remaining_checks"][key] is True for key in remaining)
    except Exception:
        raise S.StackError("Missing or unsafe owned identity capture evidence") from None
    return value


def closed_browser_failure(stderr, returncode):
    """Project structural Node failure evidence without rendering its message."""
    if type(stderr) is not str or len(stderr) > 524288:
        return {"category": "diagnostic_unavailable"}
    names = (
        "tenant-identity",
        "demo-matrix",
        "financial-accessibility",
        "identity-capture",
        "identity-failure",
        "credential-revocation",
        "contact-revocation",
        "revocation-rollback",
        "customer-enrollment",
        "public-brand",
    )
    locations = re.findall(r"[/\\](" + "|".join(names) + r")\.mjs:([0-9]{1,6}):[0-9]{1,6}", stderr)
    return {
        "category": "browser_process_failed",
        "exit_code": returncode if type(returncode) is int and -255 <= returncode <= 255 else None,
        "error_types": sorted(
            set(
                re.findall(
                    r"(?m)^(SyntaxError|TypeError|ReferenceError|TimeoutError|RangeError|Error):",
                    stderr,
                )
            )
        ),
        "node_codes": sorted(
            {
                code
                for code in ("ERR_MODULE_NOT_FOUND", "ERR_ASSERTION", "ERR_UNHANDLED_REJECTION")
                if code in stderr
            }
        ),
        "locations": [[name + ".mjs", int(line)] for name, line in dict.fromkeys(locations)][:6],
    }


def validated_customer_enrollment_summary(value):
    booleans = {
        "passed",
        "closed_denied",
        "open_customer_join",
        "invitation_captured",
        "capture_alone_unenrolled",
        "invitation_prefetch_unconsumed",
        "approval_requires_customer_confirmation",
        "exactly_once_workspace",
        "customer_admin_denied",
        "existing_member_not_rejoined",
        "browser_get_without_origin",
        "financial_isolation",
        "fixture_cleanup",
    }
    try:
        assert type(value) is dict and set(value) == booleans | {
            "scope",
            "automatic_financial_grants",
            "external_delivery_verified",
        }
        assert all(value[name] is True for name in booleans)
        assert value["scope"] == "owned-L1-customer-enrollment"
        assert (
            type(value["automatic_financial_grants"]) is int
            and value["automatic_financial_grants"] == 0
        )
        assert value["external_delivery_verified"] is False
    except Exception:
        raise S.StackError("Missing or unsafe customer enrollment evidence") from None
    return value


def read_customer_enrollment_milestone(path):
    """Read only the closed proof in this fresh owned diagnostic directory."""
    try:
        path = Path(path)
        parent = path.parent
        assert os.name == "posix" and path.is_absolute() and path.name == "customer-enrollment.json"
        directory = parent.lstat()
        assert parent.resolve() == parent and stat.S_ISDIR(directory.st_mode)
        assert directory.st_uid == os.geteuid() and stat.S_IMODE(directory.st_mode) == 0o700
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            before = os.fstat(descriptor)
            assert stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid()
            assert stat.S_IMODE(before.st_mode) == 0o600 and before.st_nlink == 1
            assert 0 < before.st_size <= 16384
            raw = os.read(descriptor, 16385)
            after = os.fstat(descriptor)
            assert len(raw) == before.st_size and len(raw) <= 16384
            assert (
                before.st_ino,
                before.st_size,
                before.st_mtime_ns,
                before.st_mode,
                before.st_uid,
                before.st_nlink,
            ) == (
                after.st_ino,
                after.st_size,
                after.st_mtime_ns,
                after.st_mode,
                after.st_uid,
                after.st_nlink,
            )
        finally:
            os.close(descriptor)

        def pairs(rows):
            output = {}
            for name, item in rows:
                assert name not in output
                output[name] = item
            return output

        def invalid_constant(_value):
            raise ValueError("Invalid milestone")

        return validated_customer_enrollment_summary(
            json.loads(
                raw.decode("utf-8", errors="strict"),
                object_pairs_hook=pairs,
                parse_constant=invalid_constant,
            )
        )
    except FileNotFoundError:
        raise
    except Exception:
        raise S.StackError("Customer enrollment milestone unavailable") from None


def validated_lease_summary(value):
    booleans = {
        "passed",
        "prechange_lease_issued",
        "prechange_bearer_valid",
        "pending_native_code_held",
        "old_bearers_rejected",
        "unexpired_authority",
        "concurrent_refresh_issued",
    }
    try:
        assert type(value) is dict and set(value) == booleans | {
            "scope",
            "refresh_outcome",
            "pending_code_outcome",
            "pending",
        }
        assert all(value[name] is True for name in booleans)
        assert value["scope"] == "owned-L1-old-refresh-and-pending-code-subset"
        assert value["refresh_outcome"] in {"invalid_grant", "issued_api_denied"}
        assert value["pending_code_outcome"] in {"invalid_grant", "issued_api_denied"}
        assert value["pending"] == ["CR-06-concurrent", "CR-07", "CR-08", "CR-10", "CR-12-complete"]
    except Exception:
        raise S.StackError("Missing or unsafe old credential lease evidence") from None
    return value


def validated_offline_summary(value):
    booleans = {
        "passed",
        "offline_grant_denied",
        "no_token_redemption",
        "same_identity",
        "scope_only_change",
    }
    try:
        assert type(value) is dict and set(value) == booleans | {"scope", "denial", "pending"}
        assert all(value[name] is True for name in booleans)
        assert value["scope"] == "owned-L1-offline-grant-denial-subset"
        assert value["denial"] in {"invalid_scope_callback", "invalid_scope_response"}
        assert value["pending"] == [
            "CR-07-restart",
            "CR-07-existing-offline-authority",
            "CR-06",
            "CR-08",
            "CR-10",
            "CR-12-complete",
        ]
    except Exception:
        raise S.StackError("Missing or unsafe offline grant denial evidence") from None
    return value


def validated_password_revocation_summary(value):
    booleans = {
        "two_independent_sso",
        "old_cookies_rejected",
        "old_bearers_rejected",
        "old_sso_rejected",
        "initiating_cookie_rejected",
        "logout_unchecked",
        "unrelated_subject_valid",
        "fresh_same_identity",
        "old_password_rejected",
        "reset_replay_denied",
    }
    try:
        assert isinstance(value, dict) and set(value) == booleans | {
            "passed",
            "scope",
            "callback",
            "native_reset_status",
            "pending",
            "old_authority_leases",
            "offline_grant_denial",
        }
        assert value["passed"] is True and all(value[name] is True for name in booleans)
        assert value["scope"] == "owned-L1-password-revocation-subset"
        validated_lease_summary(value["old_authority_leases"])
        validated_offline_summary(value["offline_grant_denial"])
        assert value["callback"] in {"dropped", "not_issued"}
        assert type(value["native_reset_status"]) is int and value["native_reset_status"] in {
            200,
            302,
            303,
        }
        assert value["pending"] == [
            "CR-03",
            "CR-04-complete",
            "CR-05",
            "CR-06",
            "CR-07",
            "CR-08",
            "CR-10",
            "CR-12-complete",
        ]
    except Exception:
        raise S.StackError("Missing or unsafe password revocation subset evidence") from None
    return value


def validated_contact_revocation_summary(value):
    booleans = {
        "fresh_native_reauthentication",
        "captured_new_contact_action",
        "pending_old_contact_unchanged",
        "abandoned_form_unchanged",
        "pending_new_contact_login_denied",
        "pending_old_login_requires_confirmation",
        "after_remove_contact_rolled_back",
        "existing_membership_preserved",
        "dormant_session_removed",
        "concurrent_protected_request_checked",
        "concurrent_old_sso_denied",
        "tampered_action_denied",
        "old_cookies_rejected",
        "old_bearers_rejected",
        "old_sso_rejected",
        "initiating_sso_rejected",
        "logout_unchecked",
        "fresh_verified_new_contact",
        "immutable_identity_preserved",
        "old_contact_login_denied",
        "stable_username_login",
        "replay_denied",
        "unrelated_subject_valid",
    }
    try:
        assert isinstance(value, dict) and set(value) == booleans | {
            "passed",
            "scope",
            "callback",
            "native_submit_status",
            "old_contact_notice",
            "memberships",
            "pending",
        }
        assert value["passed"] is True and all(value[name] is True for name in booleans)
        assert value["scope"] == "owned-L1-contact-revocation-subset"
        assert value["callback"] in {"dropped", "not_issued"}
        assert type(value["native_submit_status"]) is int and value["native_submit_status"] in {
            200,
            302,
            303,
        }
        assert value["old_contact_notice"] == "verified_old_contact_notice"
        assert type(value["memberships"]) is int and value["memberships"] == 0
        assert value["pending"] == [
            "CR-03-complete",
            "CR-04-complete",
            "CR-05",
            "CR-06",
            "CR-07",
            "CR-08",
            "CR-10",
            "CR-12-complete",
        ]
    except Exception:
        raise S.StackError("Missing or unsafe contact revocation subset evidence") from None
    return value


def validated_rollback_summary(value):
    booleans = {
        "passed",
        "native_policy_rejected",
        "before_remove_rolled_back",
        "after_remove_rolled_back",
        "native_hook_deltas",
        "stable_identity",
        "unrelated_subject_valid",
        "fault_disabled",
    }
    try:
        assert isinstance(value, dict) and set(value) == booleans | {"scope", "pending"}
        assert all(value[name] is True for name in booleans)
        assert value["scope"] == "owned-L1-native-password-rollback-subset"
        assert value["pending"] == [
            "CR-03",
            "CR-04-complete",
            "CR-06",
            "CR-07",
            "CR-08",
            "CR-10",
            "CR-12-complete",
        ]
    except Exception:
        raise S.StackError("Missing or unsafe native rollback subset evidence") from None
    return value


def validated_customer_enrollment_probe(value):
    """Email signup and P2-41 only; recovery/revocation remain explicitly unexecuted."""
    booleans = {
        "passed",
        "email_verified",
        "password_set_after_verification",
        "signup_password_login",
        "immutable_identity_preserved",
    }
    try:
        assert type(value) is dict and set(value) == booleans | {
            "scope",
            "enrollment",
            "automatic_memberships",
            "external_delivery_verified",
            "recovery",
            "revocation",
            "pending",
        }
        assert all(value[name] is True for name in booleans)
        assert value["scope"] == "owned-L1-email-signup-and-customer-enrollment"
        assert value["enrollment"] == "verified-owned-fixture"
        assert type(value["automatic_memberships"]) is int and value["automatic_memberships"] == 0
        assert value["external_delivery_verified"] is False
        assert value["recovery"] == value["revocation"] == "not_executed"
        assert type(value["pending"]) is list and value["pending"] == [
            "P2-42-credential-recovery-and-revocation"
        ]
    except Exception:
        raise S.StackError("Missing or unsafe customer enrollment probe evidence") from None
    return value


def validate_action_expiry(value):
    names = {
        "passed",
        "reset_expired",
        "contact_expired",
        "cross_purpose_rejected",
        "previous_contact_verified",
        "identity_preserved",
    }
    if type(value) is not dict or set(value) != names or not all(v is True for v in value.values()):
        raise S.StackError("Incomplete owned action expiry evidence")


def validated_email_lifecycle_summary(value):
    """Native identity probe only; pending task criteria cannot become passes."""
    booleans = {
        "passed",
        "email_verified",
        "password_set_after_verification",
        "signup_password_login",
        "new_password_login",
        "old_password_rejected",
        "immutable_identity_preserved",
        "reset_replay_denied",
    }
    try:
        assert isinstance(value, dict) and set(value) == booleans | {
            "scope",
            "automatic_memberships",
            "external_delivery_verified",
            "contact_change",
            "all_old_sessions",
            "enrollment",
            "credential_revocation",
            "contact_revocation",
            "credential_rollback",
        }
        assert all(value[name] is True for name in booleans)
        assert value["scope"] == "owned-L1-email-password-probe"
        assert type(value["automatic_memberships"]) is int and value["automatic_memberships"] == 0
        assert value["external_delivery_verified"] is False
        assert value["contact_change"] == "verified-contact-subset"
        assert value["all_old_sessions"] == "verified-password-and-contact-subsets"
        assert value["enrollment"] == "verified-owned-fixture"
        validated_password_revocation_summary(value["credential_revocation"])
        validated_contact_revocation_summary(value["contact_revocation"])
        validated_rollback_summary(value["credential_rollback"])
    except Exception:
        raise S.StackError("Missing or unsafe native email lifecycle probe evidence") from None
    return value


DEMO_CONTEXTS = {
    "salaried": ["personal", "unified"],
    "family": ["household", "personal", "personal", "unified"],
    "freelancer": ["business", "personal", "unified"],
    "small_business": ["business", "personal", "unified"],
    "financial_stress": ["personal", "unified"],
    "multiple_businesses": ["business", "business", "personal", "unified"],
}


def validate_demo_matrix(summary):
    required = [
        {"persona": persona, "mode": mode, "contexts": contexts}
        for persona, contexts in DEMO_CONTEXTS.items()
        for mode in ("MODERN", "CLASSIC")
    ]
    if summary != {"demo_matrix": required}:
        raise S.StackError("Incomplete synthetic presentation matrix")


def browser_suite_timeout(capture_delivery, email_lifecycle, customer_enrollment_only):
    # Only the combined recovery, rollback and contact suite includes all
    # sequential issuer checks. Individual browser, SQL and issuer limits stay fixed.
    if email_lifecycle and not customer_enrollment_only:
        return 900
    return 600 if capture_delivery else 360


def configure_email_lifecycle_realm(realm):
    """Keep the pinned native email-before-password order in this owned fixture."""
    realm["resetPasswordAllowed"] = True
    realm["passwordPolicy"] = "length(12)"
    realm["requiredActions"] = [
        {
            "alias": action,
            "providerId": action,
            "name": title,
            "enabled": True,
            "defaultAction": False,
            "priority": priority,
        }
        for action, title, priority in (
            ("VERIFY_EMAIL", "Verify Email", 50),
            ("UPDATE_PASSWORD", "Update Password", 57),
            ("UPDATE_EMAIL", "Update Email", 70),
        )
    ]


def issuer_logging_environment(capture_delivery=False):
    """The private capture fixture suppresses contact-bearing issuer event details."""
    if type(capture_delivery) is not bool:
        raise S.StackError("Invalid owned identity logging mode")
    return (
        {"KC_LOG_LEVEL": "INFO,org.keycloak.events:OFF,org.keycloak.services:OFF"}
        if capture_delivery
        else {}
    )


def preflight_credential_revocation(capture, capture_module):
    """Reject an unowned issuer or stale extension before exposing browser controls."""
    try:
        capture._guard()
        # Observe directly. Do not arm cleanup or disarm a pre-existing fault.
        observed = capture_module.revocation_policy_receipt(
            capture._admin("revocation_policy", mode="observe")
        )
        if (
            observed["fault_mode"] is not None
            or observed["before_remove_faults"] != 0
            or observed["after_remove_faults"] != 0
        ):
            raise ValueError
        lease = capture._admin("lease_policy")
        if (
            type(lease) is not dict
            or set(lease) != {"ok", "access_code_lifespan"}
            or lease["ok"] is not True
            or type(lease["access_code_lifespan"]) is not int
            or not 3 <= lease["access_code_lifespan"] <= 86400
        ):
            raise ValueError
    except Exception:
        raise S.StackError("Owned revocation issuer preflight failed") from None


def hosted_module():
    definition = importlib.util.spec_from_file_location(
        "quiltt_hosted_fixture", Path(__file__).with_name("quiltt-hosted-fixture.py")
    )
    value = importlib.util.module_from_spec(definition)
    definition.loader.exec_module(value)
    return value


def hosted_import_module():
    definition = importlib.util.spec_from_file_location(
        "quiltt_hosted_import_carrier", Path(__file__).with_name("quiltt-hosted-import-carrier.py")
    )
    value = importlib.util.module_from_spec(definition)
    definition.loader.exec_module(value)
    return value


def hosted_command(value):
    if (
        not isinstance(value, dict)
        or set(value) != {"op"}
        or type(value["op"]) is not str
        or value["op"]
        not in {"enroll", "arm", "status", "cleanup", "abort", "prepare_import", "execute_import"}
    ):
        raise S.StackError("Invalid hosted fixture command")
    return value["op"]


def hosted_service_configuration(services, fixture):
    """Only this explicitly selected carrier obtains egress and retained storage."""
    postgres = services["postgres"]
    postgres.pop("tmpfs", None)
    postgres["volumes"] = [
        *postgres.get("volumes", []),
        {
            "type": "bind",
            "source": str(fixture.postgres_data_path),
            "target": "/var/lib/postgresql/data",
        },
    ]
    api = services["api"]
    api["networks"] = ["private", "loopback"]
    api["environment"]["FINCOPILOT_SANDBOX_CONNECTOR_FILE"] = (
        "/run/secrets/quiltt-connector.private.json"
    )
    api["volumes"].append(
        {
            "type": "bind",
            "source": str(fixture.descriptor_path),
            "target": "/run/secrets/quiltt-connector.private.json",
            "read_only": True,
        }
    )
    api["volumes"].append(
        {
            "type": "bind",
            "source": str(fixture.directory / "privacy-native"),
            "target": "/tmp/privacy-native",
        }
    )
    # Reopening a retained fixture must never generate a fresh suppression head.
    replacements = (
        ("root.mkdir(mode=0o700)", "root.mkdir(mode=0o700,exist_ok=True)"),
        (
            "for name in ('journal','operator'): (root/name).mkdir(mode=0o700)",
            "for name in ('journal','operator'): (root/name).mkdir(mode=0o700,exist_ok=True)",
        ),
        (
            "path.write_text(json.dumps(",
            "assert path.exists() or os.environ.get('FINCOPILOT_HOSTED_PRIVACY_REQUIRED')!='1'\nif not path.exists():\n path.write_text(json.dumps(",
        ),
        (
            "path.chmod(0o600);SuppressionJournal(load_control(path)).initialize_for_operator()",
            " path.chmod(0o600);SuppressionJournal(load_control(path)).initialize_for_operator()\n"
            "else:\n control=load_control(path)\n assert control.instance_id==os.environ['FINCOPILOT_INSTANCE_ID']",
        ),
    )
    source = api["command"][2]
    for before, after in replacements:
        if source.count(before) != 1:
            raise S.StackError("Owned hosted privacy startup source changed")
        source = source.replace(before, after, 1)
    compile(source, "owned-hosted-privacy", "exec")
    api["command"][2] = source


HOSTED_SESSION_CLEANUP = """
import asyncio,json,sys
from sqlalchemy.ext.asyncio import async_sessionmaker
from fincopilot_api.database import create_database,database_ready
from fincopilot_api.settings import load_settings
from fincopilot_api.sandbox_connector import SandboxConnector,load_connector_config
async def run():
 settings=load_settings();p=json.loads(sys.stdin.read(256))
 assert set(p)=={'nonce'} and settings.app_env=='development' and settings.data_mode=='synthetic' and settings.instance_id==p['nonce']
 engine=create_database(settings);service=None
 try:
  assert await database_ready(engine,p['nonce'])
  service=SandboxConnector(async_sessionmaker(engine,expire_on_commit=False),load_connector_config(settings.sandbox_connector_file))
  await service.cleanup()
 finally:
  if service is not None:
   await service.reader.aclose();await service.port.aclose()
  await engine.dispose()
try:asyncio.run(run())
except Exception:raise SystemExit('Owned hosted session cleanup unavailable') from None
print('ok')
"""


HOSTED_REFERENCES = {"PLAID": "p225_hosted", "MX": "p230_mx", "FINICITY": "p230_finicity"}


def hosted_reference(fixture, expected_origin):
    if (
        type(expected_origin) is not str
        or expected_origin not in HOSTED_REFERENCES
        or fixture.planned_origin() != expected_origin
    ):
        raise S.StackError("Owned hosted origin mismatch")
    return HOSTED_REFERENCES[expected_origin]


class HostedControl:
    """Fixed operator fixture operations; genuine login and connect stay in the UI."""

    def __init__(self, fixture, module, compose, ownership, nonce, subject, configuration_id):
        if not re.fullmatch(r"[a-f0-9]{32}", nonce):
            raise S.StackError("Invalid owned hosted nonce")
        self.fixture, self.module, self.compose = fixture, module, compose
        self.ownership, self.nonce, self.subject = ownership, nonce, None
        self.configuration_id = str(UUID(configuration_id))
        self.configuration = None
        self.actor = self.workspace = None
        self.imports = None

    def db(self, statement):
        self.ownership()
        guard = (
            "DO $$ BEGIN IF NOT EXISTS(SELECT 1 FROM infra.environment_guard WHERE environment='development' AND data_mode='synthetic' AND project='fincopilot-dev' AND instance_id='"
            + self.nonce
            + "') THEN RAISE EXCEPTION 'Fixture denied';END IF;END $$;"
        )
        try:
            return json.loads(
                self.compose(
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
                    stdin="BEGIN;" + guard + statement + "COMMIT;",
                ).strip()
            )
        except Exception:
            raise S.StackError("Owned hosted database operation unavailable") from None

    @property
    def expected_connectivity_origin(self):
        provider = self.configuration["provider"]
        origin = provider.get("expected_connectivity_origin")
        if (
            type(origin) is not str
            or origin not in HOSTED_REFERENCES
            or provider.get("reference") != HOSTED_REFERENCES[origin]
            or self.configuration.get("configuration_id") != self.configuration_id
        ):
            raise S.StackError("Owned hosted configuration mismatch")
        return origin

    def bootstrap(self, assign_api_owner, *, expected_origin="PLAID"):
        existing = self.db(
            "SELECT to_jsonb(count(*)) FROM app.users WHERE oidc_issuer='http://localhost:18080/realms/fincopilot-dev';"
        )
        if type(existing) is not int or existing != 0:
            raise S.StackError("Owned hosted issuer must have no pre-enrolled application users")
        tenant = self.db("SELECT to_jsonb(id::text) FROM app.tenants WHERE slug='fincopilot';")
        tenant = str(UUID(tenant))
        reference = hosted_reference(self.fixture, expected_origin)
        self.fixture.configure(tenant, self.configuration_id, reference, assign_api_owner)
        self.configuration = self.fixture.operator_configuration()
        if (
            self.expected_connectivity_origin != expected_origin
            or self.configuration.get("tenant_id") != tenant
        ):
            raise S.StackError("Owned hosted configuration mismatch")
        capability = hashlib.sha256(self.configuration["cleanup_key"].encode()).hexdigest()
        self.db(
            "INSERT INTO app.provider_configurations(id,tenant_id,adapter,environment,configuration_ref,status,expected_connectivity_origin) VALUES('"
            + self.configuration_id
            + "','"
            + tenant
            + f"','quiltt','sandbox','{reference}','disabled','{expected_origin.lower()}');"
            + "INSERT INTO app.sandbox_connector_controls(tenant_id,configuration_id,capability_digest) VALUES('"
            + tenant
            + "','"
            + self.configuration_id
            + "','"
            + capability
            + "');SELECT 'true'::jsonb;"
        )

    def actor_identity(self):
        selector = " AND id='" + self.actor + "'" if self.actor is not None else ""
        rows = self.db(
            "SELECT COALESCE(jsonb_agg(jsonb_build_object('id',u.id,'subject',u.oidc_subject)),'[]') FROM (SELECT id,oidc_subject FROM app.users WHERE oidc_issuer='http://localhost:18080/realms/fincopilot-dev'"
            + selector
            + " LIMIT 2) u;"
        )
        if (
            not isinstance(rows, list)
            or len(rows) != 1
            or not isinstance(rows[0], dict)
            or set(rows[0]) != {"id", "subject"}
        ):
            raise S.StackError("Exactly one genuine isolated login is required")
        subject = rows[0]["subject"]
        if (
            not isinstance(subject, str)
            or not 1 <= len(subject) <= 512
            or (self.subject is not None and subject != self.subject)
        ):
            raise S.StackError("Owned hosted identity binding changed")
        self._candidate_subject = subject
        return str(UUID(rows[0]["id"]))

    def enroll(self):
        actor = self.actor_identity()  # Only a principal already created by genuine BFF login.
        tenant = self.configuration["tenant_id"]
        self.db(
            "INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES('"
            + tenant
            + "','"
            + actor
            + "','tenant_user') ON CONFLICT DO NOTHING;SELECT 'true'::jsonb;"
        )
        self.actor, self.subject = actor, self._candidate_subject
        return {"phase": "create_owned_workspace", "enrolled": True}

    def arm(self):
        actor, tenant = self.actor_identity(), self.configuration["tenant_id"]
        rows = self.db(
            "SELECT COALESCE(jsonb_agg(w.id::text),'[]') FROM app.workspaces w JOIN app.memberships m ON m.tenant_id=w.tenant_id AND m.workspace_id=w.id WHERE w.tenant_id='"
            + tenant
            + "' AND w.owner_user_id='"
            + actor
            + "' AND m.user_id='"
            + actor
            + "' AND m.role='Owner';"
        )
        if not isinstance(rows, list) or len(rows) != 1:
            raise S.StackError("Create exactly one owned workspace before hosted connection")
        workspace = str(UUID(rows[0]))
        origin = self.expected_connectivity_origin
        reference = HOSTED_REFERENCES[origin]
        self.fixture.arm(actor, workspace)  # Durable retention fence BEFORE enabling reservation.
        activated = self.db(
            "WITH changed AS (UPDATE app.provider_configurations SET status='active',generation=generation+1 WHERE id='"
            + self.configuration_id
            + f"' AND tenant_id='{tenant}' AND adapter='quiltt' AND environment='sandbox'"
            + f" AND configuration_ref='{reference}' AND expected_connectivity_origin='{origin.lower()}'"
            + " AND status='disabled' RETURNING id) SELECT to_jsonb(count(*)=1) FROM changed;"
        )
        if activated is not True:
            raise S.StackError("Owned hosted configuration could not be activated")
        self.actor, self.workspace = actor, workspace
        return {"phase": "connect_ready", "expected_connectivity_origin": origin}

    def projection(self):
        count = self.db(
            "SELECT to_jsonb(count(*)) FROM app.provider_profile_contexts WHERE tenant_id='"
            + self.configuration["tenant_id"]
            + "' AND configuration_id='"
            + self.configuration_id
            + "';"
        )
        if type(count) is not int or count not in (0, 1):
            raise S.StackError("Owned hosted Profile inventory is ambiguous")
        rows = self.db(
            "SELECT COALESCE(jsonb_agg(jsonb_build_object('tenant_id',c.tenant_id,'configuration_id',c.configuration_id,'actor_id',c.actor_user_id,'workspace_id',s.workspace_id,'context_id',c.id,'request_id',c.request_id,'remote_uuid',c.remote_uuid,'remote_id',p.external_id)),'[]') FROM app.provider_profile_contexts c LEFT JOIN app.provider_profile_scopes s ON s.tenant_id=c.tenant_id AND s.context_id=c.id LEFT JOIN app.provider_profiles p ON p.tenant_id=c.tenant_id AND p.id=c.profile_id WHERE c.configuration_id='"
            + self.configuration_id
            + "';"
        )
        if not isinstance(rows, list) or len(rows) != count:
            raise S.StackError("Owned hosted Profile inventory is ambiguous")
        if rows:
            if rows[0].get("workspace_id") is None:
                raise S.StackError("Owned hosted Profile scope cannot be reconciled")
            self.fixture.record_profile(rows[0])
        return rows

    def status(self):
        rows = self.projection()
        return {
            "phase": "connection_observed" if rows else "awaiting_connection",
            "profile_intents": len(rows),
        }

    def cleanup(self):
        self.ownership()
        self.compose("stop", "--timeout", "15", "gateway", "web", timeout=45)
        self.db(
            "UPDATE app.provider_configurations SET status='revoked',generation=generation+1 WHERE id='"
            + self.configuration_id
            + "' AND status<>'revoked';SELECT 'true'::jsonb;"
        )
        if self.imports is not None:
            self.imports.revoke()
        rows = self.projection()
        unresolved_query = (
            "SELECT to_jsonb(count(*)) FROM app.sandbox_connector_sessions s JOIN app.sandbox_connector_attempts a ON a.id=s.attempt_id WHERE a.configuration_id='"
            + self.configuration_id
            + "' AND (s.cleanup_outcome IS NULL OR s.ciphertext IS NOT NULL);"
        )

        def remaining_sessions():
            count = self.db(unresolved_query)
            if type(count) is not int or count < 0:
                raise S.StackError("Owned hosted session cleanup cannot be verified")
            return count

        uncertain = False
        try:
            unresolved = remaining_sessions()
        except Exception:
            unresolved, uncertain = None, True
        for _ in range(3):
            if uncertain or unresolved == 0:
                break
            try:
                self.compose(
                    "exec",
                    "-T",
                    "api",
                    "python",
                    "-c",
                    HOSTED_SESSION_CLEANUP,
                    stdin=json.dumps({"nonce": self.nonce}),
                    timeout=25,
                )
                unresolved = remaining_sessions()
            except Exception:
                uncertain = True
                break
            if unresolved == 0:
                break
            time.sleep(1)
        # No synchronous private executor or API acquisition may survive into
        # upstream deletion. Failed stop retains the sole recovery state.
        try:
            self.compose("stop", "--timeout", "15", "api", timeout=45)
        except Exception:
            raise S.StackError("Owned hosted API shutdown unavailable") from None
        try:
            unresolved = remaining_sessions()
        except Exception:
            return {"phase": "cleanup_pending", "cleanup": "pending"}
        if uncertain or unresolved != 0:
            return {"phase": "cleanup_pending", "cleanup": "pending"}
        result = self.fixture.cleanup(
            self.module.ProfileCleanupPort(
                self.configuration["provider"]["api_key"], self.configuration["environment_id"]
            ),
            sessions_revoked=unresolved == 0,
            no_profile_confirmed=not rows,
        )
        return {
            "phase": "cleanup_complete" if result == "clean" else "cleanup_pending",
            "cleanup": result,
        }

    def dispatch(self, value):
        operation = hosted_command(value)
        if operation == "enroll":
            return self.enroll()
        if operation == "arm":
            return self.arm()
        if operation == "status":
            return self.status()
        if operation in {"prepare_import", "execute_import"}:
            if self.imports is None:
                raise S.StackError("Owned hosted import unavailable")
            return (
                self.imports.prepare() if operation == "prepare_import" else self.imports.execute()
            )
        if self.fixture.teardown_safe:
            return {"phase": "cleanup_complete", "cleanup": "clean"}
        return self.cleanup()


def hosted_loop(control, handoff, *, reader=sys.stdin, clock=time.monotonic):
    """Bounded private command pipe; no HTTP listener or provider automation."""
    print("QUILTT_HOSTED " + json.dumps(handoff, sort_keys=True), flush=True)
    deadline = clock() + 1800
    while clock() < deadline:
        if not select.select([reader], [], [], 5)[0]:
            continue
        raw = reader.readline(257)
        if not raw or len(raw) > 256:
            break
        try:
            operation = json.loads(raw)
            result = control.dispatch(operation)
        except Exception:
            result = {"phase": "operation_unconfirmed"}
        print("QUILTT_HOSTED " + json.dumps(result, sort_keys=True), flush=True)
        if result.get("cleanup") == "clean":
            return
    # EOF/timeout is never permission to discard the only intent or claim cleanup.


def hosted_dispose(fixture):
    """Discard only a reconciled run; privileged files are restricted to this fence."""
    if not fixture.teardown_safe:
        raise S.StackError("Owned hosted journal must be retained")
    path = fixture.directory
    if (
        path.parent != (S.ROOT.parent / "deployment-records" / "p225-hosted").resolve()
        or path.name != "quiltt-hosted-" + fixture.nonce
        or path.is_symlink()
    ):
        raise S.StackError("Owned hosted disposal path denied")
    # PG and API write as their container UIDs. The checked run directory is the
    # only deletion target; rmtree's descriptor-based traversal rejects symlinks.
    result = subprocess.run(
        [
            "sudo",
            "-n",
            "python3",
            "-c",
            "import os,stat,sys,shutil;from pathlib import Path;"
            "p=Path(sys.argv[1]);s=p.lstat();"
            "assert p.name=='quiltt-hosted-'+sys.argv[2] and stat.S_ISDIR(s.st_mode) and stat.S_IMODE(s.st_mode)==448 and s.st_uid==int(sys.argv[3]);"
            "assert shutil.rmtree.avoids_symlink_attacks;shutil.rmtree(p)",
            str(path),
            fixture.nonce,
            str(os.getuid()),
        ],
        capture_output=True,
    )
    if result.returncode or path.exists():
        raise S.StackError("Owned hosted local cleanup incomplete")


def hosted_recover(run_directory):
    """Cleanup only: never launch the UI, reactivate configuration or create a Profile."""
    module = hosted_module()
    revision = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=S.ROOT, capture_output=True, text=True, check=True
    ).stdout.strip()
    fixture = module.HostedFixture.open(Path(run_directory), expected_source_revision=revision)
    if fixture.directory.parent != (S.ROOT.parent / "deployment-records" / "p225-hosted").resolve():
        raise S.StackError("Owned hosted recovery directory denied")
    private = fixture.directory
    runtime = module.read_private(private / "runtime.private.json")
    import_tools = hosted_import_module()
    try:
        import_tools.runtime_metadata(runtime, "fincopilot-p225-" + fixture.nonce[:12])
    except Exception:
        raise S.StackError("Owned hosted recovery metadata denied")
    values = {}
    env_path = private / "synthetic.env"
    info = env_path.lstat()
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_uid != os.getuid()
        or stat.S_IMODE(info.st_mode) != 0o600
        or info.st_size > 8192
    ):
        raise S.StackError("Owned hosted environment unavailable")
    for line in env_path.read_text().splitlines():
        key, separator, value = line.partition("=")
        if not separator or key in values:
            raise S.StackError("Owned hosted environment unavailable")
        values[key] = value
    if (
        set(values) != {"APP_ENV", "DATA_MODE", "FINCOPILOT_INSTANCE_ID", *S.PASSWORDS}
        or values["APP_ENV"] != "development"
        or values["DATA_MODE"] != "synthetic"
        or values["FINCOPILOT_INSTANCE_ID"] != fixture.nonce
        or any(not re.fullmatch(r"[a-f0-9]{64}", values[k]) for k in S.PASSWORDS)
    ):
        raise S.StackError("Owned hosted environment unavailable")
    project = runtime["project"]

    def compose(*args, timeout=60, stdin=None):
        try:
            return S.docker(
                "compose",
                "--project-name",
                project,
                "--env-file",
                str(env_path),
                "-f",
                str(private / "compose.json"),
                *args,
                values=values,
                timeout=timeout,
                stdin=stdin,
            )
        except Exception:
            raise S.StackError("Owned hosted recovery operation unavailable") from None

    def ownership():
        ids = S.docker(
            "ps", "-aq", "--filter", "label=com.docker.compose.project=" + project
        ).split()
        if not ids:
            raise S.StackError("Owned hosted recovery containers unavailable")
        if any(
            row["Config"]["Labels"].get("cv.fincopilot.test-run") != fixture.nonce
            for row in json.loads(S.docker("inspect", *ids))
        ):
            raise S.StackError("Owned hosted recovery container mismatch")

    ownership()
    control = HostedControl(
        fixture,
        module,
        compose,
        ownership,
        fixture.nonce,
        runtime["subject"],
        runtime["configuration_id"],
    )
    control.configuration = fixture.operator_configuration()
    if "worker_principal_id" in runtime:
        control.imports = import_tools.ImportControl(
            control, S.ROOT, worker_principal_id=runtime["worker_principal_id"]
        )
    try:
        # Stop inbound requests first. Start only SQL, disable acquisition durably,
        # then allow the cleanup-only API process to access retained session escrow.
        compose("stop", "--timeout", "15", "gateway", "web", "api", timeout=60)
        compose("up", "-d", "--wait", "--wait-timeout", "90", "postgres", "redis", timeout=120)
        control.db(
            "UPDATE app.provider_configurations SET status='revoked',generation=generation+1 WHERE id='"
            + control.configuration_id
            + "' AND status<>'revoked';SELECT 'true'::jsonb;"
        )
        if control.imports is not None:
            control.imports.revoke()
        config = module.read_private(private / "compose.json")
        config["services"]["api"]["environment"]["FINCOPILOT_HOSTED_PRIVACY_REQUIRED"] = "1"
        temporary = private / "compose-recovery.private.json"
        module.write_private(temporary, config)
        temporary.replace(private / "compose.json")
        compose("up", "-d", "--no-deps", "api", timeout=60)
        result = (
            control.cleanup()
            if not fixture.teardown_safe
            else {"phase": "cleanup_complete", "cleanup": "clean"}
        )
        print("QUILTT_HOSTED " + json.dumps(result, sort_keys=True), flush=True)
        if fixture.teardown_safe:
            compose("down", "--timeout", "15", timeout=60)
            if S.docker(
                "ps", "-aq", "--filter", "label=com.docker.compose.project=" + project
            ).strip():
                raise S.StackError("Owned hosted container cleanup incomplete")
    finally:
        if not fixture.teardown_safe:
            compose("stop", "--timeout", "15", timeout=60)
    if not fixture.teardown_safe:
        raise S.StackError("Owned hosted cleanup pending; private SQL and keys retained")
    hosted_dispose(fixture)


def verify_broker_storage(compose, realm, upstream, social=None):
    """Read aggregate outcomes from the nonce-owned disposable databases only."""

    def check(database, role, query):
        result = compose(
            "exec",
            "-T",
            "postgres",
            "psql",
            "-U",
            role,
            "-d",
            database,
            "-XAtq",
            "-v",
            "ON_ERROR_STOP=1",
            stdin="BEGIN READ ONLY; " + query + "; ROLLBACK;",
        )
        if result.strip() != "t":
            raise S.StackError("Broker persistence invariant failed")

    alias = {
        None: "owned-oidc",
        "google": "owned-google",
        "facebook": "owned-facebook",
        "apple": "owned-apple",
    }[social]
    ids = {u["username"]: str(UUID(u["id"])) for u in realm["users"]}
    for u in upstream["users"]:
        if social and not re.fullmatch("[0-9]{19}", u["id"]):
            raise S.StackError("Unexpected synthetic subject")
        ids[u["username"]] = u["id"] if social else str(UUID(u["id"]))
    check(
        "keycloak_dev",
        "keycloak_dev",
        f"""
        SELECT count(*)=2 AND count(token)=0 AND count(distinct federated_user_id)=2
          AND count(*) FILTER (WHERE user_id='{ids["locked"]}' AND federated_user_id='{ids["only"]}')=1
          AND count(*) FILTER (WHERE user_id IN ('{ids["local"]}','{ids["other"]}')
                                   AND federated_user_id='{ids["minimal"]}')=1
        FROM federated_identity WHERE identity_provider='{alias}'
    """,
    )
    check(
        "fincopilot_demo",
        "fincopilot_migrator",
        f"""
        SELECT count(distinct u.id)=3 AND count(m.user_id)=0
          AND bool_and(u.oidc_issuer='http://localhost:18080/realms/fincopilot-dev')
          AND bool_and(u.oidc_subject IN ('{ids["local"]}','{ids["other"]}','{ids["locked"]}'))
        FROM app.users u LEFT JOIN app.tenant_memberships m ON m.user_id=u.id
        WHERE u.oidc_subject IN ('{"','".join(ids.values())}')
    """,
    )


def broker_browser(
    ports, passwords, social=None, actors=None, admission=None, admission_actor=None
):
    tls = {}
    if social == "apple":
        import runpy

        tls = {
            "tls": runpy.run_path(str(S.ROOT / "scripts/verify-apple-browser.py"))[
                "temporary_tls"
            ]()
        }
    result = subprocess.run(
        ["node", "apps/web/tests/tenant-identity.mjs"],
        cwd=S.ROOT,
        input=json.dumps(
            {
                "broker_lifecycle": True,
                **({"social": social, "actors": actors} if social else {}),
                **tls,
                **(
                    {"admission": admission, "admissionActor": admission_actor}
                    if admission is not None
                    else {}
                ),
                "web": "http://" + ports[0],
                "idp": "http://" + ports[1],
                "passwords": passwords,
            }
        ),
        text=True,
        capture_output=True,
        timeout=420,
    )
    if result.returncode:
        match = re.search(
            r"failed at: (broker [a-z -]{1,96}) last HTTP ([0-9]{1,3})", result.stderr
        )
        print("BROKER_FAILURE", match.groups() if match else "browser", flush=True)
        raise S.StackError("Broker browser failed")
    expected = set(
        "passed local_login same_email_unlinked cancellation_denied wrong_proof_denied missing_email_linked old_sessions_denied conflict_denied unlink_verified last_method_preserved stable_identity automatic_membership_absent race_one_winner stale_unlink_denied".split()
    )
    if social == "apple":
        expected.update({"cross_site_post", "relay_continuity", "callback_replay_denied"})
    if admission is not None:
        expected = {"passed", "method_denied", "explicit_join"}
    proof = json.loads(result.stdout)
    if (
        type(proof) is not dict
        or set(proof) != expected
        or not all(x is True for x in proof.values())
    ):
        raise S.StackError("Incomplete broker proof")
    return proof


def main(
    capture_delivery=False,
    hosted_run_dir=None,
    email_lifecycle=False,
    customer_enrollment_only=False,
    action_expiry=False,
    phone_lifecycle=False,
    broker_lifecycle=False,
    social=None,
    platform_registry=False,
    quiltt_expected_origin=None,
    demo_matrix=False,
    native_matrix=False,
):
    if type(native_matrix) is not bool or (native_matrix and demo_matrix is not True):
        raise S.StackError("Native checks require the isolated matrix")
    if type(demo_matrix) is not bool or (
        demo_matrix
        and (
            platform_registry
            or capture_delivery
            or email_lifecycle
            or customer_enrollment_only
            or phone_lifecycle
            or action_expiry
            or broker_lifecycle
            or social is not None
            or hosted_run_dir is not None
            or quiltt_expected_origin is not None
        )
    ):
        raise S.StackError("Synthetic demo matrix requires a separate disposable run")
    if quiltt_expected_origin is not None and hosted_run_dir is None:
        raise S.StackError("Expected origin requires an owned hosted run")
    if type(platform_registry) is not bool or (
        platform_registry
        and (
            capture_delivery
            or email_lifecycle
            or customer_enrollment_only
            or phone_lifecycle
            or broker_lifecycle
            or social is not None
            or hosted_run_dir is not None
        )
    ):
        raise S.StackError("Registry verification requires a separate disposable run")
    if social is not None:
        if social not in ("google", "facebook", "apple") or broker_lifecycle is not False:
            raise S.StackError("Select one owned provider")
        broker_lifecycle = True
    if (
        any(
            type(value) is not bool
            for value in (capture_delivery, email_lifecycle, customer_enrollment_only)
        )
        or sum((capture_delivery, email_lifecycle, customer_enrollment_only)) > 1
    ):
        raise S.StackError("Select only one owned identity capture mode")
    if type(action_expiry) is not bool or (action_expiry and not email_lifecycle):
        raise S.StackError("Action expiry requires isolated email lifecycle")
    email_lifecycle = email_lifecycle or customer_enrollment_only
    capture_delivery = capture_delivery or email_lifecycle
    if type(phone_lifecycle) is not bool or (
        phone_lifecycle and (capture_delivery or hosted_run_dir is not None)
    ):
        raise S.StackError("Phone verification requires its own disposable run")
    if type(broker_lifecycle) is not bool or (
        broker_lifecycle and (capture_delivery or phone_lifecycle or hosted_run_dir is not None)
    ):
        raise S.StackError("Broker verification requires a separate disposable run")
    email_lifecycle = email_lifecycle or phone_lifecycle or broker_lifecycle
    if capture_delivery and hosted_run_dir is not None:
        raise S.StackError("Hosted provider and identity capture are separate fixture modes")
    fixture = module = None
    if hosted_run_dir is not None:
        module = hosted_module()
        revision = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=S.ROOT, capture_output=True, text=True, check=True
        ).stdout.strip()
        fixture = module.HostedFixture.open(Path(hosted_run_dir), expected_source_revision=revision)
        if (
            fixture.directory.parent
            != (S.ROOT.parent / "deployment-records" / "p225-hosted").resolve()
            or not fixture.teardown_safe
        ):
            raise S.StackError("Hosted fixture requires its owned prepared run directory")
        expected_origin = "PLAID" if quiltt_expected_origin is None else quiltt_expected_origin
        hosted_reference(fixture, expected_origin)
    syntax = subprocess.run(
        ["node", "--check", "apps/web/tests/tenant-identity.mjs"],
        cwd=S.ROOT,
        capture_output=True,
        text=True,
    )
    if syntax.returncode:
        raise S.StackError("Hosted browser script syntax check failed before resources.")
    if shutil.disk_usage("/").free < 2 * 1024**3:
        raise S.StackError("Insufficient compact-VM disk headroom for isolated identity review.")
    nonce = fixture.nonce if fixture else secrets.token_hex(16)
    import_tools = hosted_import_module() if fixture else None
    worker_password = secrets.token_hex(32) if fixture else None
    worker_principal_id = str(uuid4()) if fixture else None
    project = ("fincopilot-p225-" if fixture else "fincopilot-p005-") + nonce[:12]
    values = {
        "APP_ENV": "development",
        "DATA_MODE": "synthetic",
        "FINCOPILOT_INSTANCE_ID": nonce,
        **{key: secrets.token_hex(32) for key in S.PASSWORDS},
    }
    directory = S.ROOT.parent / "deployment-records"
    lifetime = (
        nullcontext(fixture.directory)
        if fixture
        else tempfile.TemporaryDirectory(prefix="p005-review-", dir=directory)
    )
    with lifetime as private:
        private = Path(private)
        env_file = private / "synthetic.env"
        with os.fdopen(
            os.open(env_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
        ) as stream:
            stream.write("".join(k + "=" + v + "\n" for k, v in values.items()))
        base_file = S.ROOT / "infrastructure/compose/backend-test.yaml"
        base = json.loads(
            S.docker(
                "compose",
                "--project-name",
                project,
                "--env-file",
                str(env_file),
                "-f",
                str(base_file),
                "config",
                "--format",
                "json",
                values=values,
            )
        )
        services = {n: base["services"][n] for n in ("postgres", "redis")}
        api = copy.deepcopy(base["services"]["runner"])
        api["image"] = "fincopilot-api-tenant-test:dev"
        api["command"] = ["fincopilot-api", "serve"]
        api["environment"].pop("FINCOPILOT_MIGRATION_DATABASE_URL")
        api["environment"]["FINCOPILOT_PRIVACY_CONTROL_FILE"] = "/tmp/privacy-native/control.json"
        # Generated inside this owned UID10001 container; no host-readable key
        # bind, live settings, external calls or persistent volume activation.
        api["command"] = [
            "python",
            "-c",
            """import json,os,secrets
from pathlib import Path
from fincopilot_api.privacy_storage import SuppressionJournal,load_control
root=Path('/tmp/privacy-native');root.mkdir(mode=0o700)
for name in ('journal','operator'): (root/name).mkdir(mode=0o700)
path=root/'control.json'
path.write_text(json.dumps({'instance_id':os.environ['FINCOPILOT_INSTANCE_ID'],
 'artifact_key':secrets.token_hex(32),'journal_key':secrets.token_hex(32),
 'journal_path':str(root/'journal'/'intents'),'head_path':str(root/'operator'/'head'),
 'proof_seconds':300,'artifact_seconds':3600,'chunk_bytes':8192,'max_artifact_bytes':20000000}))
path.chmod(0o600);SuppressionJournal(load_control(path)).initialize_for_operator()
os.execvp('fincopilot-api',['fincopilot-api','serve'])
""",
        ]
        api["mem_limit"] = "256m"
        api["healthcheck"] = {
            "test": [
                "CMD",
                "python",
                "-c",
                "import urllib.request;urllib.request.urlopen('http://localhost:8000/ready',timeout=4)",
            ],
            "interval": "5s",
            "timeout": "5s",
            "retries": 50,
        }
        # Real repository projection, mounted read-only only into owned test API.
        progress_dir = private / "progress"
        subprocess.run(
            [
                "uv",
                "run",
                "--frozen",
                "--no-sync",
                "python",
                "scripts/review-sync.py",
                "--output",
                str(progress_dir),
            ],
            cwd=S.ROOT,
            check=True,
            capture_output=True,
        )
        progress_dir.chmod(0o755)
        for item in progress_dir.iterdir():
            if item.is_file():
                item.chmod(0o644)
        api["environment"]["FINCOPILOT_PORTAL_ROOT"] = "/progress"
        api["volumes"] = [
            {
                "type": "bind",
                "source": str(progress_dir),
                "target": "/progress",
                "read_only": True,
            },
        ]
        services["api"] = api
        migrator = copy.deepcopy(api)
        migrator["profiles"] = ["tools"]
        migrator["environment"] = {
            **{
                k: v
                for k, v in api["environment"].items()
                if k
                in (
                    "FINCOPILOT_APP_ENV",
                    "FINCOPILOT_DATA_MODE",
                    "FINCOPILOT_INSTANCE_ID",
                )
            },
            "FINCOPILOT_MIGRATION_DATABASE_URL": base["services"]["runner"]["environment"][
                "FINCOPILOT_MIGRATION_DATABASE_URL"
            ],
        }
        migrator.pop("healthcheck")
        migrator["command"] = ["fincopilot-api", "migrate"]
        services["migrate"] = migrator
        labels = {"cv.fincopilot.test-run": nonce}
        common = {
            "labels": labels,
            "networks": ["private"],
            "cap_drop": ["ALL"],
            "security_opt": ["no-new-privileges:true"],
            "restart": "no",
        }
        realm = json.loads(
            (S.ROOT / "infrastructure/compose/fincopilot-dev-realm.json").read_text()
        )
        subject = str(uuid4())
        realm["users"][0]["id"] = subject
        realm["users"][0]["credentials"][0]["value"] = values["FINCOPILOT_DEMO_PASSWORD"]
        if platform_registry:
            invitee = copy.deepcopy(realm["users"][0])
            invitee.update(
                id=str(uuid4()), username="first-admin", email="first-admin@example.invalid"
            )
            invitee["credentials"][0]["value"] = secrets.token_hex(32)
            realm["users"].append(invitee)
            participant = copy.deepcopy(invitee)
            participant.update(
                id=str(uuid4()), username="staff-invitee", email="staff-invitee@example.invalid"
            )
            participant["credentials"][0]["value"] = secrets.token_hex(32)
            realm["users"].append(participant)
        realm["registrationAllowed"] = True
        if email_lifecycle:
            configure_email_lifecycle_realm(realm)
        realm["clients"] = [
            {"clientId": "fincopilot-api", "enabled": True, "bearerOnly": True},
            {
                "clientId": "fincopilot-bff",
                "enabled": True,
                "protocol": "openid-connect",
                "publicClient": False,
                "clientAuthenticatorType": "client-secret",
                "secret": values["OIDC_CLIENT_SECRET"],
                "standardFlowEnabled": True,
                "directAccessGrantsEnabled": False,
                "serviceAccountsEnabled": False,
                "implicitFlowEnabled": False,
                "fullScopeAllowed": False,
                "redirectUris": ["http://localhost:13000/api/auth/callback"],
                "webOrigins": [],
                "defaultClientScopes": ["web-origins", "acr", "basic", "email"],
                "optionalClientScopes": [],
                "attributes": {
                    "pkce.code.challenge.method": "S256",
                    "post.logout.redirect.uris": "http://localhost:13000/login",
                    "access.token.lifespan": "300",
                },
                "protocolMappers": [
                    {
                        "name": "fincopilot-api-audience",
                        "protocol": "openid-connect",
                        "protocolMapper": "oidc-audience-mapper",
                        "consentRequired": False,
                        "config": {
                            "included.client.audience": "fincopilot-api",
                            "id.token.claim": "false",
                            "access.token.claim": "true",
                        },
                    }
                ],
            },
        ]
        if email_lifecycle:
            realm["id"] = "fc-" + nonce
            realm.setdefault("attributes", {})["fincopilot.capture.instance"] = nonce
            realm["clients"][1]["protocolMappers"].append(
                {
                    "name": "owned-revocation-bff-audience",
                    "protocol": "openid-connect",
                    "protocolMapper": "oidc-audience-mapper",
                    "consentRequired": False,
                    "config": {
                        "included.client.audience": "fincopilot-bff",
                        "id.token.claim": "false",
                        "access.token.claim": "true",
                        "introspection.token.claim": "true",
                    },
                }
            )
            api["environment"]["FINCOPILOT_SANDBOX_CREDENTIAL_REVOCATION"] = "true"
        if phone_lifecycle:
            delivery_key = secrets.token_hex(32)
            api["environment"]["FINCOPILOT_SANDBOX_PHONE"] = "true"
            realm["attributes"]["fincopilot.phone.instance"] = nonce
            realm.update(
                registrationAllowed=False,
                resetPasswordAllowed=False,
                verifyEmail=False,
                loginWithEmailAllowed=False,
                users=[],
                browserFlow="owned-phone",
                authenticationFlows=[
                    {
                        "alias": "owned-phone",
                        "providerId": "basic-flow",
                        "topLevel": True,
                        "builtIn": False,
                        "authenticationExecutions": [
                            {
                                "authenticator": "fincopilot-phone",
                                "authenticatorFlow": False,
                                "requirement": "REQUIRED",
                                "priority": 10,
                                "userSetupAllowed": False,
                            }
                        ],
                    }
                ],
            )
            realm["clients"][1]["protocolMappers"].append(
                {
                    "name": "owned-phone-proof",
                    "protocol": "openid-connect",
                    "protocolMapper": "oidc-usersessionmodel-note-mapper",
                    "consentRequired": False,
                    "config": {
                        "user.session.note": "fc_phone",
                        "claim.name": "fc_phone",
                        "jsonType.label": "String",
                        "access.token.claim": "true",
                        "id.token.claim": "false",
                    },
                }
            )
        if broker_lifecycle:
            spec = importlib.util.spec_from_file_location(
                "owned_broker", S.ROOT / "scripts/identity-broker-fixture.py"
            )
            broker = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(broker)
            passwords = {actor: secrets.token_hex(32) for actor in broker.ACTORS}
            broker_secret = secrets.token_hex(32)
            upstream = broker.configure(realm, nonce, passwords, broker_secret)
            actors = {}
            if social:
                spec = importlib.util.spec_from_file_location(
                    "social_fixture", S.ROOT / f"scripts/owned-{social}.py"
                )
                module_social = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module_social)
                broker.social_fixture(realm, upstream, social, module_social.SUBJECTS)
                actors = {
                    name: secrets.token_hex(32)
                    for name in sorted(set(module_social.SUBJECTS) | {"cancel"})
                }
                services["social"] = broker.private_service(
                    common, S.ROOT, api["image"], social, broker_secret, actors
                )
                api["environment"]["FINCOPILOT_SANDBOX_SOCIAL"] = "true"
            else:
                upstream_dir = private / "upstream"
                upstream_dir.mkdir(mode=0o700)
                upstream_file = write_realm_fixture(upstream_dir, upstream)
        realm_file = write_realm_fixture(private, realm)
        services["keycloak"] = {
            **common,
            "image": "quay.io/keycloak/keycloak:26.8.2@sha256:7e66a96e4739239070aeaf72e4c5decf0f7f682cfc725b9f7ea2b336eaba38b3",
            "mem_limit": "640m",
            "cpus": 1.0,
            "command": ["start-dev", "--import-realm"],
            "environment": {
                **issuer_logging_environment(
                    capture_delivery or phone_lifecycle or broker_lifecycle
                ),
                "KC_DB": "postgres",
                "KC_DB_URL": "jdbc:postgresql://postgres:5432/keycloak_dev",
                "KC_DB_USERNAME": "keycloak_dev",
                "KC_DB_PASSWORD": values["KEYCLOAK_DB_PASSWORD"],
                "KC_HOSTNAME": "http://localhost:18080",
                "KC_HTTP_ENABLED": "true",
                "KC_HEALTH_ENABLED": "true",
                "KC_BOOTSTRAP_ADMIN_USERNAME": "p238-owned-operator",
                "KC_BOOTSTRAP_ADMIN_PASSWORD": values["KEYCLOAK_ADMIN_PASSWORD"],
                "JAVA_OPTS_KC_HEAP": "-Xms96m -Xmx256m",
                "FINCOPILOT_DEMO_PASSWORD": values["FINCOPILOT_DEMO_PASSWORD"],
                "OIDC_CLIENT_SECRET": values["OIDC_CLIENT_SECRET"],
            },
            "volumes": [
                str(realm_file) + ":/opt/keycloak/data/import/realm.json:ro",
                str(S.ROOT / "infrastructure/compose/keycloak-health.sh")
                + ":/opt/fincopilot-health.sh:ro",
            ],
            "healthcheck": {
                "test": ["CMD", "bash", "/opt/fincopilot-health.sh"],
                "interval": "5s",
                "timeout": "4s",
                "retries": 40,
            },
        }
        if email_lifecycle:
            services["keycloak"]["image"] = "fincopilot-keycloak-revocation-test:dev"
            if not customer_enrollment_only and not phone_lifecycle and not broker_lifecycle:
                services["keycloak"]["environment"][
                    "KC_SPI_EVENTS_LISTENER__FINCOPILOT_CREDENTIAL_REVOCATION__REFRESH_OVERLAP"
                ] = nonce
            services["keycloak"]["environment"].update(
                {
                    "KC_SPI_EVENTS_LISTENER__FINCOPILOT_CREDENTIAL_REVOCATION__ENVIRONMENT": "synthetic-owned",
                    "KC_SPI_EVENTS_LISTENER__FINCOPILOT_CREDENTIAL_REVOCATION__INSTANCE_ID": nonce,
                    "KC_SPI_EVENTS_LISTENER__FINCOPILOT_CREDENTIAL_REVOCATION__REALM_ID": "fc-"
                    + nonce,
                    "KC_SPI_EVENTS_LISTENER__FINCOPILOT_CONTACT_NOTICE__ENVIRONMENT": "synthetic-owned",
                    "KC_SPI_EVENTS_LISTENER__FINCOPILOT_CONTACT_NOTICE__INSTANCE_ID": nonce,
                    "KC_SPI_EVENTS_LISTENER__FINCOPILOT_CONTACT_NOTICE__REALM_ID": "fc-" + nonce,
                }
            )
        if phone_lifecycle:
            services["keycloak"]["healthcheck"]["retries"] = 46
            services["keycloak"]["environment"].update(
                {
                    "KC_SPI_AUTHENTICATOR__FINCOPILOT_PHONE__ENVIRONMENT": "synthetic-owned",
                    "KC_SPI_AUTHENTICATOR__FINCOPILOT_PHONE__INSTANCE_ID": nonce,
                    "KC_SPI_AUTHENTICATOR__FINCOPILOT_PHONE__DELIVERY_KEY": delivery_key,
                    "KC_SPI_AUTHENTICATOR__FINCOPILOT_PHONE__INDEX_KEY": secrets.token_hex(32),
                    "KC_SPI_AUTHENTICATOR__FINCOPILOT_PHONE__RECOVERY_KEY": secrets.token_hex(32),
                }
            )
        if broker_lifecycle:
            issuer = services["keycloak"]
            if social:
                issuer["environment"]["FC_SOCIAL_PROVIDER"] = social
                # V1 always retains upstream tokens even when storeToken is false.
                issuer["environment"]["KC_FEATURES"] = "identity-brokering-api:v2"
            else:
                issuer["volumes"].append(
                    str(upstream_file) + ":/opt/keycloak/data/import/owned-upstream-realm.json:ro"
                )
            issuer["healthcheck"]["retries"] = 46
            issuer["environment"].update(
                {
                    "KC_SPI_AUTHENTICATOR__FINCOPILOT_BROKER__ENVIRONMENT": "synthetic-owned",
                    "KC_SPI_AUTHENTICATOR__FINCOPILOT_BROKER__INSTANCE_ID": nonce,
                    "KC_LOG_LEVEL": "WARN,org.keycloak.events:OFF,org.keycloak.services:OFF,org.keycloak.broker:OFF",
                }
            )
        services["web"] = {
            **common,
            "image": "fincopilot-web-tenant-test:dev",
            "mem_limit": "192m",
            "read_only": True,
            "tmpfs": ["/tmp:size=32m,mode=1777"],
            "healthcheck": {
                "test": [
                    "CMD",
                    "node",
                    "-e",
                    "fetch('http://localhost:3000/login').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))",
                ],
                "interval": "3s",
                "timeout": "3s",
                "retries": 20,
            },
        }
        gateway_file = S.ROOT / "infrastructure/compose/Caddyfile"
        if social:
            gateway_source = broker.social_gateway(gateway_file.read_text(), social)
            gateway_file = private / "Caddyfile"
            with gateway_file.open("x") as stream:
                stream.write(gateway_source)
                os.fchmod(stream.fileno(), 0o644)
        services["gateway"] = {
            **common,
            "image": "docker.io/library/caddy:2.11.9-alpine@sha256:003a97808e781aa9f7e75cc2f43d34d461099031faf5e20faefb9f61126836f0",
            "user": "1000:1000",
            "read_only": True,
            "mem_limit": "48m",
            "networks": ["private", "loopback"],
            "ports": ["127.0.0.1::8080", "127.0.0.1::8082"],
            "tmpfs": [
                "/data:uid=1000,gid=1000,size=1m",
                "/config:uid=1000,gid=1000,size=1m",
            ],
            "volumes": [str(gateway_file) + ":/etc/caddy/Caddyfile:ro"],
        }
        config = {
            "services": services,
            "networks": {
                "private": {"internal": True, "labels": labels},
                "loopback": {"internal": False, "labels": labels},
            },
        }
        if fixture:
            fixture.postgres_data_path.mkdir(mode=0o700)
            privacy = private / "privacy-native"
            privacy.mkdir(mode=0o700)
            result = subprocess.run(
                ["sudo", "-n", "chown", "10001:10001", "--", str(privacy)], capture_output=True
            )
            if result.returncode:
                raise S.StackError("Owned hosted private storage preparation unavailable")
            hosted_service_configuration(services, fixture)
            import_tools.create_storage(fixture)
            import_tools.mount(services, fixture, S.ROOT)
        compose_file = private / "compose.json"
        compose_file.write_text(json.dumps(config))
        compose_file.chmod(0o600)

        def compose(*args, timeout=60, stdin=None):
            return S.docker(
                "compose",
                "--project-name",
                project,
                "--env-file",
                str(env_file),
                "-f",
                str(compose_file),
                *args,
                values=values,
                timeout=timeout,
                stdin=stdin,
            )

        def ownership():
            ids = S.docker(
                "ps", "-aq", "--filter", "label=com.docker.compose.project=" + project
            ).split()
            inspected = json.loads(S.docker("inspect", *ids)) if ids else []
            for item in inspected:
                if item["Config"]["Labels"].get("cv.fincopilot.test-run") != nonce:
                    raise S.StackError("Refused: isolated identity container ownership mismatch.")
            names = S.docker("network", "ls", "--format", "{{.Name}}").splitlines()
            expected = {
                project + "_" + suffix: suffix == "private"
                for suffix in ("private", "loopback")
                if project + "_" + suffix in names
            }
            if expected:
                networks = json.loads(S.docker("network", "inspect", *expected))
                if len(networks) != len(expected) or {n["Name"] for n in networks} != set(expected):
                    raise S.StackError("Refused: isolated identity networks unavailable.")
                for network in networks:
                    if (
                        network["Labels"].get("cv.fincopilot.test-run") != nonce
                        or network["Internal"] != expected[network["Name"]]
                    ):
                        raise S.StackError("Refused: isolated identity network ownership mismatch.")
            return [item for item in inspected if item["State"]["Running"]]

        if S.docker("ps", "-aq", "--filter", "label=com.docker.compose.project=" + project).strip():
            raise S.StackError("Refused: isolated identity project already exists.")
        print(
            "Building separate identity test tags sequentially; live tags unchanged.",
            flush=True,
        )
        build_review_image("api", values)
        build_review_image("web", values)
        if email_lifecycle:
            # Serialized by this script's existing compact-VM verification lock.
            S.docker(
                "build",
                "--platform",
                "linux/amd64",
                "--file",
                "infrastructure/keycloak-revocation/Dockerfile",
                "--tag",
                "fincopilot-keycloak-revocation-test:dev",
                ".",
                values=values,
                timeout=1200,
            )
            policy_image = json.loads(
                S.docker("image", "inspect", "fincopilot-keycloak-revocation-test:dev")
            )[0]
            if (
                policy_image["Config"]["Labels"].get("cv.fincopilot.identity-policy")
                != "owned-credential-revocation-v1"
                or policy_image["Config"]["Labels"].get("cv.fincopilot.issuer-version") != "26.8.2"
            ):
                raise S.StackError("Owned revocation issuer image attestation failed")
        capture = hosted = None
        enrollment_milestone_path = None
        try:
            if capture_delivery:
                spec = importlib.util.spec_from_file_location(
                    "capture_harness", S.ROOT / "scripts/identity-capture-harness.py"
                )
                capture_module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(capture_module)
                source_spec = importlib.util.spec_from_file_location(
                    "capture_source", S.ROOT / "scripts/review-source.py"
                )
                source = importlib.util.module_from_spec(source_spec)
                source_spec.loader.exec_module(source)
                image = json.loads(S.docker("image", "inspect", "fincopilot-api-tenant-test:dev"))[
                    0
                ]
                fingerprint = source.image_fingerprint(S.ROOT, "api")
                if image["Config"]["Labels"].get("cv.fincopilot.review-source") != fingerprint:
                    raise S.StackError("Owned capture API image source mismatch")
                config["services"]["capture"] = capture_module.capture_service(image["Id"], nonce)
                compose_file.write_text(json.dumps(config))
                compose_file.chmod(0o600)
                capture = capture_module.CaptureHarness(
                    root=S.ROOT,
                    private=private,
                    project=project,
                    nonce=nonce,
                    image_id=image["Id"],
                    fingerprint=fingerprint,
                    values=values,
                    compose_file=compose_file,
                    env_file=env_file,
                    docker=S.docker,
                    ownership=ownership,
                    email_lifecycle=email_lifecycle,
                )
            if (capture_delivery and email_lifecycle) or social:
                enrollment_run = str(uuid4()) if social else capture._run
                enrollment_api = config["services"]["api"]
                enrollment_api["environment"].update(
                    {
                        "FINCOPILOT_CUSTOMER_ENROLLMENT_CONTROL_FILE": "/tmp/customer-enrollment-native/control.json",
                        "FINCOPILOT_ENROLLMENT_FIXTURE_RUN": enrollment_run,
                    }
                )
                startup = enrollment_api["command"][2]
                marker = "os.execvp('fincopilot-api',['fincopilot-api','serve'])"
                if startup.count(marker) != 1:
                    raise S.StackError("Owned enrollment startup source changed")
                prepare = """enrollment=Path('/tmp/customer-enrollment-native');enrollment.mkdir(mode=0o700)
enrollment_control=enrollment/'control.json'
enrollment_control.write_text(json.dumps({'app_env':'development','data_mode':'synthetic','instance_id':os.environ['FINCOPILOT_INSTANCE_ID'],'run_id':os.environ['FINCOPILOT_ENROLLMENT_FIXTURE_RUN'],'master_key':secrets.token_hex(32)}))
enrollment_control.chmod(0o600)
"""
                enrollment_api["command"][2] = startup.replace(marker, prepare + marker)
                compose_file.write_text(json.dumps(config))
                compose_file.chmod(0o600)
            print(
                "Starting disposable PG/Redis/Keycloak with synthetic credentials.",
                flush=True,
            )
            try:
                compose(
                    "up",
                    "-d",
                    "--wait",
                    "--wait-timeout",
                    "90",
                    "postgres",
                    "redis",
                    timeout=120,
                )
                if fixture:
                    import_tools.create_worker_role(compose, ownership, nonce, worker_password)
                compose("run", "--rm", "--no-deps", "migrate", timeout=60)
                if fixture:

                    def assign_api_owner(path):
                        if path != fixture.descriptor_path or path.is_symlink():
                            raise S.StackError("Owned hosted descriptor path denied")
                        result = subprocess.run(
                            ["sudo", "-n", "chown", "10001:10001", "--", str(path)],
                            capture_output=True,
                        )
                        if result.returncode:
                            raise S.StackError("Owned hosted descriptor ownership unavailable")

                    hosted = HostedControl(
                        fixture, module, compose, ownership, nonce, subject, str(uuid4())
                    )
                    hosted.bootstrap(assign_api_owner, expected_origin=expected_origin)
                    module.write_private(
                        private / "runtime.private.json",
                        {
                            "subject": subject,
                            "configuration_id": hosted.configuration_id,
                            "project": project,
                            "worker_principal_id": worker_principal_id,
                        },
                    )
                    hosted.imports = import_tools.ImportControl(
                        hosted,
                        S.ROOT,
                        worker_principal_id=worker_principal_id,
                        worker_password=worker_password,
                    )
                    hosted.imports.enroll()
                    worker_password = None
                if social:
                    compose("up", "-d", "--no-deps", "social")
                start_identity_services(compose)
            except S.StackError:
                print_startup_diagnostics(project, nonce)
                raise
            ownership()
            probe_source = (S.ROOT / "scripts/probe-identity-provider.py").read_text()
            catalog = json.loads(
                compose(
                    "exec",
                    "-T",
                    "api",
                    "python",
                    "-c",
                    probe_source,
                    stdin=json.dumps(
                        {
                            "instance_id": nonce,
                            "password": values["KEYCLOAK_ADMIN_PASSWORD"],
                            **({"owned_broker": True} if broker_lifecycle else {}),
                            **({"social": social} if social else {}),
                        }
                    ),
                    timeout=40,
                )
            )
            if (
                catalog.get("scope") != "owned-L1-installed-catalog-only"
                or catalog.get("version") != "26.8.2"
            ):
                raise S.StackError("Missing source-pinned internal identity catalog evidence")
            print("IDENTITY_CATALOG " + json.dumps(catalog, sort_keys=True), flush=True)
            ports = [compose("port", "gateway", str(p)).strip() for p in (8082, 8080)]
            if any(
                not re.fullmatch(r"127\.0\.0\.1:[0-9]+", p)
                or p.split(":")[1] in ("13000", "18000", "18080")
                for p in ports
            ):
                raise S.StackError("Refused: invalid isolated identity loopback binding.")
            if broker_lifecycle:
                if catalog.get("owned_broker") is not True:
                    raise S.StackError("Missing broker attestation")
                proof = broker_browser(ports, passwords, social, actors)
                ownership()
                verify_broker_storage(compose, realm, upstream, social)
                proof["issuer_storage_verified"] = True
                if social:
                    spec = importlib.util.spec_from_file_location(
                        "social_admission", S.ROOT / "scripts/customer-enrollment-control.py"
                    )
                    control = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(control)
                    ids = {u["username"]: str(UUID(u["id"])) for u in realm["users"]}
                    winner = compose(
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
                        stdin=f"BEGIN READ ONLY; SELECT user_id FROM federated_identity WHERE identity_provider='owned-{social}' AND federated_user_id='{module_social.SUBJECTS['minimal']}'; ROLLBACK;",
                    ).strip()
                    if winner not in (ids["local"], ids["other"]):
                        raise S.StackError("Unknown race winner")
                    operator = dict(
                        nonce=nonce,
                        run_id=enrollment_run,
                        admin_subject=ids["other"],
                        customer_subject=ids["local"],
                        compose=compose,
                    )
                    ownership()
                    admission = control.operate("begin", **operator)
                    actor = "minimal" if winner == ids["local"] else "upstream"
                    joined = broker_browser(ports, passwords, social, actors, admission, actor)
                    ownership()
                    # No delivery bridge runs in this mode. Confirm that no invitation
                    # or private custody exists before authorizing P2-41 teardown.
                    opened = next(
                        str(UUID(t["id"]))
                        for t in admission["tenants"]
                        if t["mode"] == "open_customer"
                    )
                    receipt = compose(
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
                        stdin=f"""BEGIN READ ONLY;
                        SELECT NOT EXISTS(SELECT 1 FROM app.customer_invitations)
                          AND count(*)=1 AND bool_and(m.tenant_id='{opened}'::uuid
                            AND m.role='tenant_user' AND m.status='active'
                            AND e.state='completed' AND e.workspace_id IS NOT NULL)
                        FROM app.users u JOIN app.tenant_memberships m ON m.user_id=u.id
                        JOIN app.customer_enrollments e ON (e.tenant_id,e.user_id)=(m.tenant_id,m.user_id)
                        WHERE u.oidc_issuer='http://localhost:18080/realms/fincopilot-dev'
                          AND u.oidc_subject='{ids["local"]}';
                        ROLLBACK;""",
                    )
                    if receipt.strip() != "t":
                        raise S.StackError("Owned social enrollment receipt unavailable")
                    control.operate("end", custody_closed=True, **operator)
                    proof.update(joined)
                    proof["provider"] = social
                checked = ("api", "keycloak", "web", "gateway") + (("social",) if social else ())
                for service in checked:
                    logs = compose("logs", "--no-color", "--tail", "2000", service)
                    if (
                        len(logs) > 2000000
                        or any(
                            value in logs
                            for value in [
                                *passwords.values(),
                                *actors.values(),
                                broker_secret,
                                "same@owned.invalid",
                            ]
                        )
                        or re.search(
                            r"\beyJ[\w-]+\.[\w-]+\.[\w-]+|(?:password|code|client_secret|access_token)=[^ &\s]+",
                            logs,
                        )
                    ):
                        raise S.StackError("Private broker log check failed")
                print("BROKER_VERIFIED " + json.dumps(proof, sort_keys=True), flush=True)
                return
            if phone_lifecycle:
                if catalog.get("phone_or_sms_verifier_catalogue_present") is not True:
                    raise S.StackError("Owned phone verifier missing")
                spec = importlib.util.spec_from_file_location(
                    "phone_harness", S.ROOT / "scripts/identity-phone-harness.py"
                )
                phone = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(phone)
                image_ids = {
                    item["Image"]
                    for item in ownership()
                    if item["Config"]["Labels"]["com.docker.compose.service"] == "api"
                }
                if len(image_ids) != 1 or image_ids != {
                    json.loads(S.docker("image", "inspect", api["image"]))[0]["Id"]
                }:
                    raise S.StackError("Owned phone API mismatch")
                phone.run_phone(
                    S.ROOT,
                    project,
                    nonce,
                    private,
                    ports,
                    delivery_key,
                    image_ids.pop(),
                    project + "_private",
                )
                return
            if hosted:
                hosted_loop(
                    hosted,
                    {
                        "phase": "register_and_login_required",
                        "web_binding": ports[0],
                        "issuer_binding": ports[1],
                        "run_directory": str(private),
                        "expected_connectivity_origin": hosted.expected_connectivity_origin,
                    },
                )
                return
            control = private / "control.py"
            # Test-only operator control, guarded by exact project/nonce at every call.
            control.write_text(
                """import sys,json,re,hashlib,importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location('stack',ROOT+'/scripts/dev-stack.py');s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
project=PROJECT;nonce=NONCE;cmd=json.load(sys.stdin)
ids=s.docker('ps','-q','--filter','label=com.docker.compose.project='+project).split()
assert len(ids)==6
assert all(x['Config']['Labels'].get('cv.fincopilot.test-run')==nonce for x in json.loads(s.docker('inspect',*ids)))
def safe_failure(kind,error,traceback):
 category='guard' if issubclass(kind,AssertionError) else 'control'
 if isinstance(error,s.StackError):
  state=re.search(r'ERROR:\\s+([A-Z0-9]{5})\\b',str(error))
  category='sql-'+state.group(1) if state else 'command'
 sys.stderr.write('fixture-control-'+category+'\\n')
sys.excepthook=safe_failure
def compose(*args,stdin=None):
 if 'psql' in args:
  index=args.index('psql')+1
  args=(*args[:index],'-v','VERBOSITY=sqlstate',*args[index:])
 return s.docker('compose','--project-name',project,'--env-file',ENV,'-f',COMPOSE,*args,stdin=stdin)
if cmd['op']=='presentation_available':
 # Operator-only function, never an HTTP flag. The exact disposable project /
 # nonce ownership check above applies before this isolated rollout mutation.
 assert type(cmd.get('enabled')) is bool
 enabled='true' if cmd['enabled'] else 'false'
 compose('exec','-T','postgres','psql','-U','fincopilot_admin','-d','fincopilot_demo','-X','-v','ON_ERROR_STOP=1',stdin='SELECT app.presentation_set_availability('+enabled+');')
elif cmd['op']=='public_brand':
 assert set(cmd)=={'op','phase'} and cmd['phase'] in ('enroll','suspend_second','restore_second','restore')
 # Fixed nonce-owned fixture tenants and genuine issuer subject only. Never
 # accept caller IDs, grant financial rights or modify the shared review realm.
 actor="(SELECT id FROM app.users WHERE oidc_issuer='http://localhost:18080/realms/fincopilot-dev' AND oidc_subject='"+SUBJECT+"')"
 tenants="SELECT id FROM app.tenants WHERE slug IN('fincopilot','harbor-review') ORDER BY slug"
 sql=""
 if cmd['phase']=='enroll':
  sql="SELECT app.platform_management_enroll(jsonb_build_object('user_id',"+actor+",'capability','configuration_publish','scope_kind','tenant','tenant_id',id,'expected_revision',0)) FROM ("+tenants+") fixture_tenants;"
 elif cmd['phase'] in ('suspend_second','restore_second'):
  status='suspended' if cmd['phase']=='suspend_second' else 'active'
  sql="UPDATE app.tenants SET status='"+status+"',version=version+1 WHERE slug='harbor-review' AND status<>'"+status+"';"
 else:
  sql="SELECT app.platform_management_revoke(jsonb_build_object('grant_id',id,'expected_revision',revision)) FROM app.platform_management_grants WHERE user_id="+actor+" AND capability='configuration_publish' AND scope_kind='tenant' AND tenant_id IN("+tenants+") AND status='active';"
 compose('exec','-T','postgres','psql','-U','fincopilot_migrator','-d','fincopilot_demo','-X','-v','ON_ERROR_STOP=1',stdin=sql)
elif REGISTRY_MODE and cmd == {'op':'registry_enroll'}:
 actor="(SELECT id FROM app.users WHERE oidc_issuer='http://localhost:18080/realms/fincopilot-dev' AND oidc_subject='"+SUBJECT+"')"
 sql="SELECT app.platform_management_enroll(jsonb_build_object('user_id',"+actor+",'capability',cap,'scope_kind','platform','tenant_id',NULL,'expected_revision',0)) FROM unnest(ARRAY['registry_read','tenant_lifecycle','first_admin_bootstrap']) cap;"
 compose('exec','-T','postgres','psql','-U','fincopilot_migrator','-d','fincopilot_demo','-X','-v','ON_ERROR_STOP=1',stdin=sql)
elif REGISTRY_MODE and cmd in ({'op':'registry_findings'},{'op':'registry_findings_revoke'}):
 actor="(SELECT id FROM app.users WHERE oidc_issuer='http://localhost:18080/realms/fincopilot-dev' AND oidc_subject='"+SUBJECT+"')"
 target="(SELECT id FROM app.tenants WHERE slug='estuary-test')"
 if cmd['op']=='registry_findings':
  sql="SELECT app.operations_enroll(jsonb_build_object('user_id',"+actor+",'capability',cap,'scope_kind','tenant','tenant_id',"+target+",'expected_revision',0)) FROM unnest(ARRAY['finding_read','finding_write']) cap;"
  sql+="SELECT app.operations_enroll(jsonb_build_object('user_id',"+actor+",'capability',cap,'scope_kind','platform','tenant_id',NULL,'expected_revision',0)) FROM unnest(ARRAY['technical_read','incident_read','incident_write']) cap;"
 else:
  sql="SELECT app.operations_revoke(jsonb_build_object('grant_id',id,'expected_revision',revision)) FROM app.operations_grants WHERE user_id="+actor+" AND status='active' AND ((scope_kind='tenant' AND tenant_id="+target+" AND capability IN ('finding_read','finding_write')) OR (scope_kind='platform' AND tenant_id IS NULL AND capability IN ('technical_read','incident_read','incident_write')));"
 compose('exec','-T','postgres','psql','-U','fincopilot_migrator','-d','fincopilot_demo','-X','-v','ON_ERROR_STOP=1',stdin=sql)
elif REGISTRY_MODE and cmd in ({'op':'registry_incident_open'},{'op':'registry_incident_clear'},{'op':'registry_publication'},{'op':'registry_publication_revoke'}):
 actor="(SELECT id FROM app.users WHERE oidc_issuer='http://localhost:18080/realms/fincopilot-dev' AND oidc_subject='"+SUBJECT+"')"
 incident=cmd['op'].startswith('registry_incident')
 slug='fincopilot' if incident else 'estuary-test'
 target="(SELECT id FROM app.tenants WHERE slug='"+slug+"' AND status='active')"
 where=" WHERE user_id="+actor+" AND tenant_id="+target+" AND capability='configuration_publish' AND scope_kind='tenant'"
 def enroll_config(rev):
  return "SELECT app.platform_management_enroll(jsonb_build_object('user_id',"+actor+",'capability','configuration_publish','scope_kind','tenant','tenant_id',"+target+",'expected_revision',"+str(rev)+"));"
 if cmd['op']=='registry_incident_open':
  sql=enroll_config(0)+"UPDATE app.platform_management_grants SET status='quarantined', revision=revision+1"+where+" AND status='active' AND revision=1;"
 elif cmd['op']=='registry_publication':
  sql=enroll_config(0)
 else:
  sql=(enroll_config(2) if incident else '')+"SELECT app.platform_management_revoke(jsonb_build_object('grant_id',id,'expected_revision',revision)) FROM app.platform_management_grants"+where+" AND status='active';"
 compose('exec','-T','postgres','psql','-U','fincopilot_migrator','-d','fincopilot_demo','-X','-v','ON_ERROR_STOP=1',stdin='BEGIN;'+sql+'COMMIT;')
elif REGISTRY_MODE and cmd == {'op':'registry_staff'}:
 import runpy
 # Same isolated bootstrap as seed_finance. Migrator cannot SET ROLE fincopilot_app.
 sql=runpy.run_path(ROOT+'/scripts/staff-readiness.py')['fixture']()
 compose('exec','-T','postgres','psql','-U','fincopilot_admin','-d','fincopilot_demo','-X','-v','ON_ERROR_STOP=1',stdin=sql)
elif REGISTRY_MODE and cmd == {'op':'registry_statistics'}:
 actor="(SELECT id FROM app.users WHERE oidc_issuer='http://localhost:18080/realms/fincopilot-dev' AND oidc_subject='"+SUBJECT+"')"
 target="(SELECT id FROM app.tenants WHERE slug='estuary-test' AND status='active')"
 sql="SELECT app.operations_enroll(jsonb_build_object('user_id',"+actor+",'capability','statistics_read','scope_kind','tenant','tenant_id',"+target+",'expected_revision',0));"
 member="(SELECT id FROM app.users WHERE oidc_issuer='http://localhost:18080/realms/fincopilot-dev' AND oidc_subject='"+STAFF_MEMBER+"')"
 sql+="SELECT app.operations_enroll(jsonb_build_object('user_id',"+member+",'capability','statistics_read','scope_kind','tenant','tenant_id',"+target+",'expected_revision',0));"
 sql+="SELECT app.publish_synthetic_statistics("+target+",clock_timestamp(),'complete',(SELECT jsonb_agg(jsonb_build_object('client',gen_random_uuid(),'kind','customer','permitted',true,'prior',false,'previous',true,'current',true,'activity','week','onboarded',true,'sync','fresh','outcome','success','accounts',jsonb_build_array(jsonb_build_object('canonical',gen_random_uuid(),'usage','personal')))) FROM generate_series(1,10)));"
 compose('exec','-T','postgres','psql','-U','fincopilot_migrator','-d','fincopilot_demo','-X','-v','ON_ERROR_STOP=1',stdin=sql)
elif cmd['op'] in ('management_enroll','management_revoke'):
 # Protected operator fixture only, bound to this run's actual OIDC principal.
 actor="(SELECT id FROM app.users WHERE oidc_issuer='http://localhost:18080/realms/fincopilot-dev' AND oidc_subject='"+SUBJECT+"')"
 if cmd['op']=='management_enroll':
  sql="SELECT app.platform_management_enroll(jsonb_build_object('user_id',"+actor+",'capability','registry_read','scope_kind','platform','tenant_id',NULL,'expected_revision',0));"
 else:
  sql="SELECT app.platform_management_revoke(jsonb_build_object('grant_id',(SELECT id FROM app.platform_management_grants WHERE user_id="+actor+" AND capability='registry_read' AND scope_kind='platform' AND status='active'),'expected_revision',1));"
 compose('exec','-T','postgres','psql','-U','fincopilot_migrator','-d','fincopilot_demo','-X','-v','ON_ERROR_STOP=1',stdin=sql)
elif cmd['op'] in ('enroll','enroll_context_member','seed_member','revoke','suspend','seed_finance','share_business','seed_portal','portal_reviewer'):
 sql="SELECT id FROM app.tenants WHERE slug='fincopilot';"
 tenant=compose('exec','-T','postgres','psql','-U','fincopilot_admin','-d','fincopilot_demo','-XAtqc',sql).strip()
 assert re.fullmatch(r'[a-f0-9-]{36}',tenant)
 if cmd['op']=='enroll':
  sql="INSERT INTO app.tenants(id,slug,display_name) VALUES ('"+PARTNER+"','harbor-review','Harbor'); INSERT INTO app.tenant_settings(tenant_id,display_name,accent_color,canvas_color,text_color,features) VALUES ('"+PARTNER+"','Harbor','#7a3f18','#fff7ed','#332419','{\\"workspace_management\\":true}'); "
  for t,role in [(tenant,'tenant_user'),(PARTNER,'tenant_admin')]:
   sql+="INSERT INTO app.tenant_memberships(tenant_id,user_id,role) SELECT '"+t+"',id,'"+role+"' FROM app.users WHERE oidc_issuer='http://localhost:18080/realms/fincopilot-dev' AND oidc_subject='"+SUBJECT+"'; "
 elif cmd['op']=='enroll_context_member':
  # Existing tenant_user role only, for a newly registered synthetic principal.
  # No membership in another principal's financial workspace is created.
  member=cmd['member']
  assert re.fullmatch(r'[a-f0-9-]{36}',member)
  sql="INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES ('"+tenant+"','"+member+"','tenant_user');"
 elif cmd['op']=='seed_member':
  member=cmd['member']
  assert member=='23100000-0000-4000-8000-000000000001'
  # Earlier suspension evidence is complete. Restore only this nonce-owned
  # fixture tenant before its separate membership scenario; no runtime bypass.
  sql="UPDATE app.tenants SET status='active' WHERE id='"+PARTNER+"'; INSERT INTO app.users(id,oidc_issuer,oidc_subject) VALUES ('"+member+"','http://localhost:18080/realms/fincopilot-dev','p231-owned-participant'); INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES ('"+PARTNER+"','"+member+"','tenant_user');"
 elif cmd['op']=='seed_portal':
  sql="INSERT INTO app.projects(id,tenant_id,name) VALUES ('HOSTED_PROJECT','"+tenant+"','Financial Copilot review'); INSERT INTO app.project_memberships(tenant_id,project_id,user_id,role) SELECT '"+tenant+"','HOSTED_PROJECT',id,'owner' FROM app.users WHERE oidc_subject='"+SUBJECT+"'; INSERT INTO app.feedback_notes(tenant_id,project_id,author_id,target,kind,title,body,visibility) SELECT '"+tenant+"','HOSTED_PROJECT',id,'project','implementation_note','Internal hosted sentinel','Synthetic internal implementation note.','internal' FROM app.users WHERE oidc_subject='"+SUBJECT+"';"
 elif cmd['op']=='portal_reviewer':
  sql="UPDATE app.project_memberships SET role='reviewer',version=version+1 WHERE project_id='HOSTED_PROJECT';"
 elif cmd['op']=='seed_finance':
  workspace=cmd['workspace']
  assert re.fullmatch(r'[a-f0-9-]{36}',workspace)
  namespace='HOSTED_NAMESPACE'
  account=json.dumps({'external_id':'hosted-cash','name':'Synthetic hosted cash','currency':'USD','currency_exponent':2,'account_type':'checking','ownership':'individual','usage':'personal'})
  facts=json.dumps({'amount_minor':'-9007199254740993','source_amount_minor':'-9007199254740993','source_sign':'debit_negative','currency':'USD','currency_exponent':2,'transaction_date':'2026-11-25','status':'posted','merchant_name':None,'provider_category':None})
  balance=json.dumps({'currency':'USD','currency_exponent':2,'current_minor':'100','available_minor':None,'credit_limit_minor':None,'available_credit_minor':None,'observed_at':None})
  sql="BEGIN; INSERT INTO app.provider_namespaces(id,tenant_id,provider,environment,configuration_ref) VALUES ('"+namespace+"','"+tenant+"','mock','synthetic','reviewed_hosted'); SET LOCAL ROLE fincopilot_app; "
  sql+="SELECT set_config('fincopilot.user_id',(SELECT id::text FROM app.users WHERE oidc_issuer='http://localhost:18080/realms/fincopilot-dev' AND oidc_subject='"+SUBJECT+"'),true); SELECT * FROM app.verify_tenant('"+tenant+"'); SELECT set_config('fincopilot.tenant_id','"+tenant+"',true); "
  sql+="DO $$ DECLARE link uuid; account uuid; BEGIN link=app.finance_connection('"+workspace+"','"+namespace+"','hosted-link'); account=app.finance_account('"+workspace+"',link,'"+account+"'::jsonb); PERFORM app.finance_import('"+workspace+"',account,'hosted-source',0,'"+facts+"'::jsonb); PERFORM app.finance_balance('"+workspace+"',account,'hosted-observation','"+balance+"'::jsonb); END $$; COMMIT;"
 elif cmd['op']=='share_business':
  workspace,business,recipient=[cmd[x] for x in ('workspace','business','recipient')]
  assert all(re.fullmatch(r'[a-f0-9-]{36}',x) for x in (workspace,business,recipient))
  facts=json.dumps({'amount_minor':'-120000','source_amount_minor':'-120000','source_sign':'debit_negative','currency':'USD','currency_exponent':2,'transaction_date':'2026-11-25','status':'posted','merchant_name':'Synthetic shared business merchant','provider_category':None})
  classification=json.dumps({'purpose':'unknown','category':None,'economic_type':'expense','tax_review_status':'not_reviewed','source_revision':1,'classification_revision':0,'provenance':'user_confirmed','confidence':None,'model_version':None})
  parts=json.dumps([{'workspace_id':business,'amount_minor':'-84000','currency':'USD','currency_exponent':2,'purpose':'business'},{'workspace_id':workspace,'amount_minor':'-36000','currency':'USD','currency_exponent':2,'purpose':'personal'}])
  # Maintenance enrolls a synthetic fixture only. Every financial operation and
  # grant below runs as the real Owner through the accepted restricted functions.
  sql="BEGIN; INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES ('"+tenant+"','"+recipient+"','tenant_user'); INSERT INTO app.memberships(id,tenant_id,workspace_id,user_id,role) VALUES (gen_random_uuid(),'"+tenant+"','"+business+"','"+recipient+"','Accountant'); SET LOCAL ROLE fincopilot_app; "
  sql+="SELECT set_config('fincopilot.user_id',(SELECT id::text FROM app.users WHERE oidc_subject='"+SUBJECT+"'),true); SELECT * FROM app.verify_tenant('"+tenant+"'); SELECT set_config('fincopilot.tenant_id','"+tenant+"',true); "
  sql+="DO $$ DECLARE account uuid; target uuid; snapshot jsonb; BEGIN SELECT id INTO STRICT account FROM app.accounts WHERE source_workspace_id='"+workspace+"' AND external_id='hosted-cash'; target=app.finance_import('"+workspace+"',account,'hosted-business-portion',0,'"+facts+"'::jsonb); PERFORM app.finance_classify('"+workspace+"',target,'"+classification+"'::jsonb); snapshot=app.attribution_snapshot(target); PERFORM app.attribution_review(target,snapshot->>'input_token',(snapshot->>'review_revision')::integer,'mixed','confirmed',gen_random_uuid(),'"+parts+"'::jsonb); snapshot=app.attribution_snapshot(target); PERFORM app.business_projection_grant(target,snapshot->>'input_token','"+business+"','"+recipient+"',gen_random_uuid()); END $$; COMMIT;"
 elif cmd['op']=='revoke': sql="UPDATE app.tenant_memberships SET status='revoked' WHERE tenant_id='"+tenant+"';"
 else: sql="UPDATE app.tenants SET status='suspended' WHERE id='"+PARTNER+"';"
 compose('exec','-T','postgres','psql','-U','fincopilot_admin','-d','fincopilot_demo','-X','-v','ON_ERROR_STOP=1',stdin=sql)
elif cmd['op']=='expire':
 assert re.fullmatch(r'[a-f0-9]{64}',cmd['cookie'])
 key='fc:'+nonce+':auth:session:'+hashlib.sha256(cmd['cookie'].encode()).hexdigest()
 assert compose('exec','-T','redis','sh','-ec','REDISCLI_AUTH="$REDIS_PASSWORD" redis-cli EXPIRE '+key+' 1').strip()=='1'
else: raise ValueError('Unsupported fixture action')
print('ok')
""".replace("ROOT", repr(str(S.ROOT)))
                .replace("project=PROJECT", "project=" + repr(project))
                .replace("REGISTRY_MODE", repr(platform_registry))
                .replace("NONCE", repr(nonce))
                .replace("ENV", repr(str(env_file)))
                .replace("COMPOSE", repr(str(compose_file)))
                .replace("PARTNER", repr(str(uuid4())))
                .replace("SUBJECT", repr(subject))
                .replace("STAFF_MEMBER", repr(participant["id"] if platform_registry else None))
                .replace("HOSTED_NAMESPACE", str(uuid4()))
                .replace("HOSTED_PROJECT", str(uuid4()))
            )
            control.chmod(0o600)
            compile(control.read_text(), str(control), "exec")
            # Private, generated synthetic metric DTOs only. Never auth/session
            # material or raw diagnostics on stdout; preserve for adapter replay.
            diagnostic_dir = Path(
                tempfile.mkdtemp(
                    prefix="p21727-synthetic-ui-",
                    dir=private if platform_registry or demo_matrix else private.parent,
                )
            )
            diagnostic_dir.chmod(0o700)
            (diagnostic_dir / "identity-provider.json").write_text(
                json.dumps(catalog), encoding="utf-8"
            )
            (diagnostic_dir / "identity-provider.json").chmod(0o600)
            payload = {
                "web": "http://" + ports[0],
                "idp": "http://" + ports[1],
                "control": str(control),
                "password": values["FINCOPILOT_DEMO_PASSWORD"],
                "registration_password": secrets.token_hex(32),
                "username": "tenant-review-" + secrets.token_hex(8),
                "diagnostic_path": str(diagnostic_dir / "unified.json"),
                "public_brand": not capture_delivery,
            }
            if email_lifecycle and not customer_enrollment_only:
                preflight_credential_revocation(capture, capture_module)
            if capture is not None:
                payload["capture_control"] = str(capture.start_supervisor())
            if email_lifecycle:
                bridge_spec = importlib.util.spec_from_file_location(
                    "enrollment_bridge", S.ROOT / "scripts/customer-enrollment-bridge.py"
                )
                bridge_module = importlib.util.module_from_spec(bridge_spec)
                bridge_spec.loader.exec_module(bridge_module)
                payload["enrollment_control"] = str(
                    bridge_module.write_bridge(
                        private=private,
                        root=S.ROOT,
                        project=project,
                        nonce=nonce,
                        run_id=capture._run,
                        admin_subject=subject,
                        api_image_id=image["Id"],
                        api_fingerprint=fingerprint,
                        env_file=env_file,
                        compose_file=compose_file,
                        capture_control=Path(payload["capture_control"]),
                    )
                )
                payload["enrollment_run_id"] = capture._run
                enrollment_milestone_path = diagnostic_dir / "customer-enrollment.json"
                payload["enrollment_evidence_path"] = str(enrollment_milestone_path)
                payload["email_lifecycle"] = True
                if customer_enrollment_only:
                    payload["customer_enrollment_only"] = True
                payload["recovery_password"] = secrets.token_hex(32)

            def browser_run(options, seconds):
                command = ["node", "apps/web/tests/tenant-identity.mjs"]
                if native_matrix:
                    # No input or synthetic values are interpolated into shell code.
                    # Browser and reader share a private display and session bus.
                    command = [
                        "xvfb-run",
                        "-a",
                        "-s",
                        "-screen 0 1600x1200x24 -nolisten tcp",
                        "dbus-run-session",
                        "--",
                        "sh",
                        "-ec",
                        'export AT_SPI_BUS_ADDRESS="$DBUS_SESSION_BUS_ADDRESS" '
                        'FINCOPILOT_MATRIX_DISPLAY="$DISPLAY" LANG=C.UTF-8; '
                        "at-spi2-registryd >/dev/null 2>&1 & registry=$!; "
                        "trap 'kill \"$registry\" 2>/dev/null || true' EXIT; "
                        '"$@"',
                        "demo-matrix",
                        *command,
                    ]
                return subprocess.run(
                    command,
                    cwd=S.ROOT,
                    input=json.dumps(options),
                    text=True,
                    capture_output=True,
                    timeout=seconds,
                )

            if demo_matrix:
                result = browser_run(
                    {
                        **payload,
                        "demo_matrix": True,
                        "native_matrix": native_matrix,
                        "personas": list(DEMO_CONTEXTS),
                        "public_brand": False,
                    },
                    1800,
                )
                if result.returncode:
                    marker = re.search(
                        r"(?m)^Tenant identity check failed at: ((?:P2-24 |P2-17 fresh |hosted |A B |anonymous |explicit |one-use |concurrent |isolated |launch)[a-zA-Z0-9 /-]{0,155}) last HTTP",
                        result.stderr,
                    )
                    print("Matrix stage: " + (marker[1] if marker else "browser"), flush=True)
                    print(
                        "Matrix diagnostics",
                        [
                            code
                            for code in (
                                "TimeoutError",
                                "TypeError",
                                "ERR_MODULE_NOT_FOUND",
                                "EACCES",
                                "xvfb-run: error",
                                "ReferenceError",
                                "SyntaxError",
                                "ENOENT",
                                "Tenant identity check failed",
                                "unhandled",
                                "uncaught",
                                "P2-17",
                                "P2-24",
                            )
                            if code in result.stderr
                        ],
                        flush=True,
                    )
                    print(
                        json.dumps(closed_browser_failure(result.stderr, result.returncode)),
                        flush=True,
                    )
                    raise S.StackError("Isolated demo matrix failed")
                validate_demo_matrix(json.loads(result.stdout))
                print(
                    "PASS six personas in both presentations and all 36 context selections",
                    flush=True,
                )
                return
            if platform_registry:
                result = browser_run(
                    {
                        **payload,
                        "platform_registry": True,
                        "recipient": invitee["id"],
                        "participant_subject": participant["id"],
                        "participant_password": participant["credentials"][0]["value"],
                        "recipient_password": invitee["credentials"][0]["value"],
                    },
                    240,
                )
                if result.returncode:
                    marker = re.search(r"^registry-stage: ([a-z-]{1,48})$", result.stderr, re.M)
                    print("Registry failure: " + (marker[1] if marker else "browser"), flush=True)
                    raise S.StackError("Isolated platform registry browser verification failed")
                if json.loads(result.stdout) != {"platform_registry": True}:
                    raise S.StackError("Incomplete registry verification")
                print("Isolated OIDC platform registry verification passed.", flush=True)
                return
            budget = browser_suite_timeout(
                capture_delivery, email_lifecycle, customer_enrollment_only
            )
            lifecycle = {}
            restart = None
            if email_lifecycle and not customer_enrollment_only:
                started = time.monotonic()
                result = browser_run(
                    {**payload, "lifecycle_only": True, "action_expiry": action_expiry}, budget
                )
                remaining = budget - (time.monotonic() - started)
                if result.returncode == 0:
                    lifecycle = json.loads(result.stdout)
                    if (
                        set(lifecycle) != {"identity_capture", "customer_enrollment"}
                        or remaining <= 0
                    ):
                        raise S.StackError("Incomplete isolated lifecycle stage")
                    if action_expiry:
                        validate_action_expiry(lifecycle["identity_capture"])
                        customer = validated_customer_enrollment_summary(
                            lifecycle["customer_enrollment"]
                        )
                        if not (
                            capture.cleanup_verified
                            and capture.logs_verified
                            and read_customer_enrollment_milestone(enrollment_milestone_path)
                            == customer
                        ):
                            raise S.StackError("Action expiry cleanup or enrollment missing")
                        print(
                            "IDENTITY_ACTION_EXPIRY "
                            + json.dumps(lifecycle["identity_capture"], sort_keys=True),
                            flush=True,
                        )
                        return
                    validated_email_lifecycle_summary(lifecycle["identity_capture"])
                    validated_customer_enrollment_summary(lifecycle["customer_enrollment"])
                    if capture.refresh_overlap() != "MATCHED":
                        raise S.StackError("Missing issuer-confirmed password refresh overlap")
                    print("IDENTITY_RESTART checking old and current session", flush=True)
                    restart = capture.verify_restart()
                    preflight_credential_revocation(capture, capture_module)
                    print("IDENTITY_RESTART verified, running tenant regression", flush=True)
                    result = browser_run(
                        {
                            k: v
                            for k, v in payload.items()
                            if k
                            in {
                                "web",
                                "idp",
                                "control",
                                "password",
                                "registration_password",
                                "username",
                                "diagnostic_path",
                                "public_brand",
                            }
                        },
                        remaining,
                    )
            else:
                result = browser_run(payload, budget)
            if result.returncode:
                # Closed diagnostic categories and static SQL function names;
                # never persist/print raw PostgreSQL logs, statements or values.
                database_logs = compose("logs", "--no-color", "--tail", "500", "postgres")
                database_categories = [
                    category
                    for category, marker in (
                        ("statement-timeout", "due to statement timeout"),
                        ("lock-timeout", "due to lock timeout"),
                        ("deadlock", "deadlock detected"),
                        ("ambiguous-column", "is ambiguous"),
                        ("missing-object", "does not exist"),
                        ("multiple-rows", "returned more than one row"),
                        ("invalid-transaction", "current transaction is aborted"),
                    )
                    if marker in database_logs
                ]
                database_functions = sorted(
                    set(
                        re.findall(
                            r"PL/pgSQL function ([a-z_][a-z0-9_.]{0,79})\([^\n)]*\) line [0-9]+",
                            database_logs,
                        )
                    )
                )[:12]
                database_summary = {
                    "categories": database_categories,
                    "functions": database_functions,
                }
                (diagnostic_dir / "database.json").write_text(
                    json.dumps(database_summary), encoding="utf-8"
                )
                (diagnostic_dir / "database.json").chmod(0o600)
                message = result.stderr.strip()
                safe = re.search(
                    r"Tenant identity check failed at: [a-zA-Z0-9 /-]{1,240}\.", message
                )
                if safe:
                    message = safe.group(0)
                    diagnostic = compose("logs", "--no-color", "--tail", "100", "api")
                    rejected = re.findall(
                        r"callback_rejected stage=(state|exchange|access|id_token)\b",
                        diagnostic,
                    )
                    if rejected:
                        message = message[:-1] + " server " + rejected[-1].replace("_", " ") + "."
                    provider_logs = compose("logs", "--no-color", "--tail", "100", "keycloak")
                    provider_errors = re.findall(r'error="?([a-z_]+)"?', provider_logs)
                    if provider_errors:
                        message = (
                            message[:-1]
                            + " provider "
                            + provider_errors[-1].replace("_", " ")
                            + "."
                        )
                    raise S.StackError(message)
                print(
                    "ISOLATED_BROWSER_FAILURE "
                    + json.dumps(
                        closed_browser_failure(result.stderr, result.returncode), sort_keys=True
                    ),
                    flush=True,
                )
                raise S.StackError(
                    "Isolated hosted identity browser check failed; sensitive output suppressed."
                )
            summary = json.loads(result.stdout)
            if lifecycle.keys() & summary.keys():
                raise S.StackError("Unexpected duplicate lifecycle result")
            summary.update(lifecycle)
            if not summary.get("passed"):
                raise S.StackError("Incomplete hosted identity evidence.")
            if email_lifecycle:
                customer_proof = validated_customer_enrollment_summary(
                    summary.get("customer_enrollment")
                )
                if read_customer_enrollment_milestone(enrollment_milestone_path) != customer_proof:
                    raise S.StackError("Customer enrollment evidence changed")
            if capture_delivery:
                if not capture.cleanup_verified or not capture.logs_verified:
                    raise S.StackError("Missing owned capture cleanup/secret-log verification")
                evidence = {
                    **(
                        validated_customer_enrollment_probe(summary.get("identity_capture"))
                        if customer_enrollment_only
                        else validated_email_lifecycle_summary(summary.get("identity_capture"))
                        if email_lifecycle
                        else validated_capture_summary(summary.get("identity_capture"))
                    ),
                    "secret_log_leak_detected": False,
                }
                if email_lifecycle and not customer_enrollment_only:
                    if restart is None:
                        raise S.StackError("Missing restart evidence")
                    evidence["issuer_refresh_overlap"] = True
                    evidence["issuer_restart"] = restart
                proof = diagnostic_dir / (
                    "customer-enrollment-probe.json"
                    if customer_enrollment_only
                    else "email-lifecycle-probe.json"
                    if email_lifecycle
                    else "identity-capture.json"
                )
                proof.write_text(json.dumps(evidence, sort_keys=True))
                proof.chmod(0o600)
                print(
                    (
                        "CUSTOMER_ENROLLMENT_PROBE "
                        if customer_enrollment_only
                        else "EMAIL_LIFECYCLE_PROBE "
                        if email_lifecycle
                        else "IDENTITY_CAPTURE "
                    )
                    + json.dumps(evidence, sort_keys=True),
                    flush=True,
                )
            print(
                "PASS actual isolated Keycloak OIDC/PKCE, registration, immutable principal and no automatic enrollment.",
                flush=True,
            )
            print(
                "PASS explicit A/B sessions, stale proofs/CSRF/foreign scope denial, revocation and suspension.",
                flush=True,
            )
            print(
                "PASS tenant-isolated Owner creation/personal/household/two businesses, selector/Unified/settings, stale versions/drafts and cross-tenant denial.",
                flush=True,
            )
            print(
                "PASS actual nine-phase repository snapshot, persisted project feedback after reload and internal-note denial after reviewer role change.",
                flush=True,
            )
            print(
                "PASS real tenant financial reads/exact huge money/null balance/user classification and cross-tenant/admin denial; hosted logout/replay and actual Redis TTL expiry.",
                flush=True,
            )
            if summary.get("privacy_lifecycle") is not True:
                raise S.StackError("Missing hosted privacy lifecycle evidence.")
            if (
                summary.get("context_dashboards") is not True
                or summary.get("modern_presentation") is not True
            ):
                raise S.StackError("Missing actual context dashboard/presentation evidence.")
            print(
                "PASS actual recipient granted summary/minimization/revocation; isolated multi-business Owner/Unified dashboards with separate currencies.",
                flush=True,
            )
            print(
                "PASS actual Modern persistence/canonical transaction parity, protected rollout fallback and new-principal default.",
                flush=True,
            )
            print(
                "PASS actual Keycloak forced reauthentication, signed fresh action proof, one-use queued export and mobile privacy controls.",
                flush=True,
            )
            if summary.get("platform_management") is not True:
                raise S.StackError("Missing actual separate manual management authority evidence")
            if not capture_delivery:
                expected_brand_fields = {
                    "passed",
                    "two_public_brands",
                    "public_projection_safe",
                    "write_guards",
                    "closed_registration_existing_login",
                    "unavailable_entries",
                    "stale_callback_rejected",
                    "membership_inventory_unchanged",
                    "no_automatic_join_request",
                    "saved_presentation_preserved",
                    "cleanup_verified",
                }
                brand_evidence = summary.get("public_brand")
                if (
                    not isinstance(brand_evidence, dict)
                    or set(brand_evidence) != expected_brand_fields
                    or any(value is not True for value in brand_evidence.values())
                ):
                    raise S.StackError("Missing actual published-brand browser evidence")
                print("PUBLIC_BRAND " + json.dumps(brand_evidence, sort_keys=True), flush=True)
            print(
                "PASS actual current management grant without financial selection, no role inference, exact capability and revocation denial.",
                flush=True,
            )
            if summary.get("tenant_member_management") is not True:
                raise S.StackError("Missing actual tenant member administration evidence.")
            print(
                "PASS actual administrator directory, confirmed membership changes, last-admin rejection, self-demotion and stale browser denial.",
                flush=True,
            )
            if summary.get("data_access_privacy") is not True:
                raise S.StackError(
                    "Missing actual customer access transparency/withdrawal evidence."
                )
            print(
                "PASS actual customer review transparency, confirmed withdrawal, retained Owner access and mobile privacy layout.",
                flush=True,
            )
        finally:
            original_failure = sys.exc_info()[0] is not None
            capture_cleanup_failed = False
            customer_milestone = None
            customer_milestone_invalid = False
            if capture is not None:
                if email_lifecycle and original_failure:
                    try:
                        print(
                            "IDENTITY_REFRESH_OVERLAP " + capture.refresh_overlap(),
                            capture._refresh_stage,
                            flush=True,
                        )
                    except Exception:
                        print("IDENTITY_REFRESH_OVERLAP unavailable", flush=True)
                    try:
                        print(
                            "IDENTITY_LEASE_FINISH_DIAGNOSTIC "
                            + json.dumps(capture.lease_finish_diagnostic(), sort_keys=True),
                            flush=True,
                        )
                    except Exception:
                        print("IDENTITY_LEASE_FINISH_DIAGNOSTIC unavailable", flush=True)
                    try:
                        print(
                            "IDENTITY_NOTICE_DIAGNOSTIC " + json.dumps(capture.notice_diagnostic()),
                            flush=True,
                        )
                    except Exception:
                        print("IDENTITY_NOTICE_DIAGNOSTIC unavailable", flush=True)
                    try:
                        diagnostic = capture.revocation_diagnostic()
                        print(
                            "IDENTITY_REVOCATION_DIAGNOSTIC "
                            + json.dumps(diagnostic, sort_keys=True),
                            flush=True,
                        )
                    except Exception:
                        print("IDENTITY_REVOCATION_DIAGNOSTIC unavailable", flush=True)
                try:
                    capture.close()
                except Exception:
                    capture_cleanup_failed = True
                print(
                    "IDENTITY_CAPTURE_LIFECYCLE "
                    + json.dumps(capture.lifecycle_proof(), sort_keys=True),
                    flush=True,
                )
                print(
                    "IDENTITY_CAPTURE_LOG_FINDINGS "
                    + json.dumps(capture.log_findings(), sort_keys=True),
                    flush=True,
                )
                if enrollment_milestone_path is not None and os.path.lexists(
                    enrollment_milestone_path
                ):
                    try:
                        customer_milestone = read_customer_enrollment_milestone(
                            enrollment_milestone_path
                        )
                    except Exception:
                        customer_milestone_invalid = True
            if fixture and not fixture.teardown_safe:
                try:
                    hosted.cleanup()
                except Exception:
                    pass
                if not fixture.teardown_safe:
                    ownership()
                    try:
                        compose("stop", "--timeout", "15", timeout=60)
                    except Exception:
                        pass  # A failed stop never authorizes deleting sole recovery state.
                    print('QUILTT_HOSTED {"phase":"cleanup_pending","retained":true}', flush=True)
                    raise S.StackError(
                        "Owned hosted cleanup pending; private SQL and keys retained"
                    ) from None
            ownership()
            compose("down", "--timeout", "15", timeout=60)
            if S.docker(
                "ps", "-aq", "--filter", "label=com.docker.compose.project=" + project
            ).strip():
                raise S.StackError("Isolated identity cleanup incomplete.")
            if fixture:
                hosted_dispose(fixture)
            print(
                "Removed only disposable identity resources; shared realm/users/DB/runtime untouched.",
                flush=True,
            )
            if (
                customer_milestone is not None
                and not capture_cleanup_failed
                and capture is not None
            ):
                lifecycle = capture.lifecycle_proof()
                if lifecycle["cleanup_verified"] is True and lifecycle["logs_verified"] is True:
                    print(
                        "CUSTOMER_ENROLLMENT_MILESTONE "
                        + json.dumps(
                            {
                                "evidence": customer_milestone,
                                "whole_identity_run_passed": not original_failure,
                            },
                            sort_keys=True,
                        ),
                        flush=True,
                    )
            if customer_milestone_invalid:
                print("CUSTOMER_ENROLLMENT_MILESTONE unavailable", flush=True)
                if not original_failure:
                    raise S.StackError("Customer enrollment milestone unavailable")
            if capture_cleanup_failed and not original_failure:
                raise S.StackError("Owned identity capture cleanup could not be verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--capture-delivery",
        action="store_true",
        help="Approved private capture fixture; no external delivery",
    )
    parser.add_argument(
        "--email-lifecycle",
        action="store_true",
        help="Owned capture-only email/password/reset probe; remaining P2-42 criteria stay pending",
    )
    parser.add_argument(
        "--customer-enrollment",
        action="store_true",
        help="Owned P2-41 verified email/signup and customer enrollment only; not credential recovery or revocation proof",
    )
    parser.add_argument(
        "--quiltt-hosted-run-dir",
        type=Path,
        help="Owned prepared private Quiltt carrier directory; interactive operator pipe",
    )
    parser.add_argument(
        "--quiltt-expected-origin",
        choices=tuple(HOSTED_REFERENCES),
        help="Required for MX and Finicity. Must match the private prepared fixture.",
    )
    parser.add_argument(
        "--quiltt-hosted-cleanup",
        type=Path,
        help="Cleanup only an exact retained owned Quiltt carrier",
    )
    parser.add_argument(
        "--email-action-expiry",
        action="store_true",
        help="Isolated native expired reset/contact actions only, separate from the full lifecycle",
    )
    parser.add_argument(
        "--phone-lifecycle", action="store_true", help="Disposable synthetic phone verifier only"
    )
    parser.add_argument(
        "--broker-lifecycle", action="store_true", help="Owned internal OIDC broker only"
    )
    parser.add_argument("--social-apple", dest="social", action="store_const", const="apple")
    parser.add_argument("--social-google", dest="social", action="store_const", const="google")
    parser.add_argument("--social-facebook", dest="social", action="store_const", const="facebook")
    parser.add_argument("--platform-registry", action="store_true", help="Isolated P2-48 registry")
    parser.add_argument("--demo-matrix", action="store_true", help="Isolated P2-24 financial views")
    parser.add_argument(
        "--demo-matrix-native", action="store_true", help="Private Xvfb, Chromium zoom and Orca"
    )
    arguments = parser.parse_args()
    if (arguments.demo_matrix or arguments.demo_matrix_native) and len(sys.argv) != 2:
        parser.error("Select demo matrix alone")
    if arguments.quiltt_expected_origin is not None and arguments.quiltt_hosted_run_dir is None:
        parser.error("--quiltt-expected-origin requires --quiltt-hosted-run-dir")
    if arguments.platform_registry and len(sys.argv) != 2:
        parser.error("Select platform registry verification alone")
    if arguments.social and len(sys.argv) != 2:
        parser.error("Select social verification alone")
    if arguments.broker_lifecycle and len(sys.argv) != 2:
        parser.error("Select broker verification alone")
    if arguments.phone_lifecycle and len(sys.argv) != 2:
        parser.error("Select phone verification alone")
    if arguments.email_action_expiry and (
        arguments.customer_enrollment
        or arguments.capture_delivery
        or arguments.email_lifecycle
        or arguments.quiltt_hosted_run_dir
        or arguments.quiltt_hosted_cleanup
    ):
        parser.error("Select action expiry alone")
    if arguments.customer_enrollment and (
        arguments.capture_delivery
        or arguments.email_lifecycle
        or arguments.quiltt_hosted_run_dir is not None
        or arguments.quiltt_hosted_cleanup is not None
    ):
        parser.error("--customer-enrollment is an exclusive owned fixture mode")
    try:
        import fcntl

        with (S.ROOT.parent / "deployment-records/backend-verification.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise S.StackError(
                    "Another verification run owns the compact-VM resource lock."
                ) from None
            if arguments.demo_matrix or arguments.demo_matrix_native:
                main(demo_matrix=True, native_matrix=arguments.demo_matrix_native)
            elif arguments.platform_registry:
                main(platform_registry=True)
            elif arguments.social:
                main(social=arguments.social)
            elif arguments.broker_lifecycle:
                main(broker_lifecycle=True)
            elif arguments.phone_lifecycle:
                main(phone_lifecycle=True)
            elif arguments.email_action_expiry:
                main(email_lifecycle=True, action_expiry=True)
            elif arguments.quiltt_hosted_cleanup:
                if (
                    arguments.capture_delivery
                    or arguments.email_lifecycle
                    or arguments.customer_enrollment
                    or arguments.quiltt_hosted_run_dir
                ):
                    raise S.StackError("Hosted cleanup is an exclusive fixture operation")
                hosted_recover(arguments.quiltt_hosted_cleanup)
            else:
                main(
                    capture_delivery=arguments.capture_delivery,
                    hosted_run_dir=arguments.quiltt_hosted_run_dir,
                    quiltt_expected_origin=arguments.quiltt_expected_origin,
                    email_lifecycle=arguments.email_lifecycle,
                    customer_enrollment_only=arguments.customer_enrollment,
                )
    except S.StackError as error:
        raise SystemExit(str(error)) from None
    except Exception as error:
        print_parent_failure(error)
        raise SystemExit(
            "Isolated identity verification failed; credentials/diagnostics suppressed."
        ) from None
