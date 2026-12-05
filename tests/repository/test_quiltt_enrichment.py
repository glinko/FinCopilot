import copy
import importlib.util
import io
import json
import unittest
from contextlib import redirect_stdout
from decimal import Decimal
from pathlib import Path
from unittest.mock import Mock, patch

SPEC = importlib.util.spec_from_file_location(
    "quiltt_enrichment", Path(__file__).resolve().parents[2] / "scripts/verify-quiltt-enrichment.py"
)
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)

CONTROL = {"transactions": {"count": 0}, "accounts": [], "connections": []}
DENIAL = {
    "data": {"transaction": None},
    "errors": [{"path": ["transaction"], "extensions": {"code": "NOT_FOUND"}}],
}


def state():
    return {"profiles": [{"token": "synthetic-a"}, {"token": "synthetic-b"}]}


def page():
    return {
        "transactions": {
            "count": 1,
            "edges": [
                {
                    "node": {
                        "id": "private-source-id",
                        "amount": Decimal("-1.01"),
                        "currencyCode": "USD",
                        "date": "2026-01-01",
                        "entryType": "DEBIT",
                        "status": "POSTED",
                        "provider": "MOCK",
                        "account": {"id": "private-account-id"},
                        "remoteData": {
                            "fingoal": {
                                "enrichment": {
                                    "timestamp": "2026-01-02T00:00:00Z",
                                    "response": {
                                        "category": "private-category",
                                        "isRecurring": False,
                                        "transactionTags": ["private-tag"],
                                    },
                                }
                            }
                        },
                    }
                }
            ],
            "pageInfo": {"hasNextPage": False, "endCursor": None},
        }
    }


