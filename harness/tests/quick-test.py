#!/usr/bin/python3

import runpy
from pathlib import Path
import unittest

memory_result = runpy.run_path(str(Path(__file__).resolve().parents[1] / "quick"))["memory_result"]


def sample(at, until, swap_out=0, oom=0):
    return {"host": "server", "at": at, "until": until, "ram_gib": 1, "vram_gib": 2, "swap_used_mib": 8,
            "swap_pages_in": 0, "swap_pages_out": swap_out, "oom_kills": oom}


class MemoryCoverageTest(unittest.TestCase):
    def test_readings_inside_or_overlapping_the_work_are_insufficient(self):
        inside = [sample(100.1, 100.2, swap_out=1), sample(103.8, 103.9, swap_out=1)]
        self.assertIsNone(memory_result(inside, 100, 104, "server"))
        self.assertIsNone(memory_result([sample(99.9, 100.1), *inside, sample(103.9, 104.1, oom=1)], 100, 104, "server"))

    def test_bracketing_readings_count_changes_near_both_ends(self):
        readings = [sample(99.8, 99.9), sample(100.1, 100.2, swap_out=3),
                    sample(103.8, 103.9, swap_out=3), sample(104.1, 104.2, swap_out=3, oom=1)]
        result = memory_result(readings, 100, 104, "server")
        self.assertEqual((result["swap_pages_out"], result["oom_kills"]), (3, 1))

    def test_gap_is_reported_and_bracketing_counters_still_count(self):
        readings = [sample(99.8, 99.9), sample(126.1, 126.2, swap_out=3, oom=1)]
        result = memory_result(readings, 100, 126, "server")
        self.assertEqual((result["max_sample_gap_seconds"], result["swap_pages_out"], result["oom_kills"]), (26.3, 3, 1))


if __name__ == "__main__":
    unittest.main()
