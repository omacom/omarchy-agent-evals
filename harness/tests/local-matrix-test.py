#!/usr/bin/python3
import runpy
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from compare_records import DECEMBER, comparable_duration
from leaderboard import CURRENT, TASKS, make_scores, score
from local_matrix import matrix_row, measurement_sources


class LocalMatrixTest(unittest.TestCase):
    host, agent, image, context = "host-a", "pi:recipe", "sha256:" + "a" * 64, 65536

    def row(self, *, known_context=True):
        entry = {"machine": self.host, "recipe": "recipe", "runtime_digest": self.image, "context": self.context}
        records = [{"task": t["id"], "rep": 1, "score": 80, "wall_seconds": 180, "run": t["id"],
                    "provenance": {"local": {"ctx": self.context}}} for t in TASKS]
        groups = {(self.agent, self.host + " via a-worker", CURRENT["checks"], self.image): records}
        voice = {"tag": "voice", "current": True, "meta": {"runtime_image": self.image}, **score(80, 100)}
        voices = {(self.agent, self.host + " via another-worker"): {"en": [voice]}}
        desktop = {(self.agent, self.host + " via third-worker", self.image, self.context): {
            **score(80, 100), "serving": {"context": self.context}, "records": [{"seconds": 10}, {"seconds": 20}],
        }}
        return entry, groups, voices, desktop, known_context

    def test_equal_weight_and_raw_timings(self):
        row = matrix_row(*self.row())
        self.assertEqual(row["count"], 6)
        self.assertEqual(row["quality"], 80)
        self.assertAlmostEqual(row["adjusted"], (60 + 25 * (5 + 120 / 270) / 6))
        self.assertEqual(row["make_minutes"], 3)
        self.assertEqual(row["computer_seconds"], 15)

    def test_other_hosts_and_images_do_not_fill_gaps(self):
        entry, groups, voices, desktop, unique_context = self.row()
        voices[(self.agent, self.host + " via another-worker")]["en"][0]["meta"]["runtime_image"] = None
        desktop[(self.agent, "host-b", self.image, self.context)] = desktop.pop(
            (self.agent, self.host + " via third-worker", self.image, self.context),
        )
        row = matrix_row(entry, groups, voices, desktop, unique_context)
        self.assertEqual(row["count"], 4)
        self.assertIsNone(row["adjusted"])

    def test_ambiguous_context_excludes_unrecorded_context(self):
        row = matrix_row(*self.row(known_context=False))
        self.assertEqual(row["count"], 5)
        self.assertIsNone(row["scores"]["voice"]["quality"])

    def test_legacy_overrun_must_be_replaced(self):
        entry, groups, voices, desktop, unique_context = self.row()
        current = next(iter(groups))
        archived = (*current[:2], DECEMBER["checks"], current[3])
        groups[archived] = groups.pop(current)
        record = next(r for r in groups[archived] if r["task"].startswith("game-"))
        record["wall_seconds"] = 1801
        result = matrix_row(entry, groups, voices, desktop, unique_context)
        self.assertEqual(result["count"], 5)
        groups[current] = [dict(record, wall_seconds=1800, score=40, run="rerun", timed_out=True,
                                task_timeout_seconds=1800, turn_timeout_seconds=3600)]
        result = matrix_row(entry, groups, voices, desktop, unique_context)
        game = result["scores"]["game"]
        self.assertEqual(result["count"], 6)
        self.assertAlmostEqual(game["quality"], 80 - 40 / game["task_count"])
        self.assertAlmostEqual(game["speed"], 100 - 100 / game["task_count"])

    def test_duration_fallback_and_short_limit(self):
        self.assertTrue(comparable_duration({"minutes": 30}))
        self.assertFalse(comparable_duration({"minutes": 30.01}))
        self.assertFalse(comparable_duration({"wall_seconds": 60, "turn_timeout_seconds": 60, "timed_out": True}))
        self.assertTrue(comparable_duration({"wall_seconds": 1800, "turn_timeout_seconds": None, "timed_out": True}))

    def test_same_repetition_uses_verified_score(self):
        entry, groups, voices, desktop, unique_context = self.row()
        current = next(iter(groups))
        archived = (*current[:2], DECEMBER["checks"], current[3])
        record = next(r for r in groups[current] if r["task"].startswith("game-"))
        groups[archived] = [dict(record, score=0, run="archived-game")]
        row = matrix_row(entry, groups, voices, desktop, unique_context)
        self.assertEqual(row["scores"]["game"]["quality"], 80)

    def test_cloud_replay_replaces_only_the_matching_repetition(self):
        agent = "openrouter:provider/model"
        tasks = [t["id"] for t in TASKS if t["id"].startswith("app-")]
        archived = [{"task": task, "rep": 1, "run": f"archive/{task}", "score": 80, "wall_seconds": 300}
                    for task in tasks]
        replay = dict(archived[0], run=f"replay/{tasks[0]}", score=40, wall_seconds=180)
        groups = {(agent, "old-worker", DECEMBER["checks"], ""): archived,
                  (agent, "new-worker", CURRENT["checks"], ""): [replay]}
        app = make_scores(agent, "old-worker", groups, "")["app"]
        self.assertEqual(app["task_count"], len(tasks))
        self.assertAlmostEqual(app["quality"], 80 - 40 / len(tasks))
        self.assertCountEqual(app["wall_times"], [180] + [300] * (len(tasks) - 1))
        self.assertEqual(app["campaigns"], ["archive", "replay"])
        self.assertCountEqual(app["sources"], groups.keys())
        expected_speed = (100 + (len(tasks) - 1) * 100 * (30 - 5) / (30 - 3)) / len(tasks)
        self.assertAlmostEqual(app["speed"], expected_speed)
        self.assertAlmostEqual(app["combined"], .75 * app["quality"] + .25 * expected_speed)

    def test_archive_duration_includes_time_between_turns(self):
        script = Path(__file__).resolve().parents[1] / "archive-durations"
        durations = runpy.run_path(str(script))["durations"]
        log = ("23:41:00 turn 1\n"
               "23:57:00 turn 1 exit 0 in 960s\n"
               "00:02:00 turn 2\n"
               "00:12:00 turn 2 exit 0 in 600s\n")
        self.assertIsNone(durations(log))
        self.assertIsNone(durations(log.replace("00:12:00 ", "") + "00:12:01 done\n"))
        self.assertIsNone(durations(log.replace("00:02:00", "25:00:00") + "00:12:01 done\n"))
        self.assertIsNone(durations(log.replace("turn 2", "turn 1") + "00:12:01 done\n"))
        self.assertIsNone(durations("23:41:00 done\n" + log))
        self.assertEqual(durations(log + "00:12:01 done\n")["wall_seconds"], 31 * 60)

    def test_local_measurement_must_match_the_row(self):
        entry = self.row()[0] | {"measurement": ["bench.toml"], "short_tok_s": 50}
        with tempfile.TemporaryDirectory() as directory:
            results = Path(directory)
            with self.assertRaisesRegex(ValueError, "Missing local matrix measurement"):
                measurement_sources(results, entry)
            (results / "bench.toml").write_text(
                f'recipe = "recipe"\nimage = "{self.image}"\nctx = {self.context}\n'
                '[short]\ndecode_tok_s = 50\n[memory]\npeak_gpu_gib = 16\n',
            )
            self.assertEqual(measurement_sources(results, entry), ["bench.toml"])
            with self.assertRaisesRegex(ValueError, "throughput does not match"):
                measurement_sources(results, entry | {"short_tok_s": 60})
            with self.assertRaisesRegex(ValueError, "GPU memory does not match"):
                measurement_sources(results, entry | {"peak_memory": "20 GiB GPU"})


if __name__ == "__main__":
    unittest.main()
