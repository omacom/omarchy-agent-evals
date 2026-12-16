#!/usr/bin/python3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from compare_records import DECEMBER, comparable_duration
from leaderboard import CURRENT, TASKS, score
from local_matrix import matrix_row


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


if __name__ == "__main__":
    unittest.main()
