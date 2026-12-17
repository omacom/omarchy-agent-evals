#!/usr/bin/python3
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from compare_records import DECEMBER, comparable_duration
from leaderboard import CURRENT, TASKS, leaderboard, make_config_route, make_scores, render_machine_tracks, score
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

    def test_leaderboard_labels_pair_and_single_spark_separately(self):
        host = "cph-spark1 via guest"
        pair = "pi:pair-recipe"
        single = "pi:single-recipe"
        desktop = {
            (agent, host, self.image, self.context): {
                **score(80, 100), "agent": agent, "machine": host,
                "serving": {"image": self.image}, "reps": 1,
            } for agent in (pair, single)
        }
        other_worker = "cph-spark1 via another-worker"
        desktop[pair, other_worker, self.image, self.context] = {
            **desktop[pair, host, self.image, self.context], "machine": other_worker,
        }
        out = {"agents": {}}
        with tempfile.TemporaryDirectory() as directory, patch("leaderboard.RESULTS", directory):
            (Path(directory) / "local-matrix.toml").write_text(
                '[[rows]]\n'
                'recipe = "pair-recipe"\n'
                'machine = "cph-spark1"\n'
                'deployment = "cph-spark1 + cph-spark2"\n'
                'hardware = "Two Sparks, 256 GB unified across two ranks"\n',
            )
            _, tracks = leaderboard(out, {}, {}, {}, desktop, ())
            provenance = {"image": [f"ghcr.io/omacom/omarchy-local-ai/tensorfold@{self.image}"]}
            self.assertEqual(
                make_config_route({"agent": pair, "machine": host, "provenance": provenance}),
                "**Local** · TensorFold on Two Sparks, 256 GB unified across two ranks",
            )
            self.assertEqual(
                make_config_route({"agent": single, "machine": host, "provenance": provenance}),
                "**Local** · TensorFold on GB10 128 GB",
            )
        rows = {row["agent"]: row for row in out["comparison"]["models"]}
        self.assertEqual(rows[pair]["machine_class"], "Two Sparks, 256 GB unified across two ranks")
        self.assertEqual(rows[pair]["machines"], ["cph-spark1 + cph-spark2"])
        self.assertEqual(rows[single]["machine_class"], "GB10 128 GB")
        self.assertEqual(rows[single]["machines"], ["cph-spark1", "guest"])
        self.assertTrue(any(f"| {pair} | cph-spark1 + cph-spark2 via guest |" in line for line in tracks))
        self.assertTrue(any(f"| {pair} | cph-spark1 + cph-spark2 via another-worker |" in line for line in tracks))
        tracks = render_machine_tracks(
            {}, desktop, (), {(pair, "cph-spark1"): {"deployment": "rank 1 | rank 2\r\npaired\rserving"}},
        )
        self.assertTrue(any(f"| {pair} | rank 1 &#124; rank 2 paired serving via guest |" in line for line in tracks))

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

    def test_local_config_across_workers_keeps_one_serving_context(self):
        tasks = [t["id"] for t in TASKS if t["kind"] == "config"]
        earlier = [{"task": task, "rep": 1, "run": f"earlier/{task}", "score": 90, "wall_seconds": 30,
                    "provenance": {"local": {"ctx": self.context}}} for task in tasks[:9]]
        later = [dict(earlier[0], task=task, run=f"later/{task}", score=80) for task in tasks[9:13]]
        missing = dict(earlier[0], task=tasks[13], run=f"different/{tasks[13]}")
        source = (self.agent, self.host, CURRENT["checks"], self.image)
        alias = (self.agent, self.host + " via worker", CURRENT["checks"], self.image)
        groups = {
            source: earlier,
            alias: later,
            (self.agent, self.host + " via other-context", CURRENT["checks"], self.image): [
                dict(missing, provenance={"local": {"ctx": 32768}}),
            ],
            (self.agent, self.host + " via unknown-context", CURRENT["checks"], self.image): [
                dict(missing, task=task, run=f"unknown/{task}", provenance={}) for task in tasks
            ],
            (self.agent, self.host + " via different-image", CURRENT["checks"], "sha256:" + "b" * 64): [missing],
            (self.agent, "host-b via worker", CURRENT["checks"], self.image): [missing],
        }
        config = make_scores(self.agent, self.host, groups, self.image)["config"]
        self.assertEqual(config["task_count"], 13)
        self.assertAlmostEqual(config["quality"], (9 * 90 + 4 * 80) / 13)
        self.assertEqual(config["reason"], "13/14 tasks scored")
        self.assertCountEqual(config["sources"], [source, alias])
        self.assertEqual(config["campaigns"], ["earlier", "later"])

    def test_local_config_context_is_track_specific_and_prefers_recent_ties(self):
        tasks = [t["id"] for t in TASKS if t["kind"] == "config"]
        game_task = next(t["id"] for t in TASKS if t["id"].startswith("game-"))
        source = (self.agent, self.host, CURRENT["checks"], self.image)
        alias = (self.agent, self.host + " via worker", CURRENT["checks"], self.image)
        config = {"task": tasks[0], "rep": 1, "run": "first/config", "score": 90, "wall_seconds": 30,
                  "provenance": {"local": {"ctx": self.context}}, "campaign_started": "2026-12-16T08:00Z"}
        different_context = {"local": {"ctx": 32768}}
        game = dict(config, task=game_task, run="second/game", provenance=different_context)
        unknown = dict(config, task=tasks[1], run="legacy/config", provenance={})
        scores = make_scores(self.agent, self.host, {source: [config, game], alias: [unknown]}, self.image)
        self.assertEqual(scores["config"]["task_count"], 2)

        recent = dict(config, run="second/config", score=80, provenance=different_context,
                      campaign_started="2026-12-16T09:00Z")
        for groups in ({source: [config], alias: [recent]}, {alias: [recent], source: [config]}):
            tied = make_scores(self.agent, self.host, groups, self.image)["config"]
            self.assertEqual(tied["campaigns"], ["second"])
            self.assertEqual(tied["quality"], 80)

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
