#!/usr/bin/python3
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

HARNESS = Path(__file__).resolve().parents[1]


class SourceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.checkout = self.root / "checkout"
        self.checkout.mkdir()
        self.write(self.checkout / "config/omarchy/settings", "stock\n")
        self.skill = self.checkout / "default/agents/skills/omarchy/SKILL.md"
        self.write(self.skill, "stock\n")
        self.write(self.checkout / "bin/omarchy", "stock\n")
        self.git("init", "-q")
        self.git("add", ".")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.com", "commit", "-qm", "Fixture")
        self.pin = self.git("rev-parse", "HEAD").stdout.strip()
        self.campaign = self.root / "campaign"

    def write(self, path, content):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

    def git(self, *args):
        return subprocess.run(["git", "-C", self.checkout, *args], check=True, capture_output=True, text=True)

    def source(self, mode="select", worktree=""):
        return subprocess.run([HARNESS / "omarchy-source", mode, self.pin, self.checkout, self.campaign, worktree],
                              capture_output=True, text=True)

    def test_pin_rejects_hidden_edit(self):
        self.assertEqual(self.source().stdout.strip(), "null")
        self.git("update-index", "--assume-unchanged", str(self.skill.relative_to(self.checkout)))
        self.skill.write_text("edited\n")
        self.assertNotEqual(self.source().returncode, 0)

    def test_worktree_freezes_exact_bytes(self):
        self.git("config", "core.autocrlf", "true")
        self.skill.write_bytes(b"edited\n")
        result = self.source(worktree=self.checkout)
        self.assertEqual(result.returncode, 0, result.stderr)
        identity = json.loads(result.stdout)
        self.assertIn("tree_sha256", identity)
        snapshot = self.campaign / "omarchy-worktree/tree"
        self.assertEqual((snapshot / self.skill.relative_to(self.checkout)).read_bytes(), b"edited\n")
        self.write(self.campaign / "manifest.json", json.dumps({"omarchy_worktree": identity}))
        self.assertEqual(self.source("verify").returncode, 0)

        self.skill.write_bytes(b"edited\r\n")
        self.assertNotEqual(self.source(worktree=self.checkout).returncode, 0)

    def test_snapshot_must_match_campaign_manifest(self):
        original = self.source(worktree=self.checkout)
        self.assertEqual(original.returncode, 0, original.stderr)
        other = self.campaign
        self.campaign = self.root / "previous"
        self.skill.write_text("different tree\n")
        previous = self.source(worktree=self.checkout)
        self.assertEqual(previous.returncode, 0, previous.stderr)
        self.campaign = other
        self.write(self.campaign / "manifest.json", json.dumps({"omarchy_worktree": json.loads(previous.stdout)}))
        self.assertIn("manifest and frozen Omarchy tree disagree", self.source("verify").stderr)
        self.assertNotEqual(self.source().returncode, 0)

    def test_config_links_are_rejected(self):
        (self.checkout / "config/omarchy/alias").symlink_to("settings")
        for mode in ("check", "select"):
            result = self.source(mode, self.checkout)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Unsafe Omarchy snapshot symlink", result.stderr)
        self.assertFalse((self.campaign / "omarchy-worktree").exists())

    def test_archive_keeps_run_results_and_excludes_private_home_files(self):
        name = "sample[dev]"
        directory = self.root / "campaigns" / name
        run = directory / "runs" / "test"
        self.write(run / "home/.config/omarchy/agent-local/key", "fixture\n")
        self.write(run / "home/.claude.json", "{}\n")
        self.write(run / "result", "kept\n")
        app = run / "home/Work/app"
        self.write(app / "source.js", "kept\n")
        self.write(app / "build/object", "discarded\n")
        self.write(app / "node_modules/package/index.js", "discarded\n")
        self.write(run / "home/.npm/cache", "discarded\n")
        self.write(directory / "other/runs/test/build/example", "kept\n")
        env = dict(os.environ, EVAL_DATA=str(self.root), CAMPAIGN=name, CAMPAIGN_DIR=str(directory))
        result = subprocess.run([HARNESS / "archive"], env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        members = subprocess.check_output(["tar", "-I", "zstd", "-tf", self.root / "archive" / f"{name}.tar.zst"], text=True)
        self.assertIn(f"{name}/runs/test/result", members)
        self.assertIn("/home/Work/app/source.js", members)
        self.assertIn("/other/runs/test/build/example", members)
        self.assertNotIn("/agent-local/key", members)
        self.assertNotIn("/.claude.json", members)
        self.assertNotIn("/home/Work/app/build/object", members)
        self.assertNotIn("/node_modules/", members)
        self.assertNotIn("/.npm/", members)

    def test_campaign_reuses_task_selection(self):
        harness = self.root / "harness"
        for name in ("campaign", "common.sh", "pins.json", "prefixes.json"):
            harness.mkdir(exist_ok=True)
            shutil.copy2(HARNESS / name, harness / name)
        self.write(harness / "setup", "#!/bin/bash\nexit 0\n")
        self.write(harness / "omarchy-source", "#!/bin/bash\necho null\n")
        self.write(harness / "bench", '#!/bin/bash\nprintf "%s\\n" "${EVAL_TASK_SPLIT:-all}" > "$CAMPAIGN_DIR/selection"\n')
        for name in ("setup", "omarchy-source", "bench"):
            (harness / name).chmod(0o755)
        self.write(self.campaign / "manifest.json", json.dumps({"campaign": "fixture", "tasks": "dev", "agents": []}))
        env = dict(os.environ, EVAL_DATA=str(self.root), CAMPAIGN_DIR=str(self.campaign), NO_JUDGE="1")
        env.pop("EVAL_TASK_SPLIT", None)
        env.pop("TASKS", None)
        result = subprocess.run([harness / "campaign", "fixture", "mock"], env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.campaign / "selection").read_text(), "dev\n")
        result = subprocess.run([harness / "campaign", "fixture", "mock"], env=dict(env, EVAL_TASK_SPLIT="heldout"),
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)

    def test_separate_steps_enforce_campaign_selection(self):
        frozen = self.source(worktree=self.checkout)
        self.assertEqual(frozen.returncode, 0, frozen.stderr)
        self.write(self.campaign / "manifest.json", json.dumps({
            "omarchy_worktree": json.loads(frozen.stdout), "tasks": "dev",
        }))
        task = json.loads((HARNESS / "heldout/tasks.json").read_text())[0]["id"]
        self.write(self.campaign / "runs/fixture/task", task)
        self.write(self.campaign / "runs/fixture/log", "done\n")
        env = dict(os.environ, EVAL_DATA=str(self.root), CAMPAIGN="fixture", CAMPAIGN_DIR=str(self.campaign),
                   PARALLEL="invalid")
        for script, args in (("bench", ("mock", "fixture", task)), ("run", ("mock", task, "fixture")),
                             ("tally", ())):
            with self.subTest(script=script):
                result = subprocess.run([HARNESS / script, *args], env=env, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("outside the campaign's recorded selection", result.stderr)


if __name__ == "__main__":
    unittest.main()
