"""Calibrate the pinned Task 025 PDF scorer and its original integrity check."""

import argparse
from hashlib import sha256
from itertools import count
import json
import os
from pathlib import Path
import sys
import time
from types import SimpleNamespace

from actor import Actor, HOME
from control_inputs import desktop_lock, score_environment, task_environment, verified_path, verify_inputs


def subscription_judge(directory):
    sequence = count(1)

    def judge(prompt, image_paths=None, options=None, *, system=None, default_model):
        if image_paths or options != {"max_tokens": 1500, "temperature": 0.0} or default_model != "gpt-5.2":
            raise ValueError("Use the declared text-only GPT-5.2 judge")
        index = next(sequence)
        request = directory / f"{index}.json"
        temp = directory / f"{index}.tmp"
        temp.write_text(json.dumps({"model": default_model, "system": system, "prompt": prompt, "options": options}))
        temp.rename(request)
        reply = directory / f"{index}.answer"
        deadline = time.monotonic() + 3600
        while time.monotonic() < deadline:
            if reply.exists():
                response = verified_path(directory, reply)
                if not response.is_file() or not 0 < response.stat().st_size <= 1024 * 1024:
                    raise ValueError("Provide a regular judge reply of at most 1 MiB")
                return response.read_text()
            time.sleep(0.2)
        raise TimeoutError("The protected subscription judge did not return a response")

    return judge


def qualify(args, actor, root):
    args.output.mkdir(mode=0o700)
    env, task = task_environment(args, "025")
    from desktop_env.evaluators.getters import general
    from desktop_env.safety import files

    desktop = HOME / "Desktop"
    fixtures = args.assets / "task_025"
    all_paths = {desktop / file for file in task.setup_filenames.values()}
    readonly_keys = ("i94", "i20", "form_1042s_2025", "form_w2_2025", "personal_information_2025")
    readonly_paths = {desktop / task.setup_filenames[key] for key in readonly_keys}

    class Controller:
        def ensure_ready(self, use_proxy=False):
            if use_proxy:
                raise ValueError("The PDF task uses local references")
            actor.computer("windows", "--foreground", "--json")
            return True

        def download(self, inputs):
            actor.run(["/usr/bin/mkdir", "-p", str(desktop)])
            for entry in inputs:
                source, destination = Path(entry["url"]), Path(entry["path"])
                if source != fixtures / destination.name or destination not in all_paths:
                    raise ValueError("Use the pinned PDF inputs at the assigned locations")
                actor.run(["/usr/bin/tee", str(destination)], input=source.read_bytes())

        def get_file(self, path):
            if Path(path) not in all_paths - readonly_paths:
                raise ValueError("Read only the forms requested by the official evaluator")
            return actor.read_file(path)

    def integrity_transport(url, json):
        checks = {
            f"if [ ! -e '{path}' ]; then echo 'MISSING'; else sha256sum '{path}' 2>/dev/null || echo 'ERROR'; fi"
            for path in readonly_paths
        }
        command = json.get("command")
        if (url != "http://127.0.0.1:1/execute" or json.get("shell") is not False or json.get("timeout") != 10
                or not isinstance(command, list) or len(command) != 3 or command[:2] != ["bash", "-c"]
                or command[2] not in checks):
            raise ValueError("The only VM command is the original read-only document check")
        checked = actor.run(["/usr/bin/bash", *command[1:]], text=True, timeout=10)
        payload = {"status": "success", "returncode": checked.returncode, "output": checked.stdout, "error": checked.stderr}
        return SimpleNamespace(status_code=200, json=lambda: payload)

    env.setup_controller = env.controller = Controller()
    env.vm_ip = "127.0.0.1"
    env.server_port = 1
    general.requests = SimpleNamespace(post=integrity_transport)

    if args.operation == "setup":
        files.FILES_BASELINE_DIR = str(args.output)
        if not env._setup_task(task, False)[0]:
            raise RuntimeError("The original PDF setup did not complete")
    else:
        baseline_dir = verified_path(root, args.setup_dir)
        baseline = json.loads((baseline_dir / "document_baseline_025.json").read_bytes())
        expected = {path.name: sha256((fixtures / path.name).read_bytes()).hexdigest() for path in readonly_paths}
        if baseline != expected:
            raise ValueError("Provide the protected original integrity baseline")
        files.FILES_BASELINE_DIR = str(baseline_dir)
        directory = verified_path(root, args.judge_dir)
        directory.mkdir(mode=0o700)
        sys.modules[type(task).__module__].generate_text = subscription_judge(directory)
        print(score_environment(env, args.output))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("setup", "score"))
    for field in ("release_code", "task_files", "assets", "output"):
        parser.add_argument(field, type=Path)
    parser.add_argument("--setup-dir", type=Path)
    parser.add_argument("--judge-dir", type=Path)
    args = parser.parse_args()
    if args.operation == "score" and (args.setup_dir is None or args.judge_dir is None):
        parser.error("Provide the protected --setup-dir and a fresh --judge-dir")
    os.umask(0o077)
    actor = Actor()
    root = verify_inputs(args, "025")
    with desktop_lock(root):
        qualify(args, actor, root)


if __name__ == "__main__":
    main()
