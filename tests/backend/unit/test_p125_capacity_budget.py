"""Exact test-budget arithmetic and owned-only configuration negatives."""

import importlib.util
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "p125_capacity_budget_unit",
    Path(__file__).resolve().parents[1] / "integration/p125_capacity_budget.py",
)
BUDGET = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUDGET)


class CapacityBudget(unittest.TestCase):
    def measured(self, **changes):
        return {
            "baseline_database_bytes": 10000,
            "database_bytes": 20000,
            "projected_relation_growth_bytes": 12345,
            "conservative_planning_bytes": 10_000_000_000,
            **changes,
        }

    def test_default_floor_is_the_unchanged_conservative_measurement(self):
        self.assertEqual(
            BUDGET.minimum_volume_bytes(self.measured(), "conservative"), 10_000_000_000
        )

    def test_checkpoint_model_uses_exact_ceil_and_explicit_reserve(self):
        expected = 10000 + 12345 + 1235 + 192 * 1024 * 1024
        self.assertEqual(
            BUDGET.minimum_volume_bytes(self.measured(), "checkpoint-bounded"), expected
        )
        self.assertEqual((BUDGET.REFERENCE_PAGE_ROWS, BUDGET.SETUP_BATCH_ROWS), (50, 10))

    def test_missing_noninteger_and_below_data_models_are_rejected(self):
        for changes in (
            {"projected_relation_growth_bytes": 0},
            {"database_bytes": True},
            {"baseline_database_bytes": -1},
            {"conservative_planning_bytes": 22344},
            {"projected_relation_growth_bytes": 12345.0},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                BUDGET.minimum_volume_bytes(self.measured(**changes), "checkpoint-bounded")
        with self.assertRaises(ValueError):
            BUDGET.minimum_volume_bytes({}, "conservative")
        with self.assertRaises(ValueError):
            BUDGET.minimum_volume_bytes(
                self.measured(database_bytes=300_000_000), "checkpoint-bounded"
            )
        with self.assertRaises(ValueError):
            BUDGET.minimum_volume_bytes(self.measured(), "unknown")

    def test_checkpoint_configuration_is_explicit_and_aggregate_only(self):
        expected = BUDGET.expected_postgres_settings("checkpoint-bounded")
        self.assertEqual(
            expected,
            {
                "fsync": "on",
                "full_page_writes": "on",
                "shared_buffers": "32MB",
                "max_connections": "20",
                "max_wal_size": "64MB",
                "min_wal_size": "32MB",
                "archive_mode": "off",
                "replication_slots": 0,
            },
        )
        command = BUDGET.owned_postgres_command("aggregate", "checkpoint-bounded")
        self.assertIn("max_wal_size=64MB", command)
        self.assertIn("min_wal_size=32MB", command)
        self.assertIn("fsync=on", command)
        self.assertIn("full_page_writes=on", command)
        self.assertFalse(any("statement_timeout" in part for part in command))
        self.assertIsNone(BUDGET.owned_postgres_command("capacity", "conservative"))
        self.assertIsNone(BUDGET.owned_postgres_command("profile", "conservative"))
        for profile in ("capacity", "profile", "connections", "webhooks", "api"):
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                BUDGET.owned_postgres_command(profile, "checkpoint-bounded")


if __name__ == "__main__":
    unittest.main()
