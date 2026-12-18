#!/usr/bin/python3

from contextlib import redirect_stdout
from io import BytesIO, StringIO
import json
import runpy
from pathlib import Path
import unittest
from unittest.mock import patch

HARNESS = Path(__file__).resolve().parents[1]
quick = runpy.run_path(str(HARNESS / "quick"))
memory_result = quick["memory_result"]


class SpeedTest(unittest.TestCase):
    def test_server_times_survive_separate_usage_event(self):
        for metrics, expected, source in (
            ({"timings": {"prompt_ms": 57810, "predicted_per_second": 48.33}}, (48.33, 57.81, 57.81), "server"),
            ({"tensorfold": {"time_to_first_token": 60, "prefill_seconds": 58, "tokens_per_second": 49}}, (49, 60, 58), "server"),
            ({}, (191.0, 1.0, None), "client"),
        ):
            with self.subTest(metrics=metrics):
                events = [{"choices": [{"delta": {"content": "ok"}}]}, metrics,
                          {"choices": [], "usage": {"prompt_tokens": 32768, "completion_tokens": 192}}]
                stream = "".join(f"data: {json.dumps(event)}\n\n" for event in events).encode()
                output = StringIO()
                with patch("sys.argv", ["speed", "http://127.0.0.1:1/v1", "model", "none", "--quick", "131072"]), \
                        patch("urllib.request.urlopen", side_effect=lambda *args, **kwargs: BytesIO(stream)), \
                        patch("time.monotonic", side_effect=range(12)), redirect_stdout(output):
                    with self.assertRaises(SystemExit) as exit:
                        runpy.run_path(str(HARNESS / "speed"), run_name="__main__")
                self.assertEqual(exit.exception.code, 0)
                speed = json.loads(output.getvalue().splitlines()[-1])
                self.assertEqual((speed["long_tok_s"], speed["ttft_32k_seconds"], speed.get("prefill_32k_seconds")), expected)
                self.assertEqual((speed["short_decode_source"], speed["long_decode_source"], speed["ttft_32k_source"]),
                                 (source, source, source))

    def test_config_budget_accounts_for_prefill_within_the_run_limit(self):
        cap = quick["config_timeout"]
        self.assertEqual(cap({"prefill_32k_seconds": 57.81, "ttft_32k_seconds": 77.78}), 103)
        self.assertEqual(cap({"ttft_32k_seconds": 1}), 65)
        self.assertEqual(cap({"ttft_32k_seconds": 100}), 125)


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
