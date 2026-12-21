"""The demo evidence contract does not authorize hosted or partial verification."""

import copy
import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location(
    "matrix_harness", Path(__file__).resolve().parents[2] / "scripts/verify-tenant-identity.py"
)
RUN = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUN)


class DemoMatrix(unittest.TestCase):
    def test_all_contexts_and_presentations_required_without_private_evidence(self):
        rows = [
            {
                "persona": persona,
                "mode": mode,
                "contexts": sorted(contexts),
                "understand": sorted(contexts),
            }
            for persona, contexts in RUN.DEMO_CONTEXTS.items()
            for mode in ("MODERN", "CLASSIC")
        ]
        self.assertEqual(len(rows), 12)
        self.assertEqual(sum(len(row["contexts"]) for row in rows), 36)
        RUN.validate_demo_matrix({"demo_matrix": rows})
        for index in range(len(rows)):
            for change in (
                "omit",
                "duplicate",
                "collapse",
                "identifier",
                "legacy",
                "incomplete_chart",
            ):
                damaged = copy.deepcopy(rows)
                if change == "omit":
                    damaged.pop(index)
                elif change == "duplicate":
                    damaged[index] = damaged[index - 1]
                elif change == "collapse":
                    damaged[index]["contexts"].pop(0)
                elif change == "legacy":
                    del damaged[index]["understand"]
                elif change == "incomplete_chart":
                    damaged[index]["understand"].pop(0)
                else:
                    damaged[index]["workspace_id"] = "must-not-echo"
                with (
                    self.subTest(index=index, change=change),
                    self.assertRaises(RUN.S.StackError) as result,
                ):
                    RUN.validate_demo_matrix({"demo_matrix": damaged})
                self.assertNotIn("must-not-echo", str(result.exception))

    def test_matrix_never_combines_with_capture_or_hosted_connections(self):
        with patch.object(RUN.S, "docker") as docker, patch.object(RUN, "hosted_module") as hosted:
            for options in (
                {"hosted_run_dir": "private"},
                {"quiltt_expected_origin": "MX"},
                {"capture_delivery": True},
                {"customer_enrollment_only": True},
                {"social": "google"},
                {"platform_registry": True},
                {"phone_lifecycle": True},
                {"email_lifecycle": True},
                {"broker_lifecycle": True},
            ):
                with self.subTest(options=options), self.assertRaises(RUN.S.StackError):
                    RUN.main(demo_matrix=True, **options)
            with self.assertRaises(RUN.S.StackError):
                RUN.main(native_matrix=True)
            docker.assert_not_called()
            hosted.assert_not_called()
