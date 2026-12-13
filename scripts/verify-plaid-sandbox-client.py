#!/usr/bin/env python3
"""Opt-in actual synthetic client/kernel check; no SQL, app admission or deployment."""

import asyncio
import importlib.util
import json
import secrets
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.providers.plaid import ItemCredential, PlaidClient, PlaidConfig, PlaidFailure
from fincopilot_api.providers.plaid_custody import (
    CleanupCustodyProof,
    CurrentCustodyProof,
    PlaidItemBinding,
    PlaidItemVault,
    record_from_storage,
)
from fincopilot_api.providers.plaid_normalization import normalize_plaid
from fincopilot_financial_domain.money import CURRENCIES
from fincopilot_financial_domain.normalization import NormalizationContext, SourceScope
from pydantic import SecretStr


def helper():
    spec = importlib.util.spec_from_file_location(
        "plaid_disposable_probe", Path(__file__).with_name("probe-plaid-sandbox.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def verify(creator, client: PlaidClient) -> dict:
    """A whole owned test Item; generated bindings prove kernel behavior, not RLS."""
    result = {
        "environment": "sandbox",
        "passed": False,
        "stage": "credentials",
        "cleanup": "not_needed",
        "scope": "whole synthetic Item; client and volatile kernel only",
        "durable_custody": False,
        "canonical_persistence": False,
        "hosted_link": False,
    }
    credential = None
    record = None
    vault = PlaidItemVault({1: secrets.token_bytes(32)}, 1)
    try:
        creator.post(
            "/institutions/get_by_id",
            {"institution_id": "ins_109508", "country_codes": ["US"]},
        )
        result["stage"] = "create_synthetic_item"
        result["cleanup"] = "unknown_no_access_token"
        created = creator.post(
            "/sandbox/public_token/create",
            {"institution_id": "ins_109508", "initial_products": ["transactions"]},
        )
        credential = await client.exchange_public_token(SecretStr(created["public_token"]))
        result["cleanup"] = "pending"
        result["stage"] = "whole_item_inventory"
        snapshot = await client.accounts(credential)
        if not snapshot.accounts:
            raise ValueError("Empty synthetic inventory")
        account_ids = {row.account_id: uuid4() for row in snapshot.accounts}
        binding = PlaidItemBinding(
            binding_id=uuid4(),
            tenant_id=uuid4(),
            owner_id=uuid4(),
            configuration_id=uuid4(),
            workspace_id=uuid4(),
            namespace_id=uuid4(),
            item_id=SecretStr(credential.item_id),
            actor_generation=1,
            tenant_generation=1,
            configuration_generation=1,
            source_generation=1,
            credential_generation=1,
            account_ids=tuple(account_ids.values()),
        )
        record = vault.create(binding, credential.access_token)
        payload = record.storage_payload()
        if payload is None or credential.access_token.get_secret_value().encode() in payload:
            raise ValueError("Invalid protected envelope")
        record = record_from_storage(
            binding, revision=record.revision, state="active", tombstone=False, payload=payload
        )
        proof = CurrentCustodyProof(
            binding=binding,
            revision=record.revision,
            state=record.state,
            tombstone=record.tombstone,
            source_authorized=True,
            consent_current=True,
        )
        token = vault.active_token(record, proof, "transactions_sync")
        current = ItemCredential(
            configuration_ref=credential.configuration_ref,
            item_id=credential.item_id,
            access_token=token,
        )
        result["stage"] = "complete_update"
        # A disposable fixture may not have initialized its first transaction
        # batch yet. This small operator-only wait is not product polling or a
        # substitute for the future application freshness/webhook contract.
        for readiness_attempt in range(3):
            update = await client.stage_update(current)
            if update.transactions_update_status != "NOT_READY":
                break
            if readiness_attempt == 2:
                raise PlaidFailure(ErrorCode.UNAVAILABLE, "not_ready")
            await asyncio.sleep(2)
        normalized_count, quarantine_count = 0, 0
        # Only known current inventory can be normalized. No account/Item guessing.
        known = set(account_ids)
        if any(row.account_id not in known for row in (*update.added, *update.modified)):
            raise ValueError("Inventory changed")
        now = datetime.now(timezone.utc)
        for account in snapshot.accounts:
            currency = account.balances.iso_currency_code
            context = NormalizationContext(
                SourceScope(
                    binding.tenant_id,
                    binding.workspace_id,
                    binding.namespace_id,
                    binding.binding_id,
                    account_ids[account.account_id],
                    "plaid",
                    "sandbox",
                    credential.configuration_ref,
                    account.account_id,
                ),
                currency,
                CURRENCIES.get(currency) if currency is not None else None,
                now,
            )
            rows = tuple(
                row
                for row in (*update.added, *update.modified)
                if row.account_id == account.account_id
            )
            for offset in range(0, len(rows), 100):
                batch = normalize_plaid(context, rows[offset : offset + 100])
                normalized_count += len(batch.accepted)
                quarantine_count += len(batch.quarantine)
        restored = vault.quarantine(record, current_tombstone=True)
        try:
            vault.active_token(restored, proof, "transactions_sync")
        except ProviderError as error:
            if error.code != ErrorCode.DENIED:
                raise
        else:
            raise ValueError("Quarantined credential became active")
        result.update(
            stage="complete",
            passed=True,
            account_count=len(snapshot.accounts),
            added_count=len(update.added),
            modified_count=len(update.modified),
            removed_count=len(update.removed),
            completed_pages=update.pages,
            mutation_restarts=update.restarts,
            provider_update_status=update.transactions_update_status,
            fixture_readiness_attempts=readiness_attempt + 1,
            normalized_count=normalized_count,
            quarantined_record_count=quarantine_count,
            private_envelope_roundtrip=True,
            quarantine_denied_read=True,
            authority_evidence="synthetic kernel inputs; not database authorization",
        )
    except Exception as error:
        # No provider exception, validation input, response, token or identifier output.
        result["error_code"] = "CLIENT_CHECK_FAILED"
        if isinstance(error, PlaidFailure):
            # Never reflect an arbitrary exception string or provider message.
            reasons = {
                "unavailable",
                "denied",
                "disconnected",
                "invalid_request",
                "invalid_response",
                "mutation",
                "not_ready",
                "rate_limit",
                "page_limit",
                "disabled",
                "item_not_found",
                "item_expired",
            }
            result["failure_reason"] = error.reason if error.reason in reasons else "unknown"
        result["passed"] = False
    finally:
        if credential is not None:
            try:
                cleanup_credential = credential
                if record is not None:
                    try:
                        record = vault.revoke(
                            record,
                            CleanupCustodyProof(
                                binding=record.binding,
                                revision=record.revision,
                                state=record.state,
                                tombstone=record.tombstone,
                                cleanup_authorized=True,
                            ),
                        )
                        cleanup_token = vault.cleanup_token(
                            record,
                            CleanupCustodyProof(
                                binding=record.binding,
                                revision=record.revision,
                                state=record.state,
                                tombstone=record.tombstone,
                                cleanup_authorized=True,
                            ),
                            "item_remove",
                        )
                        cleanup_credential = ItemCredential(
                            configuration_ref=credential.configuration_ref,
                            item_id=credential.item_id,
                            access_token=cleanup_token,
                        )
                    except Exception:
                        # This disposable command already owns the exact token in
                        # memory. A kernel failure must not prevent its independent
                        # removal path or allow a successful kernel verdict.
                        result.update(kernel_cleanup_failed=True, passed=False)
                await client.remove_item(cleanup_credential)
                result["cleanup"] = "removed"
                try:
                    await client.accounts(credential)
                except PlaidFailure as error:
                    rejected = error.reason == "item_not_found"
                else:
                    rejected = False
                result["removed_token_rejected"] = rejected
                result["passed"] = result["passed"] and rejected
                if record is not None and record.state == "cleanup":
                    record = vault.confirm_removed(
                        record,
                        CleanupCustodyProof(
                            binding=record.binding,
                            revision=record.revision,
                            state=record.state,
                            tombstone=record.tombstone,
                            cleanup_authorized=True,
                        ),
                        verified_item_id=SecretStr(credential.item_id),
                        outcome="removed",
                    )
                    result["cleanup_envelope_discarded"] = record.storage_payload() is None
            except Exception:
                result.update(cleanup="failed_or_unknown", passed=False)
        try:
            await client.aclose()
        except Exception:
            result.update(client_close_failed=True, passed=False)
    return result


def main() -> int:
    if sys.argv[1:] != ["--synthetic-disposable", "--use-local"]:
        print("Requires --synthetic-disposable --use-local.", file=sys.stderr)
        return 2
    try:
        probe = helper()
        probe.ensure_no_cleanup_hold()
        client_id, secret = probe.load_credentials()
        creator = probe.Sandbox(client_id, secret)
        client = PlaidClient(
            PlaidConfig(
                reference="p225_probe",
                client_id=SecretStr(client_id),
                secret=SecretStr(secret),
                enabled=True,
            )
        )
        result = asyncio.run(verify(creator, client))
    except Exception as error:
        result = {"environment": "sandbox", "passed": False, "error_code": "LOCAL_CHECK_FAILED"}
        if getattr(error, "code", None) == "PRIOR_CLEANUP_REQUIRED":
            result.update(
                error_code="PRIOR_CLEANUP_REQUIRED",
                prior_cleanup_pending=True,
                cleanup="not_attempted",
            )
    result["observed_at"] = datetime.now(timezone.utc).isoformat()
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
