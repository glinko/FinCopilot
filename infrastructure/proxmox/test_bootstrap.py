"""Safety regressions: capacity, disk provenance, plan drift and existing data."""
import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import bootstrap as b


def plan():
    return {"schema_version": 1, "node": "test-node", "vmid": 900, "name": "fincopilot-dev",
            "vcpu": 4, "memory_mib": 8192, "disk_gib": 80, "storage": "vm-ssd",
            "backup_storage": "backup-ssd", "bridge": "vmbr-test",
            "reserve_memory_mib": 3072, "reserve_storage_gib": 16}


def inventory():
    return {"node": "test-node", "logical_cpus": 8, "memory_available_bytes": 24*b.GIB,
            "guests": [], "bridges": ["vmbr-test"], "backup_jobs": [],
            "storages": [
                {"id": "vm-ssd", "type": "lvmthin", "active": True, "content": ["images"],
                 "free_bytes": 150*b.GIB, "thin_metadata_percent": 2,
                 "disks": [{"device": "/dev/test-a", "health": "healthy"}]},
                {"id": "backup-ssd", "type": "dir", "active": True, "content": ["backup"],
                 "free_bytes": 150*b.GIB, "thin_metadata_percent": None,
                 "disks": [{"device": "/dev/test-b", "health": "healthy"}]}]}


class CapacitySafety(unittest.TestCase):
    def test_owner_selected_compact_profile_without_backups(self):
        compact = {**plan(), "memory_mib": 4096, "disk_gib": 20,
                   "reserve_storage_gib": 8, "backup_enabled": False, "backup_storage": None}
        live = inventory()
        live["memory_available_bytes"] = int(7.8*b.GIB)
        live["storages"][0]["free_bytes"] = int(28.46*b.GIB)
        live["storages"][1]["disks"][0]["health"] = "degraded"
        self.assertEqual(b.blockers(compact, live), [])

    def test_backup_waiver_does_not_waive_vm_disk_health_or_existing_jobs(self):
        compact = {**plan(), "memory_mib": 4096, "disk_gib": 20,
                   "reserve_storage_gib": 8, "backup_enabled": False, "backup_storage": None}
        live = inventory()
        live["storages"][0]["disks"][0]["health"] = "degraded"
        live["backup_jobs"] = [{"enabled": 1, "all": 1}]
        issues = b.blockers(compact, live)
        self.assertTrue(any("disk health" in x for x in issues))
        self.assertTrue(any("Existing backup job" in x for x in issues))

    def test_ambiguous_backup_flag_is_rejected(self):
        for bad in ({"backup_enabled": "false"}, {"backup_enabled": False}):
            with self.subTest(bad=bad), self.assertRaises(b.BootstrapError):
                b.validate_plan({**plan(), **bad})

    def test_sufficient_distinct_healthy_resources(self):
        self.assertEqual(b.blockers(plan(), inventory()), [])

    def test_actual_free_space_not_virtual_disk_size(self):
        live = inventory()
        live["storages"][0]["free_bytes"] = 18*b.GIB
        self.assertTrue(any("physical capacity" in x for x in b.blockers(plan(), live)))

    def test_memory_includes_host_reserve(self):
        live = inventory()
        live["memory_available_bytes"] = 8*b.GIB
        self.assertTrue(any(x.startswith("RAM:") for x in b.blockers(plan(), live)))

    def test_current_small_host_refuses_before_mutations_or_state_file(self):
        live = inventory()
        live["memory_available_bytes"] = int(7.97*b.GIB)
        live["storages"][0]["free_bytes"] = int(28.46*b.GIB)
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)/"state.json"
            with patch.object(b, "inspect", return_value=live), patch.object(b, "command") as run:
                outcome = b.provision(plan(), "a"*64, state)
            self.assertEqual(outcome["status"], "blocked")
            self.assertEqual(outcome["remote_mutations"], 0)
            self.assertFalse(state.exists())
            run.assert_not_called()

    def test_degraded_disk_blocks_even_with_plenty_of_space(self):
        live = inventory()
        live["storages"][0]["disks"][0]["health"] = "degraded"
        self.assertTrue(any("disk health" in x for x in b.blockers(plan(), live)))

    def test_unknown_physical_provenance_blocks(self):
        live = inventory()
        live["storages"][0]["disks"] = []
        self.assertTrue(any("disk health" in x for x in b.blockers(plan(), live)))

    def test_backup_must_be_on_another_physical_device(self):
        live = inventory()
        live["storages"][1]["disks"] = copy.deepcopy(live["storages"][0]["disks"])
        self.assertTrue(any("share a physical disk" in x for x in b.blockers(plan(), live)))

    def test_thin_metadata_at_threshold_and_unknown_are_blocked(self):
        for value in (None, 80, 100):
            with self.subTest(value=value):
                live = inventory()
                live["storages"][0]["thin_metadata_percent"] = value
                self.assertTrue(any("thin metadata" in x for x in b.blockers(plan(), live)))

    def test_existing_vmid_or_name_is_never_reused(self):
        for guest in ({"vmid": 900, "name": "other"}, {"vmid": 901, "name": "fincopilot-dev"}):
            live = inventory()
            live["guests"] = [guest]
            self.assertTrue(any("already exists" in x for x in b.blockers(plan(), live)))

    def test_existing_all_guest_backup_job_requires_reconciliation(self):
        live = inventory()
        live["backup_jobs"] = [{"enabled": 1, "all": 1, "storage": "old-backup"}]
        self.assertTrue(any("Existing backup job" in x for x in b.blockers(plan(), live)))
        live["backup_jobs"][0]["exclude"] = "900,901"
        self.assertEqual(b.blockers(plan(), live), [])

    def test_unrelated_explicit_backup_selection_is_preserved(self):
        live = inventory()
        live["backup_jobs"] = [{"enabled": 1, "vmid": "100,101", "storage": "old-backup"}]
        self.assertEqual(b.blockers(plan(), live), [])

    def test_storage_content_and_bridge_must_match(self):
        live = inventory()
        live["storages"][0]["content"] = ["backup"]
        live["bridges"] = []
        issues = b.blockers(plan(), live)
        self.assertTrue(any("incompatible" in x for x in issues))
        self.assertTrue(any("bridge" in x for x in issues))


