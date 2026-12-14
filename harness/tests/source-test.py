#!/usr/bin/python3
import hashlib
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

    def test_pin_uses_the_original_git_object(self):
        self.skill.write_text("changed\n")
        self.git("add", str(self.skill.relative_to(self.checkout)))
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.com", "commit", "-qm", "Replacement")
        replacement = self.git("rev-parse", "HEAD").stdout.strip()
        self.git("update-ref", "HEAD", self.pin)
        self.git("replace", self.pin, replacement)
        self.assertIn("Pinned Omarchy checkout differs", self.source().stderr)

    def test_pinned_campaign_cannot_switch_revisions(self):
        self.write(self.campaign / "manifest.json", json.dumps({"omarchy": "a" * 40}))
        self.assertIn("uses a different Omarchy pin", self.source().stderr)
        self.assertEqual(self.source("verify").returncode, 0)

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
        self.assertIn("and frozen Omarchy tree disagree", self.source("verify").stderr)
        self.assertNotEqual(self.source().returncode, 0)

    def test_config_links_are_rejected(self):
        (self.checkout / "config/omarchy/alias").symlink_to("settings")
        for mode in ("check", "select"):
            result = self.source(mode, self.checkout)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Unsafe Omarchy snapshot symlink", result.stderr)
        self.assertFalse((self.campaign / "omarchy-worktree").exists())

    def test_model_credentials_are_refused_before_snapshot(self):
        self.write(self.checkout / "config/omarchy/agent-local/key", "fixture\n")
        result = self.source(worktree=self.checkout)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Local model credentials do not belong", result.stderr)
        self.assertFalse((self.campaign / "omarchy-worktree").exists())

    def test_worktree_run_requires_its_snapshot_without_manifest(self):
        frozen = self.source(worktree=self.checkout)
        self.assertEqual(frozen.returncode, 0, frozen.stderr)
        self.write(self.campaign / "runs/fixture/provenance.json",
                   json.dumps({"omarchy_worktree": json.loads(frozen.stdout)}))
        shutil.rmtree(self.campaign / "omarchy-worktree")
        result = self.source("verify")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("needs its frozen Omarchy tree", result.stderr)

    def test_snapshot_metadata_requires_a_regular_file(self):
        result = self.source(worktree=self.checkout)
        self.assertEqual(result.returncode, 0, result.stderr)
        metadata = self.campaign / "omarchy-worktree/source.json"
        metadata.unlink()
        metadata.mkdir()
        self.assertIn("Expected a local Omarchy snapshot", self.source("verify").stderr)

    def test_archive_keeps_run_results_and_excludes_private_home_files(self):
        name = "sample[dev]"
        directory = self.root / "campaigns" / name
        run = directory / "runs" / "test"
        self.write(run / "home/.config/omarchy/agent-local/key", "fixture\n")
        self.write(run / "home/.claude.json", "{}\n")
        self.write(run / "nested/home/.config/omarchy/agent-local/key", "fixture\n")
        self.write(run / "nested/home/.claude.json", "{}\n")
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

    def test_restore_replaces_archived_metadata_link(self):
        name = "restore-fixture"
        original = self.root / "original"
        self.write(original / name / "kept", "fixture\n")
        (original / name / "archive.json").symlink_to("kept")
        archive = self.root / f"{name}.tar.zst"
        subprocess.run(["tar", "-C", original, "-I", "zstd", "-cf", archive, name], check=True)
        checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
        self.write(self.root / f"{name}.json", json.dumps({"sha256": checksum}))
        env = dict(os.environ, EVAL_DATA=str(self.root))
        result = subprocess.run([HARNESS / "restore", archive], env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        restored = self.root / "campaigns" / name
        self.assertFalse((restored / "archive.json").is_symlink())
        self.assertEqual((restored / "kept").read_text(), "fixture\n")

    def test_run_id_must_be_a_single_component(self):
        result = subprocess.run([HARNESS / "run", "mock", "unused", "nested/fixture"],
                                capture_output=True, text=True)
        self.assertIn("Run ID must be a single path component", result.stderr)

    def test_campaign_reuses_task_selection(self):
        harness = self.root / "harness"
        for name in ("campaign", "common.sh", "pins.json", "prefixes.json", "tasks.json"):
            harness.mkdir(exist_ok=True)
            shutil.copy2(HARNESS / name, harness / name)
        (harness / "heldout").mkdir()
        shutil.copy2(HARNESS / "heldout/tasks.json", harness / "heldout/tasks.json")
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

    def pinned_harness(self):
        harness = self.root / "harness"
        shutil.copytree(HARNESS, harness)
        pin_file = harness / "pins.json"
        pins = json.loads(pin_file.read_text())
        pins["omarchy"]["rev"] = self.pin
        self.write(pin_file, json.dumps(pins))
        env = dict(os.environ, EVAL_DATA=str(self.root), CAMPAIGN_DIR=str(self.campaign),
                   OMARCHY_CLONE=str(self.checkout), PARALLEL="invalid")
        env.pop("EVAL_TASK_SPLIT", None)
        return harness, env

    def test_standalone_bench_records_exact_task_ids(self):
        harness, env = self.pinned_harness()
        tasks = json.loads((harness / "tasks.json").read_text())
        subprocess.run([harness / "bench", "mock", "fixture"], env=dict(env, EVAL_TASK_SPLIT="dev"),
                       capture_output=True, text=True)
        recorded = (self.campaign / "task-ids").read_text()
        self.assertEqual(recorded.splitlines()[0], "dev")
        self.assertEqual(set(recorded.splitlines()[1:]), {task["id"] for task in tasks})
        tasks.append({"id": "new-task", "kind": "config"})
        self.write(harness / "tasks.json", json.dumps(tasks))
        resumed = subprocess.run([harness / "bench", "mock", "fixture"], env=dict(env, EVAL_TASK_SPLIT="dev"),
                                 capture_output=True, text=True)
        self.assertNotIn("different task selection", resumed.stderr)
        result = subprocess.run([harness / "bench", "mock", "fixture", "new-task"],
                                env=env, capture_output=True, text=True)
        self.assertIn("outside the campaign's recorded selection", result.stderr)
        self.assertEqual((self.campaign / "task-ids").read_text(), recorded)

    def test_bench_validates_ids_before_recording_and_rejects_subset(self):
        harness, env = self.pinned_harness()
        task = json.loads((harness / "tasks.json").read_text())[0]["id"]
        result = subprocess.run([harness / "bench", "mock", "fixture", "unknown-task"],
                                env=env, capture_output=True, text=True)
        self.assertIn("Unknown task 'unknown-task'", result.stderr)
        self.assertFalse((self.campaign / "task-ids").exists())
        subprocess.run([harness / "bench", "mock", "fixture"], env=dict(env, EVAL_TASK_SPLIT="dev"),
                       capture_output=True, text=True)
        result = subprocess.run([harness / "bench", "mock", "fixture", task], env=env, capture_output=True, text=True)
        self.assertIn("Use the complete recorded task selection", result.stderr)

    def test_bench_cannot_reuse_a_legacy_unverified_pinned_run(self):
        harness, env = self.pinned_harness()
        task = json.loads((harness / "tasks.json").read_text())[0]["id"]
        run = self.campaign / "runs" / f"fixture-{task}"
        self.write(run / "log", "done\n")
        self.write(run / "agent", "mock\n")
        self.write(run / "task", task)
        self.write(run / "provenance.json", "{}\n")
        result = subprocess.run([harness / "bench", "mock", "fixture", task],
                                env=dict(env, PARALLEL="1"), capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("original pinned source is unverified", result.stderr)

    def test_bench_retries_interrupted_legacy_provenance(self):
        harness, env = self.pinned_harness()
        task = json.loads((harness / "tasks.json").read_text())[0]["id"]
        run = self.campaign / "runs" / f"fixture-{task}"
        self.write(run / "log", "turn started\n")
        self.write(run / "agent", "mock\n")
        self.write(run / "provenance.json", "{")
        self.write(harness / "run", '#!/bin/bash\ntouch "$CAMPAIGN_DIR/retried"\nexit 1\n')
        self.write(harness / "spend", "#!/bin/bash\necho 0\n")
        for script in ("run", "spend"):
            (harness / script).chmod(0o755)
        self.assertEqual(self.source("verify").returncode, 0)
        result = subprocess.run([harness / "bench", "mock", "fixture", task],
                                env=dict(env, PARALLEL="1"), capture_output=True, text=True)
        self.assertTrue((self.campaign / "retried").exists(), result.stderr)

    def test_completed_run_rejects_invalid_provenance(self):
        run = self.campaign / "runs/fixture"
        self.write(run / "log", "done\n")
        self.write(run / "provenance.json", "{")
        self.assertIn("Invalid provenance for completed run", self.source("verify").stderr)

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
