from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import track


class TrackTest(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.tasks = self.directory / "tasks"
        self.tasks.mkdir()
        files = {}
        for number in range(1, 109):
            name = f"task_{number:03}.py"
            data = b"raise RuntimeError('task code must never be imported')\n"
            (self.tasks / name).write_bytes(data)
            files[name] = {"size": len(data), "sha256": sha256(data).hexdigest()}
        self.manifest = self.write_json("manifest.json", {"files": files})
        manifest_pin = patch.object(track, "TASK_MANIFEST_HASH", sha256(self.manifest.read_bytes()).hexdigest())
        manifest_pin.start()
        self.addCleanup(manifest_pin.stop)
        self.assets = self.directory / "assets"
        self.assets.mkdir()
        self.fixture = self.assets / "task_028/input file.odt"
        self.fixture.parent.mkdir()
        self.fixture.write_bytes(b"fixture bytes")
        self.asset_manifest = self.directory / "assets.sha256"
        self.asset_manifest.write_text(f"{sha256(self.fixture.read_bytes()).hexdigest()}  assets/task_028/{self.fixture.name}\n")
        asset_pins = patch.multiple(track, ASSET_MANIFEST_HASH=sha256(self.asset_manifest.read_bytes()).hexdigest(),
                                    ASSET_COUNT=1)
        asset_pins.start()
        self.addCleanup(asset_pins.stop)
        self.rows = [
            {"id": f"{number:03}", "domain": "writer" if number < 100 else "vlc",
             "port": "unchanged", "infeasible": number in {1, 106}, "reason": "",
             "equivalence_evidence_sha256": "a" * 64}
            for number in range(1, 109)
        ]
        self.offline = self.write_json("offline.json", {"tasks": sorted(track.TASK_IDS)[26:]})
        offline_pin = patch.object(track, "OFFLINE_LIST_HASH", sha256(self.offline.read_bytes()).hexdigest())
        offline_pin.start()
        self.addCleanup(offline_pin.stop)
        adapters = patch.dict(track.ADAPTERS, {task_id: "file_control.py" for task_id in track.TASK_IDS})
        adapters.start()
        self.addCleanup(adapters.stop)
        notes = patch.object(track, "qualification_digest", return_value="a" * 64)
        notes.start()
        self.addCleanup(notes.stop)
        for row in self.rows:
            if row["id"] in track.RESERVED_IDS:
                row.update(port="excluded", reason="reserved for qualification")
            elif int(row["id"]) <= 26:
                row.update(port="excluded", reason="outside the offline set")

    def write_json(self, name, data):
        path = self.directory / name
        path.write_text(json.dumps(data))
        return path

    def freeze(self):
        return track.freeze(self.manifest, self.tasks, self.asset_manifest, self.assets, self.offline,
                            self.write_json("classification.json", self.rows))

    def test_release_validation_rejects_tampered_task(self):
        self.assertEqual(len(track.verify_tasks(self.manifest, self.tasks)), 108)
        (self.tasks / "task_001.py").write_text("# different task\n")
        with self.assertRaisesRegex(ValueError, "release hash mismatch for task_001.py"):
            self.freeze()

    def test_fixture_verification_requires_the_original_bytes(self):
        self.assertEqual(track.verify_assets(self.asset_manifest, self.assets), 1)
        self.fixture.write_bytes(b"altered bytes")
        with self.assertRaisesRegex(ValueError, "release hash mismatch for fixture"):
            self.freeze()

    def test_fixture_verification_rejects_unlisted_entries_and_manifests(self):
        link = self.assets / "unexpected"
        link.symlink_to(self.fixture)
        with self.assertRaisesRegex(ValueError, "exactly the verified release files"):
            track.verify_assets(self.asset_manifest, self.assets)
        link.unlink()
        self.asset_manifest.write_text("")
        with self.assertRaisesRegex(ValueError, "expected the verified OSWorld 2.1 fixture"):
            track.verify_assets(self.asset_manifest, self.assets)

    def test_asset_free_task_cannot_import_an_unlisted_fixture(self):
        self.assertEqual(track.verify_assets(self.asset_manifest, self.assets, task_id="073"), 0)
        unlisted = self.assets / "task_073"
        unlisted.mkdir()
        (unlisted / "fixture").write_bytes(b"unlisted fixture")
        with self.assertRaisesRegex(ValueError, "exactly the verified release files"):
            track.verify_assets(self.asset_manifest, self.assets, task_id="073")

    def test_inventory_reads_task_declarations_without_running_python(self):
        files = {}
        for path in self.tasks.glob("*.py"):
            task_id = path.stem.removeprefix("task_")
            path.write_text(
                "raise RuntimeError('do not execute the task file')\n"
                f"class Task{task_id}(task_base.MultiPhaseTask):\n"
                "    related_apps: list[str] = ['chrome', 'vs_code']\n"
                "    user_simulator = {'enabled': True}\n"
                "    proxy = False\n"
                "    def setup(self, setup_controller):\n"
                "        setup_controller.launch(['chrome'])\n"
                "    def evaluate(self, env):\n"
                "        env.controller.get_file('/home/user/result')\n"
            )
            data = path.read_bytes()
            files[path.name] = {"size": len(data), "sha256": sha256(data).hexdigest()}
        manifest = self.write_json("inventory-manifest.json", {"files": files})
        offline = self.write_json("offline.json", {"tasks": sorted(track.TASK_IDS)[:82]})
        with patch.multiple(track, TASK_MANIFEST_HASH=sha256(manifest.read_bytes()).hexdigest(),
                            OFFLINE_LIST_HASH=sha256(offline.read_bytes()).hexdigest()):
            result = track.inventory(manifest, self.tasks, offline)
        self.assertEqual(sum(task["official_offline"] for task in result["tasks"]), 82)
        self.assertEqual(result["tasks"][0], {
            "id": "001", "declared_apps": ["chrome", "vs_code"], "official_offline": True,
            "setup_calls": ["launch"], "evaluator_controller_calls": ["controller.get_file"],
            "declares_user_simulator": True, "declares_proxy": False, "declares_multiphase": True,
        })

    def test_freeze_is_order_independent_and_keeps_every_eligible_task(self):
        self.rows[26].update(port="excluded", reason="upstream app unavailable")
        frozen = self.freeze()
        selected = set(frozen["selected"])
        self.assertEqual(selected, set(sorted(track.TASK_IDS)[27:]))
        self.assertIn("106", selected)
        self.assertTrue(selected.isdisjoint({"004", "014", "020"}))
        self.assertTrue(any(row["domain"] == "vlc" and row["id"] in selected for row in self.rows))
        self.rows.reverse()
        self.assertEqual(self.freeze(), frozen)

    def test_freeze_refuses_an_eligible_pilot_task(self):
        self.rows[3].update(port="adapted", reason="setup reproduced")
        with self.assertRaisesRegex(ValueError, "task 004 is reserved for qualification"):
            self.freeze()

    def test_freeze_refuses_eligible_tasks_outside_the_official_offline_set(self):
        self.rows[0].update(port="adapted", reason="local setup reproduced")
        with self.assertRaisesRegex(ValueError, "official offline subset"):
            self.freeze()

    def test_tally_keeps_partial_scores_and_unscored_coverage(self):
        frozen = self.freeze()
        subset_path = self.write_json("subset.json", frozen)
        first = frozen["selected"][0]
        limited = self.artifact(first, 1, "attempt.log", "synthetic provider-limit")
        trials = [{"id": first, "status": "provider-limit", "artifact_sha256": limited}]
        for index, task_id in enumerate(frozen["selected"]):
            reward, elapsed, steps = (1, 120, 12) if index % 2 == 0 else (0.5, 1800, 500)
            result_hash = self.artifact(task_id, 2 if index == 0 else 1, "result.txt", str(reward))
            trials.append({"id": task_id, "status": "scored", "artifact_sha256": result_hash,
                           "elapsed_seconds": elapsed, "steps": steps, "actions": 5, "see_to_act_seconds": [1, 3],
                           "outcome": "completed", "adapter_sha256": frozen["adapter_sha256"],
                           "raw_elapsed_seconds": elapsed, "mcp_calls": steps})
        registered = sha256(subset_path.read_bytes()).hexdigest()
        evidence = {"contestant": "synthetic", "arm": "synthetic",
                    "subset_sha256": registered, "trials": trials,
                    "provenance": {**track.UPSTREAM_PINS, "asset_manifest_sha256": track.ASSET_MANIFEST_HASH,
                                   "omarchy_commit": "a" * 40,
                                   "worker_image_sha256": "b" * 64, "packages_sha256": "c" * 64,
                                   "adapter_sha256": frozen["adapter_sha256"]}}
        evidence_path = self.write_json("evidence.json", evidence)
        overall = track.tally(subset_path, evidence_path, registered)["overall"]
        self.assertTrue(overall["complete"])
        self.assertEqual(overall["unscored"], {"provider-limit": 1})
        self.assertEqual(overall["success_rate"], 0.5)
        self.assertEqual(overall["mean_partial_reward"], 0.75)
        self.assertLess(overall["partial_reward_hoeffding_95"][0], 0.75)
        self.assertGreater(overall["partial_reward_hoeffding_95"][1], 0.75)
        self.assertLess(overall["wilson_95"][0], 0.5)
        self.assertGreater(overall["wilson_95"][1], 0.5)
        self.assertEqual(overall["minutes"]["mean"], 16)
        self.assertEqual(overall["steps"]["median"], 256)
        self.assertEqual(overall["see_to_act_seconds"]["median"], 2)

        evidence["provenance"]["asset_manifest_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "missing release, worker, or port provenance"):
            track.tally(subset_path, self.write_json("evidence.json", evidence), registered)
        evidence["provenance"]["asset_manifest_sha256"] = track.ASSET_MANIFEST_HASH

        evidence["trials"] = trials[:2]
        with self.assertRaisesRegex(ValueError, "absent from the evidence index"):
            track.tally(subset_path, self.write_json("evidence.json", evidence), registered)

        evidence["trials"] = trials
        partial = track.summarize(frozen["selected"], {})
        self.assertFalse(partial["complete"])
        self.assertIsNone(partial["success_rate"])
        self.assertEqual(partial["missing"], 82)

        evidence["trials"] = [*trials, trials[1]]
        with self.assertRaisesRegex(ValueError, "repeat after a score"):
            track.tally(subset_path, self.write_json("evidence.json", evidence), registered)
        evidence["subset_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "does not match"):
            track.tally(subset_path, self.write_json("evidence.json", evidence), registered)

        frozen["selected"].pop()
        subset_path = self.write_json("subset.json", frozen)
        registered = sha256(subset_path.read_bytes()).hexdigest()
        evidence["subset_sha256"] = registered
        with self.assertRaisesRegex(ValueError, "differs from the eligible census"):
            track.tally(subset_path, self.write_json("evidence.json", evidence), registered)

    def artifact(self, task_id, attempt, name, text):
        directory = self.directory / "attempts" / task_id / str(attempt)
        directory.mkdir(parents=True, exist_ok=True)
        data = text.encode()
        (directory / name).write_bytes(data)
        return sha256(data).hexdigest()


if __name__ == "__main__":
    unittest.main()
