"""Run the pinned Task 084 audio-workflow controls on an isolated actor."""

import argparse
import os
from pathlib import Path
from types import SimpleNamespace

from actor import Actor, HOME
from control_inputs import desktop_lock, score_environment, task_environment, verify_inputs


def qualify(args, actor):
    args.output.mkdir(mode=0o700)
    env, task = task_environment(args, "084")
    from desktop_env.evaluators.getters import general

    desktop = HOME / "Desktop"
    fixtures = args.assets / "task_084"
    inputs = {Path(path) for path in (task.DRY_VOICE, task.MUSIC_BED, task.PROCESSING_SPEC, task.REGIONS_TXT, task.JSFX_FILE)}
    outputs = {task.RESULT_AUDIO, task.RESULT_REPORT, task.JSFX_FILE}

    class Controller:
        def ensure_ready(self, use_proxy=False):
            if use_proxy:
                raise ValueError("The audio task uses its pinned local inputs")
            actor.computer("windows", "--foreground", "--json")
            return True

        def execute(self, command):
            expected = ["bash", "-lc", f"mkdir -p '{task.DESKTOP_DIR}' '{task.REAPER_EFFECTS_DIR}'"]
            if command != expected:
                raise ValueError("Use the original audio-workflow directory setup")
            actor.run(["/usr/bin/bash", *command[1:]])

        def download(self, files):
            for entry in files:
                path = Path(entry["path"])
                source = Path(entry["url"])
                if path not in inputs or path.parent != desktop or source != fixtures / path.name:
                    raise ValueError("Use the pinned audio-workflow fixtures")
                actor.run(["/usr/bin/tee", str(path)], input=source.read_bytes())

        def get_file(self, path):
            if path not in outputs:
                raise ValueError("Read only files requested by the audio evaluator")
            return actor.read_file(path)

    checks = {f"test -f '{path}' && echo OK || echo NO" for path in outputs}
    checks.update(f"cat '{path}' 2>/dev/null || true" for path in outputs)
    checks.add("ffprobe -v error -print_format json -show_streams -show_format "
               f"'{task.RESULT_AUDIO}' 2>/dev/null || true")

    def command_transport(url, json):
        command = json.get("command")
        if (url != "http://127.0.0.1:1/execute" or json.get("shell") is not True
                or not isinstance(command, str) or command not in checks or json.get("timeout") not in {15, 30}):
            raise ValueError("Use the original file checks and audio probe")
        read = actor.run(["/usr/bin/bash", "-c", command], text=True, timeout=json["timeout"])
        payload = {"status": "success", "returncode": read.returncode, "output": read.stdout, "error": read.stderr}
        return SimpleNamespace(status_code=200, json=lambda: payload)

    env.setup_controller = env.controller = Controller()
    env.vm_ip = "127.0.0.1"
    env.server_port = 1
    general.requests = SimpleNamespace(post=command_transport)

    if args.operation == "setup":
        if not env._setup_task(task, False)[0]:
            raise RuntimeError("The original audio setup did not complete")
    else:
        print(score_environment(env, args.output))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("setup", "score"))
    for field in ("release_code", "task_files", "assets", "output"):
        parser.add_argument(field, type=Path)
    parser.add_argument("--task", choices=("084",), default="084")
    args = parser.parse_args()
    os.umask(0o077)
    actor = Actor()
    root = verify_inputs(args, "084")
    with desktop_lock(root):
        qualify(args, actor)


if __name__ == "__main__":
    main()
