#!/usr/bin/env python3
"""Bounded P1-02 observation of owned synthetic FinGoal data, not an adapter."""

import argparse
import hashlib
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "quiltt_experiment", Path(__file__).with_name("experiment-quiltt-sandbox.py")
)
experiment = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(experiment)

SCHEMA = """query {
  transaction: __type(name:"TransactionRemoteDataFingoalEnrichment") {fields {name}}
  response: __type(name:"RemoteDataFingoalEnrichedTransaction") {fields {name}}
}"""
ROWS = """query($after:String) { transactions(first:25,after:$after,sort:DATE_ASC) {
  count edges {node {id amount currencyCode date entryType status provider account {id}
    remoteData {fingoal {enrichment {timestamp response {category isRecurring transactionTags}}}}
  }} pageInfo {hasNextPage endCursor}
}}"""
DENIED = """query($id:ID!) {transaction(id:$id) {
  id remoteData {fingoal {enrichment {response {category}}}}
}}"""


def schema(client):
    code, response = client.request("api", "POST", "/v1/graphql", {"query": SCHEMA})
    experiment.require(code == 200 and isinstance(response, dict) and not response.get("errors"))
    data = response["data"]
    fields = {key: {field["name"] for field in data[key]["fields"]} for key in data}
    experiment.require({"timestamp", "response"} <= fields["transaction"])
    experiment.require({"category", "isRecurring", "transactionTags"} <= fields["response"])
    return {
        "schema_verified": True,
        "selected_response_fields": ["category", "isRecurring", "transactionTags"],
        "confidence_field_exposed": "confidence" in fields["response"],
        "financial_values_queried": False,
    }


def text_or_unknown(value):
    experiment.require(value is None or isinstance(value, str) and len(value) <= 200)
    return bool(value)


def observe(client, state, *, max_pages=80):
    experiment.require(not state.get("cleanup") and len(state["profiles"]) == 2)
    a, b = state["profiles"]
    experiment.require(all(experiment.verify_owner(client, state, p) == 200 for p in (a, b)))
    control = client.gql(b, "query {transactions(first:1) {count} accounts {id} connections {id}}")
    experiment.require(
        control["transactions"]["count"] == 0
        and not control["accounts"]
        and not control["connections"]
    )
    after, total, target = None, None, None
    seen, cursors, facts = set(), set(), []
    counts = dict(
        transactions=0,
        enrichment_records=0,
        enrichment_responses=0,
        categories_present=0,
        recurring_true=0,
        recurring_false=0,
        recurring_unknown=0,
        tagged_transactions=0,
    )
    for page_number in range(1, max_pages + 1):
        page = client.gql(a, ROWS, {"after": after})["transactions"]
        experiment.require(type(page["count"]) is int and page["count"] >= 0)
        if total is None:
            total = page["count"]
        experiment.require(
            total == page["count"] and isinstance(page["edges"], list) and len(page["edges"]) <= 25
        )
        for edge in page["edges"]:
            row = edge["node"]
            experiment.require(row["provider"] == "MOCK" and row["id"] not in seen)
            seen.add(row["id"])
            target = target or row["id"]
            amount = experiment.exact(row["amount"])
            experiment.require(row["entryType"] in {"CREDIT", "DEBIT"})
            experiment.require(amount == 0 or (amount > 0) == (row["entryType"] == "CREDIT"))
            experiment.require(row["status"] in {"PENDING", "POSTED"})
            datetime.strptime(row["date"], "%Y-%m-%d")
            facts.append(
                [
                    row["id"],
                    str(amount),
                    row["currencyCode"],
                    row["date"],
                    row["entryType"],
                    row["status"],
                    row["account"]["id"],
                ]
            )
            counts["transactions"] += 1
            enrichment = ((row.get("remoteData") or {}).get("fingoal") or {}).get("enrichment")
            if enrichment is None:
                continue
            counts["enrichment_records"] += 1
            timestamp = datetime.fromisoformat(enrichment["timestamp"].replace("Z", "+00:00"))
            experiment.require(timestamp.utcoffset() is not None)
            response = enrichment.get("response")
            if response is None:
                continue
            counts["enrichment_responses"] += 1
            counts["categories_present"] += text_or_unknown(response["category"])
            recurring = response["isRecurring"]
            experiment.require(recurring is None or type(recurring) is bool)
            counts[
                "recurring_unknown"
                if recurring is None
                else "recurring_true"
                if recurring
                else "recurring_false"
            ] += 1
            tags = response["transactionTags"]
            experiment.require(tags is None or isinstance(tags, list) and len(tags) <= 100)
            if tags:
                experiment.require(all(isinstance(tag, str) and len(tag) <= 200 for tag in tags))
                counts["tagged_transactions"] += 1
        info = page["pageInfo"]
        experiment.require(type(info["hasNextPage"]) is bool)
        if not info["hasNextPage"]:
            experiment.require(len(seen) == total and total > 0)
            break
        after = info["endCursor"]
        experiment.require(
            bool(page["edges"]) and isinstance(after, str) and after and after not in cursors
        )
        cursors.add(after)
    else:
        raise experiment.Failure("PAGE_LIMIT")
    code, denied = client.request(
        "api", "POST", "/v1/graphql", {"query": DENIED, "variables": {"id": target}}, b["token"]
    )
    experiment.require(
        code == 200
        and isinstance(denied, dict)
        and isinstance(denied.get("data"), dict)
        and "transaction" in denied["data"]
        and denied["data"]["transaction"] is None
    )
    errors = denied.get("errors")
    experiment.require(
        isinstance(errors, list)
        and bool(errors)
        and all(
            error.get("path") == ["transaction"]
            and error.get("extensions", {}).get("code") == "NOT_FOUND"
            for error in errors
        )
    )
    digest = hashlib.sha256(json.dumps(sorted(facts), separators=(",", ":")).encode()).hexdigest()
    previous = state.get("p102_source_digest")
    experiment.require(previous is None or previous == digest)
    # Only a fingerprint enters the existing encrypted journal; no raw facts/categories.
    state["p102_source_digest"] = digest
    experiment.save(state)
    return {
        **counts,
        "pages": page_number,
        "all_mock": True,
        "cross_profile_enrichment_denied": True,
        "empty_control_isolated": True,
        "source_facts_match_previous": previous is not None,
        "provenance": "Quiltt.remoteData.fingoal.enrichment",
        "enrichment_status": "available" if counts["enrichment_responses"] else "pending",
        "confidence_queried": False,
        "raw_values_emitted": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["schema", "observe"])
    parser.add_argument("--verified-sandbox", action="store_true")
    parser.add_argument("--synthetic-disposable", action="store_true")
    args = parser.parse_args(argv)
    if not args.verified_sandbox or not args.synthetic_disposable:
        print("Refused: verified Sandbox and owned disposable synthetic scope required.")
        return 2
    try:
        client = experiment.Client(experiment.access.load_secret())
        result = schema(client) if args.action == "schema" else observe(client, experiment.load())
        print(
            json.dumps(
                {
                    "at": datetime.now(timezone.utc).isoformat(),
                    "api_version": experiment.VERSION,
                    **result,
                }
            )
        )
        return 0
    except (Exception, KeyboardInterrupt):
        print(
            "Enrichment check failed; details suppressed. Preserve journal and run owned cleanup."
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