class InputAndFileSafety(unittest.TestCase):
    def test_vendor_data_preserves_script_and_has_no_extra_ssh_keys(self):
        script = '#!/bin/bash\nprintf "%s" "$(hostname)"\n'
        rendered = b.vendor_data(script, "fincopilot-dev")
        self.assertTrue(rendered.startswith("#cloud-config\n"))
        config = json.loads(rendered.split("\n", 1)[1])
        self.assertEqual(config["write_files"][0]["content"], script)
        self.assertNotIn("users", config)
        self.assertIn("qemu-guest-agent", config["packages"])

    def test_vendor_hostname_cannot_inject_commands(self):
        with self.assertRaises(b.BootstrapError):
            b.vendor_data("#!/bin/bash\ntrue\n", "guest; shutdown now")

    def test_other_node_is_refused_before_api_or_local_disk_queries(self):
        with patch.object(b.Path, "resolve", return_value=Path("/etc/pve/nodes/other-node")), patch.object(b, "api") as api:
            with self.assertRaisesRegex(b.BootstrapError, "Run on the selected node"):
                b.inspect("test-node")
        api.assert_not_called()

    def test_boolean_integer_and_non_finite_input_are_rejected(self):
        bad = plan()
        bad["vcpu"] = True
        with self.assertRaises(b.BootstrapError):
            b.validate_plan(bad)
        with self.assertRaises(b.BootstrapError):
            b.strict_json('{"vcpu": NaN}')

    def test_changed_plan_hash_never_reaches_remote_inspection(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary)/"plan.private.json"
            source.write_text(json.dumps(plan()))
            with patch.object(b, "inspect") as inspect, contextlib.redirect_stderr(io.StringIO()):
                code = b.main(["apply", "--plan", str(source), "--approved-plan-sha256", "0"*64,
                               "--state", str(Path(temporary)/"state.json")])
            self.assertEqual(code, 1)
            inspect.assert_not_called()

    def test_mismatched_cloud_image_is_not_imported(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary)/"image.qcow2"
            source.write_bytes(b"synthetic corrupt image, not a guest disk")
            candidate = {**plan(), "image_path": str(source), "image_sha256": "0"*64}
            state = Path(temporary)/"state.json"
            with patch.object(b, "inspect", return_value=inventory()), patch.object(b, "command") as run:
                with self.assertRaisesRegex(b.BootstrapError, "checksum mismatch"):
                    b.provision(candidate, "a"*64, state)
            run.assert_not_called()
            self.assertFalse(state.exists())

    def test_private_artifacts_do_not_overwrite_existing_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary)/"inventory.private.json"
            b.private_json(target, {"synthetic": True})
            with self.assertRaises(FileExistsError):
                b.private_json(target, {"overwrite": True})
            self.assertEqual(json.loads(target.read_text()), {"synthetic": True})


if __name__ == "__main__":
    unittest.main()
