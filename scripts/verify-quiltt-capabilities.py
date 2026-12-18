"""Operator-only P2-28 metadata check. No Profiles, links or financial queries."""

import argparse
import hashlib
import json
import runpy
from pathlib import Path
from typing import Any

from fincopilot_api.quiltt_capabilities import SCHEMA_SHA256

FIELDS = {
    "Connection": "at id provider status",
    "Account": "balance connection currencyCode id kind provider",
    "Balance": "at available current id limit source",
    "Transaction": "account amount currencyCode date description entryType id provider status",
    "TransactionConnection": "edges pageInfo",
    "TransactionEdge": "node",
    "PageInfo": "endCursor hasNextPage",
}
ENUMS = {"ConnectionProvider": {"FINICITY", "MX"}, "ConnectionStatus": {"SYNCING", "SYNCED"}}
QUERY = (
    "query CapabilityContract {"
    + " ".join(
        f'{name}:__type(name:"{name}")'
        + "{fields{name type{kind name ofType{kind name ofType{kind name ofType{kind name}}}}}}"
        for name in FIELDS
    )
    + " "
    + " ".join(f'{name}:__type(name:"{name}")' + "{enumValues{name}}" for name in ENUMS)
    + "}"
)


def signature(t: dict[str, Any]) -> str:
    kind = t["kind"]
    if kind == "NON_NULL":
        return signature(t["ofType"]) + "!"
    if kind == "LIST":
        return "[" + signature(t["ofType"]) + "]"
    if kind not in ("OBJECT", "ENUM", "SCALAR") or not t["name"]:
        raise ValueError
    return f"{kind}:{t['name']}"


def fingerprint(response: dict[str, Any]) -> str:
    if "errors" in response:
        raise ValueError
    data = response["data"]
    selected: dict[str, object] = {}
    for name, fields in FIELDS.items():
        rows = data[name]["fields"]
        index = {row["name"]: row["type"] for row in rows}
        if len(index) != len(rows):
            raise ValueError
        selected[name] = {key: signature(index[key]) for key in fields.split()}
    for name, required in ENUMS.items():
        values = {v["name"] for v in data[name]["enumValues"]}
        if not required <= values:
            raise ValueError
        selected[name] = sorted(required)
    return hashlib.sha256(
        json.dumps(selected, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-directory", type=Path, required=True)
    directory = parser.parse_args().private_directory
    scripts = Path(__file__).resolve().parent
    try:
        fixture = runpy.run_path(str(scripts / "quiltt-hosted-fixture.py"))
        access = runpy.run_path(str(scripts / "probe-quiltt-sandbox.py"))
        experiment = runpy.run_path(str(scripts / "experiment-quiltt-sandbox.py"))
        path = directory / "quiltt-connector-env.private.json"
        if path.stat().st_size > 16384 or experiment["VERSION"] != "2026-04-01":
            raise ValueError
        env = json.loads(
            path.read_text(encoding="utf-8-sig"), object_pairs_hook=fixture["unique_object"]
        )
        key = access["load_secret"](directory / "quiltt-sandbox.private.json")
        fixture["ProfileCleanupPort"](key, env["environment_id"]).verify_environment()
        code, result = experiment["Client"](key).request(
            "api", "POST", "/v1/graphql", {"query": QUERY}
        )
        if code != 200 or fingerprint(result) != SCHEMA_SHA256:
            raise ValueError
    except Exception:
        print("Quiltt Sandbox capability metadata unavailable or changed")
        return 1
    print("PASS owned Sandbox 2026-04-01 MX FINICITY metadata only", SCHEMA_SHA256)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
