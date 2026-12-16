import argparse
from hashlib import sha1, sha256
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import Mock, patch

from client_outcome import client_outcome
from control_inputs import desktop_lock, generated_control, verify_code
from judge_queue import subscription_judge
from native_desktop import Desktop
from office_control import DOCUMENTS, main as office_control
from pilot_metrics import summarize
from ports import ADAPTERS, SITES, WEBSITE_ONLY


class UsageError(ValueError):
    pass


def fake_desktop_parser(verb):
    class Parser(argparse.ArgumentParser):
        def error(self, message):
            raise UsageError(message)

    parser = Parser(prog=verb)
    parser.add_argument("--out")
    parser.add_argument("--confirm", action="store_true")
    return parser


class ControlTest(unittest.TestCase):
    def test_census_routes_exist_and_website_only_routes_have_site_scope(self):
        self.assertLessEqual(WEBSITE_ONLY, SITES.keys())
        for task_id, adapter in ADAPTERS.items():
            self.assertTrue(Path(__file__).with_name(adapter).is_file())
            self.assertEqual(adapter == "site_control.py", task_id in SITES)

    def test_terminal_action_seals_the_desktop_and_rejects_later_actions(self):
        actor, log = Mock(), StringIO()
        desktop = Desktop(actor, log, 1800, 500, fake_desktop_parser, UsageError,
                          start=time.monotonic(), state_boundary=("desktop", Path("trial")))
        with patch("native_desktop.quiesce") as seal:
            reply, observation = desktop.command("finish FAIL")
            self.assertFalse(reply["isError"])
            self.assertFalse(observation)
            seal.assert_called_once_with(actor, "desktop", Path("trial"))
            self.assertEqual(json.loads(log.getvalue())["action"], "FAIL")
            with self.assertRaisesRegex(ValueError, "already ended"):
                desktop.command("omarchy agent computer key Return")
        actor.trial_command.assert_not_called()

    def test_client_limit_after_tool_connection_is_not_a_score(self):
        with TemporaryDirectory() as directory:
            trace = Path(directory) / "client.jsonl"
            trace.write_text('{"type":"thread.started"}\n'
                             '{"type":"error","message":"You have reached your usage limit"}\n')
            self.assertEqual(client_outcome(trace, "sol", 124)["outcome"], "provider-limit")
            trace.write_text('{"type":"thread.started"}\n')
            self.assertEqual(client_outcome(trace, "sol", 1)["outcome"], "infrastructure")
            trace.write_text('{"type":"turn.completed"}\n')
            self.assertEqual(client_outcome(trace, "sol", 0)["outcome"], "completed")

    def test_judge_queue_keeps_image_bytes_and_checks_the_request_contract(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            queue = root / "judge"
            queue.mkdir()
            first = root / "first.bin"
            second = root / "second.bin"
            first.write_bytes(b"\x89PNG\r\n\x1a\nexample")
            second.write_bytes(b"\xff\xd8\xffexample")
            paths = [str(first), str(second)]
            (queue / "1.answer").write_text("YES")
            judge = subscription_judge(root, queue, expected_options={"max_tokens": 5}, image_count=2)
            with self.assertRaises(ValueError):
                judge("check", paths, {"max_tokens": 6}, default_model="gpt-5.2")
            self.assertEqual(judge("check", paths, {"max_tokens": 5}, default_model="gpt-5.2"), "YES")
            request = json.loads((queue / "1.json").read_text())
            self.assertEqual(request["images"], ["1-0.png", "1-1.jpg"])
            self.assertEqual((queue / "1-0.png").read_bytes(), first.read_bytes())
            self.assertEqual((queue / "1-1.jpg").read_bytes(), second.read_bytes())

    def test_office_setup_uses_the_pinned_sources_for_renamed_documents(self):
        self.assertEqual(DOCUMENTS["004"][1]["stanford-nlp-seminar-talk-v2.pptx"][0],
                         "stanford-nlp-seminar-talk-v2_2.pptx")
        self.assertEqual(DOCUMENTS["014"][1]["Gatsby_Beautiful_Days_Essay.docx"][0],
                         "Gatsby_Beautiful_Days_Essay_update.docx")

    def test_pilot_metrics_require_a_finished_log_and_keep_unpaired_actions(self):
        log = (b'{"event":"observation","sent":10}\n'
               b'{"event":"tool","verb":"type","see_to_act_seconds":1}\n'
               b'{"event":"tool","verb":"click","see_to_act_seconds":null}\n')
        with self.assertRaisesRegex(ValueError, "completed native tool log"):
            summarize(log, b"0.5\n")
        result = summarize(log + b'{"event":"finish","received":13,"calls":3}\n', b"0.5\n")
        self.assertEqual(result["elapsed_seconds"], 3)
        self.assertEqual(result["mcp_calls"], 3)
        self.assertEqual(result["attempted_actions"], 2)
        self.assertEqual(result["see_to_act_seconds"], {"count": 1, "mean": 1, "median": 1})

    def test_desktop_lock_rejects_a_second_holder_until_released(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            with desktop_lock(root):
                with self.assertRaisesRegex(RuntimeError, "desktop is in use"), desktop_lock(root):
                    self.fail("Two clients entered the same desktop")
            with desktop_lock(root):
                pass

    def test_impress_reference_requires_completed_deck_and_digest(self):
        args = ["office_control.py", "reference", "release", "tasks", "fixtures", "output", "--task", "004"]
        for additions in ([], ["--reference", "deck.pptx"]):
            with self.subTest(additions=additions), patch("sys.argv", args + additions), \
                 patch("sys.stderr", StringIO()) as stderr, patch("office_control.Actor") as actor:
                with self.assertRaises(SystemExit):
                    office_control()
                self.assertIn("Task 004 requires --reference and --reference-sha256", stderr.getvalue())
                actor.assert_not_called()

    def test_gate_rejects_output_and_confirmation_without_running_desktop_commands(self):
        actor = Mock()
        desktop = Desktop(actor, StringIO(), 30, 10, fake_desktop_parser, UsageError)
        for command in (
            "omarchy agent computer screenshot --out /tmp/image.png",
            "omarchy agent computer screenshot --ou /tmp/image.png",
            "omarchy agent computer press --confirm",
        ):
            with self.subTest(command=command), self.assertRaises(ValueError):
                desktop.command(command)
        result, observation = desktop.command("omarchy agent computer --help")
        self.assertFalse(result["isError"])
        self.assertFalse(observation)
        actor.run.assert_not_called()

    def test_generated_control_requires_owned_location_and_exact_digest(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            controls = root / "controls"
            controls.mkdir()
            reference = controls / "reference.txt"
            reference.write_bytes(b"reference")
            digest = sha256(b"reference").hexdigest()
            self.assertEqual(generated_control(root, reference, digest), b"reference")
            alias = controls / "alias.txt"
            alias.symlink_to(reference)
            with self.assertRaises(ValueError):
                generated_control(root, alias, digest)
            with self.assertRaises(ValueError):
                generated_control(root, reference, "0" * 64)

    def test_release_verification_rejects_untracked_compiled_modules(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            release = root / "release"
            release.mkdir()
            manifest = root / "code-tree.manifest"
            (release / "module.py").write_bytes(b"pass\n")
            git_blob = sha1(b"blob 5\0pass\n").hexdigest()
            tree = f"100644 blob {git_blob}\tmodule.py\0".encode()
            manifest.write_bytes(tree)
            with patch("control_inputs.CODE_MANIFEST_SHA256", sha256(tree).hexdigest()):
                verify_code(release, manifest)
                (release / "module.so").write_bytes(b"unexpected binary")
                with self.assertRaises(ValueError):
                    verify_code(release, manifest)