class EnrichmentTests(unittest.TestCase):
    def run_observation(self, data=None, journal=None, denial=None):
        client = Mock()
        client.gql.side_effect = [copy.deepcopy(CONTROL), data or page()]
        client.request.return_value = (200, copy.deepcopy(DENIAL if denial is None else denial))
        with (
            patch.object(probe.experiment, "verify_owner", return_value=200),
            patch.object(probe.experiment, "save") as save,
        ):
            result = probe.observe(client, journal if journal is not None else state())
        return result, save, client

    def test_scope_flags_precede_credentials_and_network(self):
        with (
            patch.object(probe.experiment.access, "load_secret") as secret,
            redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(probe.main(["observe"]), 2)
        secret.assert_not_called()

    def test_counts_provenance_and_private_digest_only(self):
        journal = state()
        result, saved, _ = self.run_observation(journal=journal)
        self.assertEqual(result["enrichment_responses"], 1)
        self.assertEqual(result["categories_present"], 1)
        self.assertEqual(result["recurring_false"], 1)
        self.assertEqual(result["enrichment_status"], "available")
        self.assertFalse(result["source_facts_match_previous"])
        self.assertFalse(result["confidence_queried"])
        self.assertNotIn("private-", json.dumps(result))
        self.assertEqual(len(journal["p102_source_digest"]), 64)
        saved.assert_called_once_with(journal)
        repeated, _, _ = self.run_observation(journal=journal)
        self.assertTrue(repeated["source_facts_match_previous"])

    def test_source_correction_is_not_silently_accepted_as_stable(self):
        journal = state()
        self.run_observation(journal=journal)
        original = copy.deepcopy(journal)
        changed = page()
        changed["transactions"]["edges"][0]["node"]["amount"] = Decimal("-1.02")
        with self.assertRaises(probe.experiment.Failure):
            self.run_observation(changed, journal)
        self.assertEqual(journal, original)

    def test_missing_or_unavailable_enrichment_remains_pending(self):
        for value in [None, {"timestamp": "2026-01-02T00:00:00Z", "response": None}]:
            data = page()
            data["transactions"]["edges"][0]["node"]["remoteData"]["fingoal"]["enrichment"] = value
            result, _, _ = self.run_observation(data)
            self.assertEqual(result["enrichment_status"], "pending")
            self.assertEqual(result["categories_present"], 0)

    def test_wrong_provider_float_or_duplicate_is_rejected(self):
        for field, value in [("provider", "PLAID"), ("amount", -1.01), ("entryType", "CREDIT")]:
            data = page()
            data["transactions"]["edges"][0]["node"][field] = value
            with self.assertRaises(probe.experiment.Failure):
                self.run_observation(data)
        data = page()
        data["transactions"]["count"] = 2
        data["transactions"]["edges"] *= 2
        with self.assertRaises(probe.experiment.Failure):
            self.run_observation(data)

    def test_opaque_pages_are_bounded_and_repeated_cursor_fails(self):
        data = page()
        data["transactions"]["pageInfo"] = {"hasNextPage": True, "endCursor": "opaque"}
        client = Mock()
        client.gql.side_effect = [CONTROL, data]
        with (
            patch.object(probe.experiment, "verify_owner", return_value=200),
            patch.object(probe.experiment, "save") as save,
        ):
            with self.assertRaises(probe.experiment.Failure):
                probe.observe(client, state(), max_pages=1)
            save.assert_not_called()
        second = copy.deepcopy(data)
        second["transactions"]["edges"][0]["node"]["id"] = "second-private-id"
        client.gql.side_effect = [CONTROL, data, second]
        with (
            patch.object(probe.experiment, "verify_owner", return_value=200),
            self.assertRaises(probe.experiment.Failure),
        ):
            probe.observe(client, state())

    def test_nonempty_control_or_wrong_ownership_prevents_data_observation(self):
        client = Mock()
        client.gql.return_value = {"transactions": {"count": 1}, "accounts": [], "connections": []}
        with (
            patch.object(probe.experiment, "verify_owner", return_value=200),
            self.assertRaises(probe.experiment.Failure),
        ):
            probe.observe(client, state())
        self.assertEqual(client.gql.call_count, 1)
        client.request.assert_not_called()
        client.gql.reset_mock()
        with (
            patch.object(probe.experiment, "verify_owner", return_value=404),
            self.assertRaises(probe.experiment.Failure),
        ):
            probe.observe(client, state())
        client.gql.assert_not_called()

    def test_cross_profile_denial_needs_null_and_exact_error_path(self):
        for denied in [
            {"data": {}},
            {"data": {"transaction": {"id": "private"}}},
            {
                "data": {"transaction": None},
                "errors": [{"path": ["account"], "extensions": {"code": "NOT_FOUND"}}],
            },
        ]:
            with self.assertRaises(probe.experiment.Failure):
                self.run_observation(denial=denied)

    def test_nullable_fields_do_not_become_fabricated_values(self):
        data = page()
        response = data["transactions"]["edges"][0]["node"]["remoteData"]["fingoal"]["enrichment"][
            "response"
        ]
        response.update(category=None, isRecurring=None, transactionTags=None)
        result, _, _ = self.run_observation(data)
        self.assertEqual(result["recurring_unknown"], 1)
        self.assertEqual(result["categories_present"], 0)
        for field, value in [("category", {}), ("isRecurring", 1), ("transactionTags", "private")]:
            bad = copy.deepcopy(data)
            bad["transactions"]["edges"][0]["node"]["remoteData"]["fingoal"]["enrichment"][
                "response"
            ][field] = value
            with self.assertRaises(probe.experiment.Failure):
                self.run_observation(bad)

    def test_schema_fields_are_actual_metadata_and_graphql_errors_fail(self):
        client = Mock()
        client.request.return_value = (
            200,
            {
                "data": {
                    "transaction": {"fields": [{"name": v} for v in ["timestamp", "response"]]},
                    "response": {
                        "fields": [
                            {"name": v} for v in ["category", "isRecurring", "transactionTags"]
                        ]
                    },
                }
            },
        )
        self.assertFalse(probe.schema(client)["confidence_field_exposed"])
        client.request.return_value = (200, {"errors": [{"message": "private-upstream"}]})
        with self.assertRaises(probe.experiment.Failure):
            probe.schema(client)

    def test_cli_never_prints_upstream_payload_or_secret(self):
        output = io.StringIO()
        with (
            patch.object(
                probe.experiment.access, "load_secret", return_value="synthetic-credential-only"
            ),
            patch.object(
                probe, "schema", side_effect=RuntimeError("private-upstream-secret")
            ) as schema_call,
            redirect_stdout(output),
        ):
            self.assertEqual(
                probe.main(["schema", "--verified-sandbox", "--synthetic-disposable"]), 1
            )
        schema_call.assert_called_once()
        self.assertNotIn("private-upstream", output.getvalue())
        self.assertNotIn("synthetic-credential-only", output.getvalue())


if __name__ == "__main__":
    unittest.main()
