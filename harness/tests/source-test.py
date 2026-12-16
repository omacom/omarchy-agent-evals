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

    def test_pinned_run_rejects_extra_directories_and_uses_verified_copy(self):
        extra = self.checkout / "config/omarchy/empty"
        extra.mkdir()
        self.assertIn("checkout differs at config/omarchy/empty", self.source().stderr)
        extra.rmdir()

        harness, env = self.pinned_harness()
        settings = self.checkout / "config/omarchy/settings"
        task = json.loads((harness / "tasks.json").read_text())[0]["id"]
        source = harness / "omarchy-source"
        source.rename(harness / "original-source")
        self.write(source, '#!/bin/bash\n"${0%/*}/original-source" "$@" || exit\nprintf changed > "$TEST_SETTINGS"\n')
        stop = harness / "sandbox"
        self.write(stop, '#!/bin/bash\ncat "$OMARCHY_CLONE/config/omarchy/settings"\nexit 1\n')
        for path in (source, stop):
            path.chmod(0o755)
        subprocess.run([harness / "run", "mock", task, "test"], env=dict(env, TEST_SETTINGS=str(settings)),
                       capture_output=True, text=True)
        run = self.campaign / "runs/test"
        self.assertEqual(settings.read_text(), "changed")
        self.assertEqual((run / "home/.config/omarchy/settings").read_text(), "stock\n")
        self.assertEqual((run / "setup.log").read_text(), "stock\n")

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

    @unittest.skipUnless(shutil.which("bwrap"), "Bubblewrap is required")
    def test_sandbox_exposes_snapshot_below_scratch_home(self):
        harness, env = self.pinned_harness()
        self.campaign = self.root / "data/campaigns/fixture"
        frozen = self.source(worktree=self.checkout)
        self.assertEqual(frozen.returncode, 0, frozen.stderr)
        clone = self.campaign / "omarchy-worktree/tree"
        run = self.campaign / "runs/test"
        self.write(run / "provenance.json", json.dumps({"omarchy_worktree": json.loads(frozen.stdout)}))
        self.write(run / "home/scratch-marker", "scratch\n")
        result = subprocess.run([harness / "sandbox", run, "bash", "-ec",
                                 'test -r "$HOME/scratch-marker" && cmp "$1/bin/omarchy" /usr/share/omarchy/bin/omarchy',
                                 "fixture", clone],
                                env=dict(env, HOME=str(self.root), OMARCHY_CLONE=str(clone),
                                         EVAL_DATA=str(self.root / "data"), HYPRLAND_INSTANCE_SIGNATURE="fixture",
                                         EVAL_CREDENTIALS=""), capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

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

    def test_restore_requires_completed_runs_to_match_snapshot(self):
        self.assertEqual(self.source(worktree=self.checkout).returncode, 0)
        identity = json.loads((self.campaign / "omarchy-worktree/source.json").read_text())["identity"]
        self.write(self.campaign / "manifest.json", json.dumps({"omarchy_worktree": identity}))
        self.write(self.campaign / "runs/test/log", "done\n")
        for provenance, error in ((None, "Invalid provenance for completed run test"),
                                  (dict(identity, tree_sha256="0" * 64), "run provenance and frozen Omarchy tree disagree")):
            if provenance is not None:
                self.write(self.campaign / "runs/test/provenance.json", json.dumps({"omarchy_worktree": provenance}))
            archive = self.root / "campaign.tar.zst"
            subprocess.run(["tar", "-C", self.root, "-I", "zstd", "-cf", archive, "campaign"], check=True)
            self.write(self.root / "campaign.json", json.dumps({"sha256": hashlib.sha256(archive.read_bytes()).hexdigest()}))
            result = subprocess.run([HARNESS / "restore", archive], env=dict(os.environ, EVAL_DATA=str(self.root)),
                                    capture_output=True, text=True)
            self.assertIn(error, result.stderr)
            self.assertFalse((self.root / "campaigns/campaign").exists())

    def test_archive_refuses_to_rewrite_frozen_source(self):
        self.campaign = self.root / "campaigns/test"
        fixture = "fixture-redaction-marker"
        self.skill.write_text(fixture)
        self.assertEqual(self.source(worktree=self.checkout).returncode, 0)
        env = dict(os.environ, EVAL_DATA=str(self.root), CAMPAIGN_DIR=str(self.campaign), CAMPAIGN="test",
                   EVAL_OPENROUTER_KEY=fixture)
        result = subprocess.run([HARNESS / "archive"], env=env, capture_output=True, text=True)
        self.assertIn("found EVAL_OPENROUTER_KEY in the frozen Omarchy source", result.stderr)
        self.assertFalse((self.root / "archive/test.tar.zst").exists())
        frozen = self.campaign / "omarchy-worktree/tree" / self.skill.relative_to(self.checkout)
        self.assertEqual(frozen.read_text(), fixture)

    def test_archive_rejects_key_in_frozen_source_metadata(self):
        fixture = "fixture-redaction-marker"
        for field in ("filename", "link target"):
            with self.subTest(field=field):
                name = field.replace(" ", "-")
                self.campaign = self.root / "campaigns" / name
                path = self.checkout / "bin" / (fixture if field == "filename" else "alias")
                if field == "filename":
                    path.touch()
                else:
                    path.symlink_to(fixture)
                source = self.source(worktree=self.checkout)
                self.assertEqual(source.returncode, 0, source.stderr)
                path.unlink()
                (self.campaign / "runs").mkdir()
                env = dict(os.environ, EVAL_DATA=str(self.root), CAMPAIGN_DIR=str(self.campaign),
                           CAMPAIGN=name, EVAL_OPENROUTER_KEY=fixture)
                result = subprocess.run([HARNESS / "archive"], env=env, capture_output=True, text=True)
                self.assertNotIn(fixture, result.stdout + result.stderr)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse((self.root / "archive" / f"{name}.tar.zst").exists())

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

    def test_first_manifest_is_published_only_after_a_successful_write(self):
        harness, env = self.pinned_harness()
        for name in ("setup", "bench"):
            self.write(harness / name, "#!/bin/bash\nexit 0\n")
        jq = self.root / "bin/jq"
        self.write(jq, '#!/bin/bash\nif [[ $1 == -n && -n ${INTERRUPT:-} ]]; then printf "{"; exit 1; fi\nexec "$REAL_JQ" "$@"\n')
        jq.chmod(0o755)
        env.update(NO_JUDGE="1", PATH=f"{jq.parent}:{env['PATH']}", REAL_JQ=shutil.which("jq"))
        command = [harness / "campaign", "fixture", "mock"]
        result = subprocess.run(command, env=dict(env, INTERRUPT="1"), capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.campaign / "manifest.json").exists())
        result = subprocess.run(command, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads((self.campaign / "manifest.json").read_text())["campaign"], "fixture")

    def test_make_feedback_uses_remaining_task_time(self):
        harness, env = self.pinned_harness()
        pin_file = harness / "pins.json"
        pins = json.loads(pin_file.read_text())
        self.write(pin_file, json.dumps(dict(pins, task_timeout=3)))
        fixtures = {
            "sandbox": """#!/bin/bash
[[ $2 == env ]] && exit 0
if [[ -d $1/home/Work/example ]]; then
  touch "$1/feedback-started"
  sleep 2
  touch "$1/feedback-ended"
else
  touch "$1/opened"
  if [[ $* == *--continue* ]]; then
    mkdir "$1/home/Work/example"
    sleep 1.5
  fi
fi
""",
            "make-prompt": "#!/bin/bash\necho fixture\n",
            "probe": "#!/bin/bash\nexit 0\n",
        }
        for name, script in fixtures.items():
            self.write(harness / name, script)
            (harness / name).chmod(0o755)
        task = next(task["id"] for task in json.loads((harness / "tasks.json").read_text()) if task["id"].startswith("app-"))
        result = subprocess.run([harness / "run", "pi:fixture", task, "test"],
                                env=dict(env, EVAL_PI_RELAY="http://127.0.0.1:1234/v1",
                                         EVAL_PI_CONTEXT="1024", EVAL_COMPARE_ROUTE="pi:fixture"),
                                capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        run = self.campaign / "runs/test"
        self.assertEqual((run / "wall-seconds").read_text().strip(), "3")
        self.assertEqual((run / "feedback-turn").read_text().strip(), "2")
        self.assertTrue((run / "timed-out").is_file())
        self.assertTrue((run / "home/Work/example").is_dir())
        self.assertTrue((run / "feedback-started").is_file())
        self.assertFalse((run / "feedback-ended").exists())

    def test_capped_first_delivery_is_presented_as_spec_evidence(self):
        harness, env = self.pinned_harness()
        task = next(task["id"] for task in json.loads((harness / "tasks.json").read_text()) if task["id"].startswith("app-"))
        run = self.campaign / "runs" / f"fixture-{task}"
        self.write(run / "log", "done\n")
        self.write(run / "agent", "pi:fixture\n")
        self.write(run / "auto.json", json.dumps({"made": True, "feedback_given": False}))
        self.write(run / "home/Work/example/source.qml", "fixture\n")
        self.write(run / "final/shots/artifact.png", "fixture\n")
        self.write(run / "final/metrics.json", json.dumps({"dir": f"{self.root}/home/Work/example"}))
        result = subprocess.run([harness / "judge-prep"], env=dict(env, HOME=f"{self.root}/home"),
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        layout = next((self.campaign / "judging/make" / task).glob("*/checklist.md")).parent
        self.assertTrue((layout / "pre/made/example/source.qml").is_file())
        self.assertTrue((layout / "pre/shots/artifact.png").is_file())
        self.assertIn("No feedback turn ran", (layout / "checklist.md").read_text())

    def test_stopwatch_without_feedback_uses_final_screenshots(self):
        harness, env = self.pinned_harness()
        run = self.campaign / "runs/test"
        self.write(run / "task", "app-stopwatch\n")
        self.write(run / "final/metrics.json", json.dumps({
            "dir": "stopwatch",
            "provenance": {"omarchy_verified_pin": self.pin},
        }))
        self.write(run / "final/shots/idle.png", "idle\n")
        self.write(run / "final/shots/running.png", "running\n")
        command = self.root / "bin/magick"
        self.write(command, "#!/bin/bash\nprintf '3276 (0.05)\\n' >&2\n")
        command.chmod(0o755)
        result = subprocess.run([harness / "check-make", run],
                                env=dict(env, PATH=f"{command.parent}:{env['PATH']}"),
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        items = json.loads((run / "auto.json").read_text())["spec"]
        self.assertEqual(items["runs"]["score"], 1)
        self.assertIn("RMSE idle vs running", items["runs"]["evidence"])

        self.write(run / "feedback-turn", "2\n")
        self.write(run / "pre/metrics.json", (run / "final/metrics.json").read_text())
        for name in ("idle.png", "running.png"):
            (run / "final/shots" / name).rename(run / name)
            self.write(run / "pre/shots" / name, "fixture\n")
        result = subprocess.run([harness / "check-make", run],
                                env=dict(env, PATH=f"{command.parent}:{env['PATH']}"),
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads((run / "auto.json").read_text())["spec"]["runs"]["score"], 1)

    def test_bench_rejects_duplicate_ids_before_dispatch(self):
        harness, env = self.pinned_harness()
        task = json.loads((harness / "tasks.json").read_text())[0]["id"]
        result = subprocess.run([harness / "bench", "mock", "fixture", task, task],
                                env=env, capture_output=True, text=True)
        self.assertIn(f"Duplicate task '{task}'", result.stderr)
        self.assertFalse((self.campaign / "task-ids").exists())

    def test_final_probe_uses_verified_pin_after_checkout_changes(self):
        harness, env = self.pinned_harness()
        task = json.loads((harness / "tasks.json").read_text())[0]["id"]
        self.write(harness / "run", """#!/bin/bash
run=$RUNS_DIR/$3
mkdir -p "$run"
printf 'make\n' > "$run/kind"
printf changed > "$OMARCHY_CLONE/config/omarchy/settings"
printf 'done\n' > "$run/log"
""")
        self.write(harness / "probe", """#!/bin/bash
mkdir -p "$1/$2"
cat "$OMARCHY_CLONE/config/omarchy/settings" > "$1/$2/metrics.json"
""")
        self.write(harness / "check-make", "#!/bin/bash\nexit 0\n")
        for name in ("run", "probe", "check-make"):
            (harness / name).chmod(0o755)
        result = subprocess.run([harness / "bench", "mock", "fixture", task],
                                env=dict(env, PARALLEL="1"), capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual((self.checkout / "config/omarchy/settings").read_text(), "changed")
        self.assertEqual((self.campaign / "runs" / f"fixture-{task}" / "final/metrics.json").read_text(), "stock\n")

    def test_campaign_does_not_finish_after_run_source_verification_failure(self):
        harness, env = self.pinned_harness()
        task = json.loads((harness / "tasks.json").read_text())[0]["id"]
        self.write(harness / "setup", "#!/bin/bash\nexit 0\n")
        self.write(harness / "run", '#!/bin/bash\nprintf changed > "$OMARCHY_CLONE/config/omarchy/settings"\n'
                                    'exec "${0%/*}/real-run" "$@"\n')
        shutil.copy2(HARNESS / "run", harness / "real-run")
        for name in ("setup", "run"):
            (harness / name).chmod(0o755)
        result = subprocess.run([harness / "campaign", "fixture", "mock"],
                                env=dict(env, PARALLEL="1", TASKS=task, NO_JUDGE="1"), capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Pinned Omarchy checkout differs", result.stdout)
        self.assertFalse((self.campaign / "runs-done").exists())

    def test_judge_loop_requires_runs_done_even_after_campaign_pid_dies(self):
        harness, env = self.pinned_harness()
        campaign = self.root / "data/campaigns/fixture"
        self.write(campaign / "campaign.pid", "2147483647\n")
        self.write(self.root / "bin/ssh", '#!/bin/bash\nexec bash -c "$2"\n')
        (self.root / "bin/ssh").chmod(0o755)
        for step in ("judge-prep", "judge-from", "tally", "archive", "scores"):
            self.write(harness / step, f'#!/bin/bash\ntouch "{self.root}/{step}-called"\n')
            (harness / step).chmod(0o755)
        env.update(PATH=f"{self.root}/bin:{env['PATH']}", EVAL_REMOTE_ROOT=str(self.root))
        env.pop("NO_ARCHIVE", None)
        command = [harness / "judge-loop", "fixture-host", "fixture"]
        result = subprocess.run(command, env=env, timeout=5, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("stopped before writing runs-done", result.stderr)
        self.assertFalse((self.root / "archive-called").exists())
        self.assertFalse((self.root / "scores-called").exists())

        (campaign / "campaign.pid").unlink()
        (campaign / "runs").mkdir()
        result = subprocess.run(command, env=env, timeout=5, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("stopped before writing runs-done", result.stderr)

        (campaign / "runs-done").touch()
        self.write(self.root / "results/campaigns/fixture.json", '{"rows": []}\n')
        result = subprocess.run(command, env=env, timeout=5, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.root / "archive-called").exists())
        self.assertTrue((self.root / "scores-called").exists())

    def test_standalone_check_config_requires_verified_source(self):
        defaults = self.checkout / "config/omarchy/shell.json"
        self.write(defaults, "{}\n")
        self.git("add", ".")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.com", "commit", "-qm", "Shell defaults")
        self.pin = self.git("rev-parse", "HEAD").stdout.strip()
        harness, env = self.pinned_harness()
        self.write(harness / "sandbox", """#!/bin/bash
case " $* " in
  *" lua "*) echo '{"config": {}, "calls": []}' ;;
  *" Hyprland "*) echo 'Config parsing result: config ok' ;;
esac
""")
        run = self.campaign / "runs/test"
        self.write(run / "task", "cfg-keyboard\n")
        self.write(run / "provenance.json", json.dumps({"omarchy_verified_pin": self.pin}))
        self.write(run / "home/.config/omarchy/shell.json", "{}\n")
        command = [harness / "check-config", run]
        result = subprocess.run(command, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        cache = run / "check.json"
        self.assertIn("checks_version", json.loads(cache.read_text()))

        self.write(defaults, '{"bar": {}}\n')
        cache.unlink()
        result = subprocess.run(command, env=env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("checkout differs at config/omarchy/shell.json", result.stderr)
        self.assertFalse(cache.exists())

        legacy = self.root / "legacy"
        snapshot = legacy / "omarchy-worktree"
        files = {"bin/omarchy": "stock\n", "config/omarchy/shell.json": "{}\n",
                 "default/agents/skills/omarchy/SKILL.md": "stock\n"}
        digest = hashlib.sha256()
        for name, content in sorted(files.items()):
            self.write(snapshot / "tree" / name, content)
            digest.update(json.dumps([name, "file", hashlib.sha256(content.encode()).hexdigest()]).encode())
        identity = {"commit": self.pin}
        self.write(snapshot / "source.json", json.dumps({"identity": identity, "tree_sha256": digest.hexdigest()}))
        legacy_run = legacy / "runs/test"
        shutil.copytree(run, legacy_run)
        self.write(legacy_run / "provenance.json", json.dumps({"omarchy_worktree": identity}))
        result = subprocess.run([harness / "check-config", legacy_run], env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((legacy_run / "check.json").exists())
        (legacy_run / "check.json").unlink()
        self.write(snapshot / "tree/config/omarchy/shell.json", '{"bar": {}}\n')
        result = subprocess.run([harness / "check-config", legacy_run], env=env, capture_output=True, text=True)
        self.assertIn("Frozen Omarchy tree changed", result.stderr)
        self.assertFalse((legacy_run / "check.json").exists())

    def test_standalone_make_checks_require_verified_measurement_source(self):
        harness, env = self.pinned_harness()
        env.update(CAMPAIGN="fixture", HOME=str(self.root), HYPRLAND_INSTANCE_SIGNATURE="fixture",
                   EVAL_CREDENTIALS="")
        run = self.campaign / "runs/test"
        self.write(run / "task", "theme-forest\n")
        self.write(run / "log", "done\n")
        self.write(run / "omarchy-rev", self.pin)
        self.write(run / "provenance.json", json.dumps({"omarchy_verified_pin": self.pin}))
        probe = [harness / "probe", run, "final"]
        check = [harness / "check-make", run]
        tally = [harness / "tally"]
        cache = run / "auto.json"
        record = self.root / "results/campaigns/fixture.json"

        for command in (probe, check, tally):
            result = subprocess.run(command, env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(record.read_text())["version"].get("pinned_source"), "verified")
        cached = json.loads(cache.read_text())
        cached.pop("provenance", None)
        self.write(cache, json.dumps(cached))

        self.skill.write_text("dirty\n")
        for command in (probe, check):
            with self.subTest(command=command[0].name):
                result = subprocess.run(command, env=env, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Pinned Omarchy checkout differs", result.stderr)
        with self.subTest(command="tally"):
            result = subprocess.run(tally, env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            campaign = json.loads(record.read_text())
            self.assertNotIn("pinned_source", campaign["version"])
            self.assertEqual(campaign["rows"][0]["unscored"], "cached check source is unverified")

        self.skill.write_text("stock\n")
        final = run / "final/metrics.json"
        metrics = json.loads(final.read_text())
        metrics.pop("provenance", None)
        self.write(final, json.dumps(metrics))
        cache.unlink()
        result = subprocess.run(check, env=env, capture_output=True, text=True)
        self.assertIn("final probe source is unverified", result.stderr)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(cache.exists())

    def test_make_scores_exclude_unverified_pre_feedback_metrics(self):
        harness, env = self.pinned_harness()
        env.update(CAMPAIGN="fixture")
        self.write(harness / "tasks.json", json.dumps([{
            "id": "theme-forest", "kind": "make",
            "spec": [{"id": "contrast", "auto": "theme_fg_contrast"}],
            "feedback_spec": [{"id": "intact", "auto": "theme_intact"}],
        }]))
        pins = json.loads((harness / "pins.json").read_text())
        self.write(harness / "pins.json", json.dumps(dict(pins, judges={})))
        run = self.campaign / "runs/test"
        provenance = {"omarchy_verified_pin": self.pin}
        self.write(run / "task", "theme-forest\n")
        self.write(run / "log", "done\n")
        self.write(run / "omarchy-rev", self.pin)
        self.write(run / "provenance.json", json.dumps(provenance))
        self.write(run / "feedback-turn", "1\n")
        metrics = {"dir": "forest", "fg_contrast": 8, "provenance": provenance}
        for stage in ("pre", "final"):
            self.write(run / stage / "metrics.json", json.dumps(metrics))

        check = [harness / "check-make", run]
        tally = [harness / "tally"]
        record = self.root / "results/campaigns/fixture.json"
        result = subprocess.run(check, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        cache = run / "auto.json"
        cached = cache.read_text()
        result = subprocess.run(tally, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(record.read_text())["rows"][0]["score"], 100)
        metrics.pop("provenance")
        self.write(run / "pre/metrics.json", json.dumps(metrics))
        cache.unlink()
        with self.subTest("checker"):
            result = subprocess.run(check, env=env, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("pre probe source is unverified", result.stderr)
            self.assertIn("excluded 1 of 2 make measurements", result.stderr)
            self.assertFalse(cache.exists())

        with self.subTest("cached score"):
            self.write(cache, cached)
            result = subprocess.run(tally, env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            campaign = json.loads(record.read_text())
            self.assertIsNone(campaign["rows"][0]["score"])
            self.assertNotIn("pinned_source", campaign["version"])
            self.assertIn("pre probe source is unverified", campaign["rows"][0]["unscored"])
            self.assertIn("excluded 1 make measurement without verified provenance", result.stdout)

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
        identity = json.loads(frozen.stdout)
        self.write(self.campaign / "manifest.json", json.dumps({
            "omarchy_worktree": identity, "tasks": "dev",
        }))
        task = json.loads((HARNESS / "heldout/tasks.json").read_text())[0]["id"]
        self.write(self.campaign / "runs/fixture/task", task)
        self.write(self.campaign / "runs/fixture/log", "done\n")
        self.write(self.campaign / "runs/fixture/provenance.json", json.dumps({"omarchy_worktree": identity}))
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
