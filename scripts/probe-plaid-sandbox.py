#!/usr/bin/env python3
"""Opt-in disposable Plaid Sandbox probe; no product adapter or real bank flow."""

import getpass
import importlib.util
import json
import os
import re
import stat
import sys
import time
import urllib.error
import urllib.request
import warnings
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

BASE = "https://sandbox.plaid.com"
VERSION = "2020-09-14"
PATHS = frozenset(
    {
        "/institutions/get_by_id",
        "/sandbox/public_token/create",
        "/item/public_token/exchange",
        "/accounts/get",
        "/transactions/sync",
        "/item/remove",
    }
)
CODES = frozenset(
    {
        "INVALID_API_KEYS",
        "INVALID_ACCESS_TOKEN",
        "INVALID_PUBLIC_TOKEN",
        "PRODUCT_NOT_READY",
        "PRODUCTS_NOT_SUPPORTED",
        "INVALID_FIELD",
        "INVALID_REQUEST",
        "ITEM_LOGIN_REQUIRED",
        "ITEM_NOT_FOUND",
        "RATE_LIMIT_EXCEEDED",
        "TRANSACTIONS_SYNC_MUTATION_DURING_PAGINATION",
        "INTERNAL_SERVER_ERROR",
    }
)
LOCAL = Path.home() / "FinCopilot" / ".env.plaid-sandbox.dpapi.private.json"
CLEANUP_HOLD_PATH = Path.home() / "FinCopilot" / "artifacts" / "plaid-cleanup-hold.private.json"


