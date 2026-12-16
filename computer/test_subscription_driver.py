import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request

import native_mcp
import subscription_driver


class SubscriptionDriverTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        root = Path(work.name)
        (root / "SKILL.md").write_text("Use the computer tools.")
        self.args = SimpleNamespace(endpoint="http://127.0.0.1:1", gate=root / "gate.py", request="Read the window.")

    def run_with_replies(self, replies, steps=3):
        with patch.dict(os.environ, {"EVAL_COMPUTER_STEPS": str(steps), "EVAL_COMPUTER_SECONDS": "10"}), \
                patch.object(subscription_driver, "relay_turn", side_effect=replies) as relay, \
                patch.object(subscription_driver, "emit"), \
                patch.object(subscription_driver.subprocess, "run", return_value=subprocess.CompletedProcess(
                    [], 0, stdout="Window text", stderr="")) as gate:
            return subscription_driver.run(self.args), relay, gate

    def test_reissues_a_command_only_after_format_is_corrected(self):
        command = "omarchy computer read"
        payload = json.dumps({"command": command})
        answer, relay, gate = self.run_with_replies(
            [f"Next, read the window.\n{payload}", payload, '{"answer":"Window text"}'])
        self.assertEqual(answer, "Window text")
        self.assertEqual(gate.call_count, 1)
        self.assertEqual(gate.call_args.args[0][-1], command)
        self.assertIn("No command ran", relay.call_args_list[1].args[1])
        self.assertIn("Window text", relay.call_args_list[2].args[1])

    def test_ambiguous_reply_remains_data(self):
        ambiguous = '{"command":"omarchy computer read","answer":"Done"}'
        answer, relay, gate = self.run_with_replies([ambiguous, ambiguous])
        self.assertEqual(answer, ambiguous)
        self.assertEqual(relay.call_count, 2)
        gate.assert_not_called()

    def test_format_retry_uses_the_existing_step_budget(self):
        malformed = 'Next. {"command":"omarchy computer read"}'
        answer, relay, gate = self.run_with_replies([malformed, '{"command":"omarchy computer read"}'], steps=1)
        self.assertEqual(answer, "")
        self.assertIn("The tool budget is spent", relay.call_args_list[1].args[1])
        gate.assert_not_called()


class NativeToolTest(unittest.TestCase):
    def test_outer_timeout_retains_native_progress(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "turn.jsonl"
            path.write_text('{"type":"native_tool_progress"}\n')
            with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "harness"), *sys.path]):
                read = runpy.run_path(str(Path(__file__).with_name("run")))["transcript"]
            turns, _, answer, error, interaction = read(path)
            self.assertEqual((turns, answer, error, interaction), (1, "", False, "native"))

    def test_native_comparison_refuses_text_fallback(self):
        args = SimpleNamespace(endpoint="http://127.0.0.1:1", gate=Path("gate.py"),
                               request="Read the window.", native_gate_port=0, native_required=True)
        unavailable = HTTPError(args.endpoint, 502, "", {}, None)
        with patch.dict(os.environ, {"EVAL_COMPUTER_STEPS": "1"}), \
                patch.object(subscription_driver, "relay_request", side_effect=unavailable):
            with self.assertRaisesRegex(RuntimeError, "Native subscription session failed"):
                subscription_driver.native_session(args, time.monotonic() + 10)
            args.native_required = False
            self.assertIsNone(subscription_driver.native_session(args, time.monotonic() + 10))

    def test_stdio_tool_only_posts_the_command_to_the_fixed_worker_port(self):
        reply = {"content": [{"type": "text", "text": "done"}], "isError": False}
        args = {"name": "desktop", "arguments": {"command": "omarchy agent computer windows"}}
        with patch.dict(os.environ, {"EVAL_GATE_TOKEN": "example-session-nonce"}), \
                patch.object(native_mcp, "relay_request", return_value=reply) as relay:
            self.assertEqual(native_mcp.request_result("tools/call", args, 43210), reply)
            self.assertEqual(relay.call_count, 1)
            request = relay.call_args.args[0]
            self.assertEqual(request.full_url, "http://127.0.0.1:43210/desktop")
            self.assertEqual(json.loads(request.data), args["arguments"])
            args["arguments"]["endpoint"] = "http://example.invalid"
            with self.assertRaises(ValueError):
                native_mcp.request_result("tools/call", args, 43210)
            self.assertEqual(relay.call_count, 1)

    def test_worker_relay_checks_session_and_enforces_existing_tool_budget(self):
        with subscription_driver.HTTPServer(("127.0.0.1", 0), subscription_driver.WorkerGate) as server:
            server.auth = b"Bearer example-session-nonce"
            server.budget, server.calls = 1, 0
            server.gate, server.deadline = Path("gate.py"), time.monotonic() + 10
            thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .01})
            thread.start()
            try:
                url = f"http://127.0.0.1:{server.server_port}/desktop"
                command = "omarchy agent computer windows"
                data = json.dumps({"command": command}).encode()
                with self.assertRaises(HTTPError) as unauthorized:
                    subscription_driver.relay_request(Request(url, data=data), 2)
                self.assertEqual(unauthorized.exception.code, 404)
                authorized = Request(url, data=data, headers={"Authorization": server.auth.decode()})
                with patch.object(subscription_driver.subprocess, "run", return_value=subprocess.CompletedProcess(
                        [], 0, stdout="Window text", stderr="")) as gate:
                    self.assertEqual(subscription_driver.relay_request(authorized, 2)["content"][0]["text"], "Window text")
                    self.assertTrue(subscription_driver.relay_request(authorized, 2)["isError"])
                    self.assertEqual(gate.call_count, 1)
                    self.assertEqual(gate.call_args.args[0][-2:], ["gate.py", command])
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
