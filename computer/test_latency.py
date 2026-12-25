import json
from pathlib import Path
import tempfile
import unittest

from latency import summarize


class LatencyTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "calls.jsonl"

    def test_legacy_logs_are_unmeasured(self):
        self.assertIsNone(summarize(self.path, 0))
        self.path.write_text(json.dumps({"verb": "press", "exit": 0, "ms": 12}))
        self.assertIsNone(summarize(self.path, 0))

    def test_recent_successful_call_consumes_an_observation(self):
        rows = [
            (1, 2, "press", 0),
            (4, 5, "controls", 0),
            (6, 7, "press", 1),
            (8, 9, "press", 0),
            (10, 12, "sequence", 0),
            (13, 14, "read", 0),
            (15, 16, "open", 0),
        ]
        self.path.write_text("\n".join(json.dumps({"started_ns": start * 1_000_000, "finished_ns": finish * 1_000_000,
                                                    "verb": verb, "exit": status}) for start, finish, verb, status in rows))
        self.assertEqual(summarize(self.path, 3_000_000), {
            "first_action_ms": 5.0, "see_to_act_ms": [3.0, 1.0], "median_see_to_act_ms": 2.0,
        })