def _json_object(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ProbeFailure("UNSAFE_REQUEST")
            result[key] = value
        return result

    def nonfinite(value):
        raise ProbeFailure("UNSAFE_REQUEST")

    value = json.loads(raw, object_pairs_hook=unique, parse_constant=nonfinite)
    if not isinstance(value, dict):
        raise ProbeFailure("UNSAFE_REQUEST")
    return value


def _decrypt_current_user(payload):
    # Reuse the reviewed CurrentUser/UI-forbidden DPAPI primitive. Importing its
    # fixed sibling does not run its CLI or read that provider's custody file.
    spec = importlib.util.spec_from_file_location(
        "plaid_custody_dpapi", Path(__file__).with_name("probe-quiltt-sandbox.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.protect(payload, encrypt=False)


def load_credentials(path=LOCAL, *, decrypt=None):
    """Read only the fixed local Sandbox fixture; never reflect custody failures."""
    try:
        path = Path(path)
        for candidate in (path, *path.parents):
            if candidate.is_symlink() or getattr(candidate, "is_junction", lambda: False)():
                raise ProbeFailure("UNSAFE_REQUEST")
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= 16384:
            raise ProbeFailure("UNSAFE_REQUEST")
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(descriptor, "rb") as stream:
            opened = os.fstat(stream.fileno())
            current = path.lstat()
            if (
                (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino)
                or (current.st_dev, current.st_ino) != (before.st_dev, before.st_ino)
                or not stat.S_ISREG(opened.st_mode)
                or not stat.S_ISREG(current.st_mode)
            ):
                raise ProbeFailure("UNSAFE_REQUEST")
            raw = stream.read(16385)
        if len(raw) > 16384:
            raise ProbeFailure("UNSAFE_REQUEST")
        envelope = _json_object(raw.decode("utf-8-sig"))
        if (
            set(envelope)
            != {"schema_version", "provider", "environment", "protection", "protected_payload"}
            or type(envelope["schema_version"]) is not int
            or envelope["schema_version"] != 1
            or envelope["provider"] != "plaid"
            or envelope["environment"] != "sandbox"
            or envelope["protection"] != "Windows DPAPI CurrentUser"
        ):
            raise ProbeFailure("UNSAFE_REQUEST")
        protected = envelope["protected_payload"]
        if not isinstance(protected, str) or not re.fullmatch(r"(?:[a-fA-F0-9]{2})+", protected):
            raise ProbeFailure("UNSAFE_REQUEST")
        clear = (decrypt or _decrypt_current_user)(bytes.fromhex(protected))
        if not isinstance(clear, bytes) or not 0 < len(clear) <= 16384:
            raise ProbeFailure("UNSAFE_REQUEST")
        # PowerShell SecureString uses UTF-16LE; JSON created by Python uses UTF-8.
        text = clear.decode("utf-16-le") if b"\x00" in clear else clear.decode("utf-8-sig")
        values = _json_object(text.lstrip("\ufeff"))
        if (
            set(values) != {"PLAID_CLIENT_ID", "PLAID_ENV", "PLAID_SECRET"}
            or values["PLAID_ENV"] != "sandbox"
        ):
            raise ProbeFailure("UNSAFE_REQUEST")
        for name, limit in [("PLAID_CLIENT_ID", 128), ("PLAID_SECRET", 256)]:
            value = values[name]
            if (
                not isinstance(value, str)
                or not 0 < len(value) <= limit
                or any(ord(character) < 33 or ord(character) > 126 for character in value)
            ):
                raise ProbeFailure("UNSAFE_REQUEST")
        return values["PLAID_CLIENT_ID"], values["PLAID_SECRET"]
    except Exception:
        raise ProbeFailure("UNSAFE_REQUEST") from None


class ProbeFailure(Exception):
    def __init__(self, code="PROBE_FAILED"):
        self.code = (
            code
            if isinstance(code, str)
            and code
            in CODES
            | {
                "PROBE_FAILED",
                "TRANSPORT_ERROR",
                "INVALID_RESPONSE",
                "UNSAFE_REQUEST",
                "PAGE_LIMIT",
                "EMPTY_TRANSACTIONS",
                "PRIOR_CLEANUP_REQUIRED",
            }
            else "PROBE_FAILED"
        )
        super().__init__(self.code)


def ensure_no_cleanup_hold():
    """A prior unknown Item requires operator cleanup before another acquisition."""
    try:
        CLEANUP_HOLD_PATH.lstat()
    except FileNotFoundError:
        return
    except Exception:
        raise ProbeFailure("PRIOR_CLEANUP_REQUIRED") from None
    raise ProbeFailure("PRIOR_CLEANUP_REQUIRED")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Sandbox:
    def __init__(self, client_id, secret):
        if not client_id or not secret or len(client_id) > 128 or len(secret) > 256:
            raise ProbeFailure("UNSAFE_REQUEST")
        self._credentials = {"client_id": client_id, "secret": secret}
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def __repr__(self):
        return "PlaidSandbox(credentials=suppressed)"

    def post(self, path, payload):
        if path not in PATHS or {"client_id", "secret"} & payload.keys():
            raise ProbeFailure("UNSAFE_REQUEST")
        request = urllib.request.Request(
            BASE + path,
            data=json.dumps({**self._credentials, **payload}).encode(),
            method="POST",
            headers={"Content-Type": "application/json", "Plaid-Version": VERSION},
        )
        try:
            if path == "/sandbox/public_token/create":
                ensure_no_cleanup_hold()
            with self._opener.open(request, timeout=12) as response:
                raw = response.read(4_194_305)
            if len(raw) > 4_194_304:
                raise ProbeFailure("INVALID_RESPONSE")
            result = json.loads(raw, parse_float=Decimal)
            if not isinstance(result, dict):
                raise ProbeFailure("INVALID_RESPONSE")
            return result
        except urllib.error.HTTPError as error:
            try:
                with error:
                    raw = error.read(65537)
                code = "INVALID_RESPONSE" if len(raw) > 65536 else json.loads(raw).get("error_code")
            except Exception:
                code = None
            raise ProbeFailure(code) from None
        except ProbeFailure:
            raise
        except Exception:
            raise ProbeFailure("TRANSPORT_ERROR") from None


def sync(client, token, sleep=time.sleep):
    # Commit each bounded page set only after has_more=false. A mutation restarts
    # the entire current update from its original cursor, never one failed page.
    for _ in range(5):
        cursor = ""
        added, modified, removed = [], [], []
        try:
            for page in range(20):
                result = client.post(
                    "/transactions/sync", {"access_token": token, "cursor": cursor, "count": 100}
                )
                if type(result.get("has_more")) is not bool or not isinstance(
                    result.get("next_cursor"), str
                ):
                    raise ProbeFailure("INVALID_RESPONSE")
                for name, rows in [("added", added), ("modified", modified), ("removed", removed)]:
                    values = result.get(name)
                    if not isinstance(values, list):
                        raise ProbeFailure("INVALID_RESPONSE")
                    rows.extend(values)
                cursor = result["next_cursor"]
                if not result["has_more"]:
                    if added or modified or removed:
                        return added, modified, removed, page + 1
                    break
            else:
                raise ProbeFailure("PAGE_LIMIT")
        except ProbeFailure as error:
            if error.code not in {
                "PRODUCT_NOT_READY",
                "TRANSACTIONS_SYNC_MUTATION_DURING_PAGINATION",
            }:
                raise
        sleep(2)
    raise ProbeFailure("EMPTY_TRANSACTIONS")


def probe(client):
    token = None
    result = {
        "environment": "sandbox",
        "api_version": VERSION,
        "passed": False,
        "stage": "credentials",
        "cleanup": "not_needed",
    }
    try:
        client.post(
            "/institutions/get_by_id", {"institution_id": "ins_109508", "country_codes": ["US"]}
        )
        result["stage"] = "create_synthetic_item"
        # A transport failure may occur after the provider created the Item.
        # Without its access token, disposal cannot be established or retried safely.
        result["cleanup"] = "unknown_no_access_token"
        created = client.post(
            "/sandbox/public_token/create",
            {"institution_id": "ins_109508", "initial_products": ["transactions"]},
        )
        exchanged = client.post(
            "/item/public_token/exchange", {"public_token": created["public_token"]}
        )
        token = exchanged["access_token"]
        if not isinstance(token, str) or not token:
            token = None
            raise ProbeFailure("INVALID_RESPONSE")
        result["cleanup"] = "pending"
        result["stage"] = "read_accounts"
        accounts = client.post("/accounts/get", {"access_token": token})["accounts"]
        if not isinstance(accounts, list) or not accounts:
            raise ProbeFailure("INVALID_RESPONSE")
        missing = 0
        for account in accounts:
            for name in ["available", "current", "limit"]:
                amount = account["balances"].get(name)
                if amount is None:
                    missing += 1
                elif type(amount) is not int and not isinstance(amount, Decimal):
                    raise ProbeFailure("INVALID_RESPONSE")
        result.update(
            {
                "account_count": len(accounts),
                "balance_numbers_exact": True,
                "unknown_balance_fields": missing,
            }
        )
        result["stage"] = "transactions_sync"
        added, modified, removed, pages = sync(client, token)
        if any(
            type(t.get("amount")) is not int and not isinstance(t.get("amount"), Decimal)
            for t in [*added, *modified]
        ):
            raise ProbeFailure("INVALID_RESPONSE")
        result.update(
            {
                "added_count": len(added),
                "modified_count": len(modified),
                "removed_count": len(removed),
                "completed_pages": pages,
                "transaction_numbers_exact": True,
                "passed": True,
                "stage": "complete",
            }
        )
    except ProbeFailure as error:
        result["error_code"] = error.code
        if error.code == "PRIOR_CLEANUP_REQUIRED":
            result.update(
                {"passed": False, "prior_cleanup_pending": True, "cleanup": "not_attempted"}
            )
    except Exception:
        result["error_code"] = "INVALID_RESPONSE"
    finally:
        if token:
            try:
                client.post("/item/remove", {"access_token": token})
                result["cleanup"] = "removed"
                try:
                    client.post("/accounts/get", {"access_token": token})
                except ProbeFailure as error:
                    result["removed_error_code"] = error.code
                    result["removed_token_rejected"] = error.code in {
                        "INVALID_ACCESS_TOKEN",
                        "ITEM_NOT_FOUND",
                    }
                else:
                    result["removed_token_rejected"] = False
                result["passed"] = result["passed"] and result["removed_token_rejected"]
            except Exception:
                result.update({"cleanup": "failed", "passed": False})
    return result


def main():
    arguments = sys.argv[1:]
    if arguments not in (
        ["--synthetic-disposable"],
        ["--synthetic-disposable", "--use-local"],
        ["--use-local", "--synthetic-disposable"],
    ):
        print(
            "Requires --synthetic-disposable [--use-local]; Sandbox test Item only.",
            file=sys.stderr,
        )
        return 2
    try:
        ensure_no_cleanup_hold()
        # Decrypted values never enter argv, environment, logs or a new file.
        if "--use-local" in arguments:
            client_id, secret = load_credentials()
        else:
            if not sys.stdin.isatty():
                raise ProbeFailure("UNSAFE_REQUEST")
            with warnings.catch_warnings():
                warnings.simplefilter("error", getpass.GetPassWarning)
                client_id = getpass.getpass("Plaid client ID (hidden): ")
                secret = getpass.getpass("Plaid Sandbox secret (hidden): ")
        result = probe(Sandbox(client_id, secret))
    except Exception as error:
        result = {
            "environment": "sandbox",
            "passed": False,
            "error_code": "PROBE_FAILED",
            "cleanup": "not_needed",
        }
        if isinstance(error, ProbeFailure) and error.code == "PRIOR_CLEANUP_REQUIRED":
            result.update(
                {
                    "error_code": "PRIOR_CLEANUP_REQUIRED",
                    "prior_cleanup_pending": True,
                    "cleanup": "not_attempted",
                }
            )
    result["observed_at"] = datetime.now(timezone.utc).isoformat()
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
