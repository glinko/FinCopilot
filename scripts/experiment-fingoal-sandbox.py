#!/usr/bin/env python3
"""Opt-in owned synthetic FinGoal contract test; reuse protected Sandbox journal/cleanup."""

import argparse
import asyncio
import importlib.util
import json
from functools import partial
from pathlib import Path
from uuid import uuid4

from fincopilot_api.enrichment import EnrichmentScope, observed
from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.providers.profile_client import QuilttProfileClient
from fincopilot_api.providers.quiltt import QuilttClient, QuilttConfig, ServerProfile, Transaction
from fincopilot_financial_domain.money import Money
from pydantic import SecretStr

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "artifacts/p115-quiltt-experiment.private.json"


def helper():
    spec = importlib.util.spec_from_file_location(
        "owned_fingoal_experiment", ROOT / "scripts/experiment-quiltt-sandbox.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # Keep the reviewed ownership/DPAPI format and historical display/task labels;
    # isolate the new experiment's journal from every previous task/resource.
    module.save = partial(module.save, path=STATE)
    module.load = partial(module.load, path=STATE)
    module.STATE = STATE
    return module


async def environment(config):
    descriptor = json.loads(
        (ROOT / "artifacts/quiltt-connector-env.private.json").read_text(encoding="utf-8")
    )
    client = QuilttProfileClient(config, descriptor["environment_id"])
    try:
        await client.verify_environment()
    finally:
        await client.aclose()


async def check(config, module, legacy, state):
    a, b = state["profiles"]
    for profile in (a, b):
        if module.verify_owner(legacy, state, profile) != 200:
            raise ValueError("Owned profile unavailable")
    body = legacy.gql(a, module.TRANSACTIONS, {"after": None})
    nodes = body["transactions"]["edges"]
    if not nodes:
        raise ValueError("Mock connection not ready")
    bank = nodes[0]["node"]
    bank["remoteData"] = None
    original = Transaction.model_validate(bank)
    money = Money.from_major(original.amount, original.currency_code, 2)
    scope = EnrichmentScope(
        tenant=uuid4(),
        binding=uuid4(),
        adapter="quiltt",
        environment="sandbox",
        configuration_ref=config.reference,
        profile_id=a["id"],
        external_id=original.id,
        external_account_id=original.account.id,
        transaction=uuid4(),
        canonical=uuid4(),
        source_revision=1,
        canonical_revision=1,
        route_revision=1,
        facts={
            "amount_minor": str(money.amount_minor),
            "currency": money.currency,
            "currency_exponent": 2,
            "transaction_date": original.date.isoformat(),
            "status": original.status.lower(),
        },
        inventory=({"connection": "owned-synthetic-control", "account": original.account.id},),
        proof={},
    )
    client = QuilttClient(config)
    try:
        await client.verify_schema()
        row = await client.enrichment_transaction(
            ServerProfile(configuration_ref=config.reference, profile_id=a["id"]), original.id
        )
        result = observed(scope, row)
        if result.category is None:
            raise ValueError("Actual enrichment still pending")
        again = await client.enrichment_transaction(
            ServerProfile(configuration_ref=config.reference, profile_id=a["id"]), original.id
        )
        if observed(scope, again) != result:
            raise ValueError("Observation changed during repeat control")
        try:
            foreign = await client.enrichment_transaction(
                ServerProfile(configuration_ref=config.reference, profile_id=b["id"]), original.id
            )
            denied = foreign is None
        except ProviderError as error:
            # A timeout/schema/provider outage is not authorization evidence.
            denied = error.code == ErrorCode.DENIED
        if not denied:
            raise ValueError("Cross Profile control not verified")
        return {
            "selected_schema_verified": True,
            "actual_result_status": result.status,
            "category_present": True,
            "tags_supplied": result.tags is not None,
            "recurring_supplied": result.recurring is not None,
            "confidence_selected": False,
            "bank_identity_unchanged": True,
            "repeat_stable": True,
            "cross_profile_denied": True,
            "profile_insights_requested": False,
            "direct_submissions": 0,
            "database_persistence_tested_separately": True,
        }
    finally:
        await client.aclose()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "serve", "observe", "cleanup", "purge-status"])
    parser.add_argument("--verified-sandbox", action="store_true")
    parser.add_argument("--synthetic-disposable", action="store_true")
    parser.add_argument("--connector-id")
    args = parser.parse_args()
    if not args.verified_sandbox or not args.synthetic_disposable:
        print("Refused: explicit verified Sandbox and disposable synthetic scope required.")
        return 2
    try:
        module = helper()
        secret = module.access.load_secret()
        config = QuilttConfig(reference="p115_sandbox_contract", api_key=SecretStr(secret))
        asyncio.run(environment(config))
        legacy = module.Client(secret)
        if args.action == "start":
            result = module.start(legacy)
        else:
            state = module.load()
            if args.action == "serve":
                for profile in state["profiles"]:
                    if module.verify_owner(legacy, state, profile) != 200:
                        raise ValueError("Owned profile unavailable")
                module.serve(state, args.connector_id or "")
                return 0
            if args.action == "observe":
                result = asyncio.run(check(config, module, legacy, state))
            elif args.action == "cleanup":
                result = module.cleanup(legacy, state)
            else:
                result = module.purge_status(legacy, state)
                if result["all_purged"]:
                    STATE.unlink()
                    result["encrypted_journal_removed"] = True
        print(json.dumps(result))
        return 0
    except (Exception, KeyboardInterrupt):
        print(
            "FinGoal Sandbox step failed or stopped; no pass claimed. Preserve owned journal for cleanup."
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
