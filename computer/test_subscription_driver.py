import json
import os
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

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


if __name__ == "__main__":
    unittest.main()
