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
        self.rows = [
            {"id": f"{number:03}", "domain": "writer" if number < 100 else "vlc",
             "port": "unchanged", "infeasible": number in {1, 106}, "reason": "",
             "equivalence_evidence_sha256": "a" * 64}
            for number in range(1, 109)
        ]

    def write_json(self, name, data):
        path = self.directory / name
        path.write_text(json.dumps(data))
        return path

    def freeze(self):
        return track.freeze(self.manifest, self.tasks, self.write_json("classification.json", self.rows))

    def test_release_validation_rejects_tampered_task(self):
        self.assertEqual(len(track.verify_tasks(self.manifest, self.tasks)), 108)
        (self.tasks / "task_001.py").write_text("# different task\n")
        with self.assertRaisesRegex(ValueError, "release hash mismatch for task_001.py"):
            self.freeze()

    def test_freeze_is_order_independent_and_keeps_infeasible_share(self):
        self.rows[9].update(port="excluded", reason="upstream app unavailable")
        frozen = self.freeze()
        selected = set(frozen["selected"])
        self.assertEqual(len(selected), 82)
        self.assertTrue({"001", "106"} <= selected)
        self.assertNotIn("010", selected)
        self.assertTrue(any(row["domain"] == "vlc" and row["id"] in selected for row in self.rows))
        self.rows.reverse()
        self.assertEqual(self.freeze(), frozen)

    def test_exclusion_cannot_remove_infeasible_coverage(self):
        self.rows[0].update(port="excluded", reason="user simulator unavailable")
        with self.assertRaisesRegex(ValueError, "cannot select 2 tasks"):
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
                           "elapsed_seconds": elapsed, "steps": steps, "actions": 5, "see_to_act_seconds": [1, 3]})
        registered = sha256(subset_path.read_bytes()).hexdigest()
        evidence = {"contestant": "synthetic", "arm": "synthetic",
                    "subset_sha256": registered, "trials": trials,
                    "provenance": {**track.UPSTREAM_PINS, "omarchy_commit": "a" * 40,
                                   "worker_image_sha256": "b" * 64, "packages_sha256": "c" * 64,
                                   "adapter_sha256": "d" * 64}}
        evidence_path = self.write_json("evidence.json", evidence)
        overall = track.tally(subset_path, evidence_path, registered)["overall"]
        self.assertTrue(overall["complete"])
        self.assertEqual(overall["unscored"], {"provider-limit": 1})
        self.assertEqual(overall["success_rate"], 0.5)
        self.assertEqual(overall["mean_partial_reward"], 0.75)
        self.assertLess(overall["wilson_95"][0], 0.5)
        self.assertGreater(overall["wilson_95"][1], 0.5)
        self.assertEqual(overall["minutes"]["mean"], 16)
        self.assertEqual(overall["steps"]["median"], 256)
        self.assertEqual(overall["see_to_act_seconds"]["median"], 2)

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
        with self.assertRaisesRegex(ValueError, "differs from the seeded sample"):
            track.tally(subset_path, self.write_json("evidence.json", evidence), registered)

    def artifact(self, task_id, attempt, name, text):
        directory = self.directory / "attempts" / task_id / str(attempt)
        directory.mkdir(parents=True, exist_ok=True)
        data = text.encode()
        (directory / name).write_bytes(data)
        return sha256(data).hexdigest()


if __name__ == "__main__":
    unittest.main()
