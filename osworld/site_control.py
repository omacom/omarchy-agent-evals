#!/usr/bin/env python3
"""Calibrate the pinned BudgetWise task on a worker's isolated Chrome desktop."""

import argparse
import json
import os
from pathlib import Path

from actor import Actor, HOME
from control_inputs import generated_control, score_environment, task_environment, verified_path, verify_inputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("setup", "score", "reference"))
    parser.add_argument("release_code", type=Path)
    parser.add_argument("task_files", type=Path)
    parser.add_argument("assets", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--setup-dir", type=Path)
    parser.add_argument("--reference-state", type=Path)
    parser.add_argument("--reference-sha256")
    args = parser.parse_args()
    if args.operation == "score" and args.setup_dir is None:
        parser.error("Provide the protected setup directory for this browser")
    actor = Actor()
    root = verify_inputs(args, "020")
    assets = args.assets
    output = args.output
    output.mkdir(mode=0o700)
    os.environ["WEBSITE_HOST_SUFFIX"] = "localhost"
    env, task = task_environment(args, "020")

    from desktop_env.controllers.setup import SetupController
    from desktop_env.controllers.website import prepare_stateful_website_urls

    class Controller:
        vm_ip = "127.0.0.1"
        chromium_port = 9222
        _chrome_open_tabs_setup = SetupController._chrome_open_tabs_setup

        def __init__(self, cache_dir):
            self.cache_dir = cache_dir

        def ensure_ready(self, use_proxy=False):
            if use_proxy:
                raise ValueError("The BudgetWise control uses its local website")
            actor.computer("windows", "--foreground", "--json")
            return True

        def download(self, files):
            image = HOME / "Desktop/bill.jpg"
            expected = assets / "task_020/bill.jpg"
            if len(files) != 1 or (Path(files[0]["url"]), Path(files[0]["path"])) != (expected, image):
                raise ValueError("Use the pinned BudgetWise bill fixture")
            actor.run(["/usr/bin/mkdir", "-p", str(image.parent)])
            actor.run(["/usr/bin/tee", str(image)], input=expected.read_bytes())

        def launch(self, command, shell=False):
            if shell:
                raise ValueError("Use a direct application command")
            if command == ["google-chrome", "--remote-debugging-port=1337"]:
                actor.launch("/usr/bin/google-chrome-stable", "--remote-debugging-port=1337",
                             f"--user-data-dir={HOME}/.osworld-budgetwise-chrome", "--no-first-run")
            elif command == ["socat", "tcp-listen:9222,fork", "tcp:localhost:1337"]:
                actor.launch("/usr/bin/socat", "tcp-listen:9222,bind=127.0.0.1,fork", "tcp:localhost:1337")
            elif command == ["eog", str(HOME / "Desktop/bill.jpg")]:
                actor.launch("/usr/bin/eog", command[1])
            else:
                raise ValueError("Unsupported BudgetWise desktop launch")

    env.setup_controller = Controller(env.cache_dir)

    if args.operation == "setup":
        if not env._setup_task(task, False)[0]:
            raise RuntimeError("The pinned BudgetWise setup did not complete")
        return
    if args.operation == "reference":
        data = (generated_control(root, args.reference_state, args.reference_sha256) if args.reference_state
                else (assets / "task_020/task020_gt.json").read_bytes())
        state = json.loads(data)
        prepare_stateful_website_urls("budgetwise", state, cache_dir=env.cache_dir)
    else:
        # Obtain the state for the browser that was actually initialized by setup.
        env.cache_dir = str(verified_path(root, args.setup_dir / task["id"]))
    print(score_environment(env, output))


if __name__ == "__main__":
    main()
