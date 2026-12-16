#!/usr/bin/env python3
"""Calibrate pinned local website workflows on an isolated desktop."""

import argparse
import json
import logging
import os
from pathlib import Path
import sys
import tempfile
import time
from urllib.request import urlopen

from actor import Actor, HOME
from control_inputs import (desktop_lock, document_integrity, generated_control, score_environment, task_environment,
                            verified_path, verify_inputs)


SITE_INPUTS = {
    "013": ("prize-items_fig.pdf", "prize-items.pdf"),
    "020": ("bill.jpg", "bill.jpg"),
    "038": None,
    "043": ("meetings.doc", "meetings.doc"),
    "073": None,
    "101": ("answers.xlsx", "answers.xlsx"),
}
CALC_SAVE = ["python", "-c", "import pyautogui, time; pyautogui.hotkey('ctrl', 's'); time.sleep(1); pyautogui.press('enter')"]
GLB_URL = "http://glbviewer.localhost/osworld-fixtures/model.glb"
logger = logging.getLogger(__name__)


def localize_viewer_state(args, task):
    fixtures = args.assets / "task_101"
    model = (fixtures / "model.glb").read_bytes()
    with urlopen(GLB_URL, timeout=10) as response:
        if response.read(len(model) + 1) != model:
            raise ValueError("Serve the verified Task 101 model at the local fixture URL")
    state = json.loads((fixtures / "state.json").read_bytes())
    state["data"]["glb_urls"] = [GLB_URL]
    state_path = args.output / "state-local.json"
    state_path.write_text(json.dumps(state))
    # Preserve the task's original setup while supplying a worker-local copy of its model.
    sys.modules[type(task).__module__].STATE_URL = str(state_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("setup", "score", "reference"))
    parser.add_argument("release_code", type=Path)
    parser.add_argument("task_files", type=Path)
    parser.add_argument("assets", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--task", choices=SITE_INPUTS, default="020")
    parser.add_argument("--setup-dir", type=Path)
    parser.add_argument("--reference-state", type=Path)
    parser.add_argument("--reference-sha256")
    parser.add_argument("--browser-seed", type=Path)
    args = parser.parse_args()
    if args.operation == "score" and args.setup_dir is None:
        parser.error("Provide the protected setup directory for this browser")
    if args.operation == "reference" and args.task != "020":
        parser.error("Use the active browser session for this workflow's controls")
    if args.browser_seed is not None and args.operation != "setup":
        parser.error("Record the native browser's start tabs only during setup")
    actor = Actor()
    root = verify_inputs(args, args.task)
    with desktop_lock(root):
        qualify(args, actor, root)


def qualify(args, actor, root):
    assets = args.assets
    output = args.output
    output.mkdir(mode=0o700)
    if args.task == "013":
        # The original evaluator builds temporary reference files.
        temp = output / "tmp"
        temp.mkdir(mode=0o700)
        os.environ["TMPDIR"] = tempfile.tempdir = str(temp)
    os.environ["WEBSITE_HOST_SUFFIX"] = "localhost"
    env, task = task_environment(args, args.task)
    fixture, filename = SITE_INPUTS[args.task] or (None, None)
    document = HOME / "Desktop" / filename if filename else None

    from desktop_env.controllers.setup import SetupController
    from desktop_env.controllers.website import prepare_stateful_website_urls

    class Controller:
        vm_ip = "127.0.0.1"
        chromium_port = 9222
        _sleep_setup = SetupController._sleep_setup
        setup = SetupController.setup

        def __init__(self, cache_dir):
            self.cache_dir = cache_dir

        def _chrome_open_tabs_setup(self, urls_to_open):
            SetupController._chrome_open_tabs_setup(self, urls_to_open)
            if args.browser_seed is not None:
                with verified_path(root, args.browser_seed).open("x") as stream:
                    json.dump(urls_to_open, stream)

        def ensure_ready(self, use_proxy=False):
            if use_proxy:
                raise ValueError("The website control uses a local site")
            actor.computer("windows", "--foreground", "--json")
            return True

        def download(self, files):
            if args.operation != "setup" or fixture is None:
                raise ValueError("This workflow has no desktop file fixture")
            expected = assets / f"task_{args.task}" / fixture
            if len(files) != 1 or (Path(files[0]["url"]), Path(files[0]["path"])) != (expected, document):
                raise ValueError("Use the pinned website workflow's file fixture")
            actor.run(["/usr/bin/mkdir", "-p", str(document.parent)])
            actor.run(["/usr/bin/tee", str(document)], input=expected.read_bytes())

        def launch(self, command, shell=False):
            if args.operation != "setup" or shell:
                raise ValueError("Use a direct application command")
            if command == ["google-chrome", "--remote-debugging-port=1337"]:
                actor.launch("/usr/bin/google-chrome-stable", "--remote-debugging-port=1337",
                             f"--user-data-dir={HOME}/.osworld-{args.task}-chrome", "--no-first-run")
            elif command == ["socat", "tcp-listen:9222,fork", "tcp:localhost:1337"]:
                actor.launch("/usr/bin/socat", "tcp-listen:9222,bind=127.0.0.1,fork", "tcp:localhost:1337")
            elif args.task == "020" and command == ["eog", str(document)]:
                actor.launch("/usr/bin/eog", command[1])
            elif (args.task == "101" and command == ["libreoffice", "--calc", str(document)]) or (
                args.task == "043" and command == ["libreoffice", "--writer", str(document)]
            ):
                actor.launch("/usr/bin/libreoffice", *command[1:])
            else:
                raise ValueError("Unsupported website workflow launch")

        def _open_setup(self, path):
            if args.operation != "setup" or args.task != "013" or Path(path) != document:
                raise ValueError("Open the assigned FormCraft PDF")
            actor.launch("/usr/bin/evince", path)

        def _activate_window_setup(self, window_name, strict=False):
            clients = json.loads(actor.run(["/usr/bin/hyprctl", "clients", "-j"], text=True).stdout)
            chrome = args.task == "013" and window_name == "Google Chrome" and not strict
            if chrome:
                matches = [window for window in clients if window["class"] == "google-chrome"
                           and window["title"].endswith(" - Google Chrome")]
            elif args.task == "101" and window_name == filename and not strict:
                titles = {filename, f"{filename} — LibreOffice Calc", f"{filename} - LibreOffice Calc"}
                matches = [window for window in clients if window["class"] == "libreoffice-calc" and window["title"] in titles]
            else:
                raise ValueError("Focus the assigned website workflow window")
            if chrome and args.operation == "score" and len(matches) != 1:
                logger.warning("The original Chrome postconfig did not find one browser window")
                return
            self.window, = matches
            address = self.window["address"]
            actor.run(["/usr/bin/hyprctl", "dispatch", f'hl.dsp.focus({{window = "address:{address}"}})'])
            active = json.loads(actor.run(["/usr/bin/hyprctl", "activewindow", "-j"], text=True).stdout)
            if active.get("address") != address:
                if chrome and args.operation == "score":
                    logger.warning("The original Chrome postconfig could not focus the browser")
                    return
                raise RuntimeError("The assigned website workflow window failed to acquire focus")

        def _execute_setup(self, command):
            if args.task != "101" or command != CALC_SAVE:
                raise ValueError("Use the pinned Calc postconfig")
            active = json.loads(actor.run(["/usr/bin/hyprctl", "activewindow", "-j"], text=True).stdout)
            if active["address"] != self.window["address"] or active["pid"] != self.window["pid"]:
                raise ValueError("The assigned Calc worksheet lost focus")
            actor.computer("key", "--foreground", "--window", active["address"], "ctrl+s")
            time.sleep(1)
            active = json.loads(actor.run(["/usr/bin/hyprctl", "activewindow", "-j"], text=True).stdout)
            if active["pid"] != self.window["pid"]:
                raise ValueError("The assigned Calc worksheet lost focus after saving")
            actor.computer("key", "--foreground", "--window", active["address"], "Return")

        def get_file(self, path):
            if args.task not in {"043", "101"} or Path(path) != document:
                raise ValueError("Read only the assigned Office file")
            return actor.read_file(path)

    env.setup_controller = env.controller = Controller(env.cache_dir)
    if args.task == "043":
        baseline = verified_path(root, args.setup_dir) if args.setup_dir else args.output
        document_integrity(env, actor, {document}, assets / "task_043", baseline, scoring=args.operation == "score")

    if args.operation == "setup":
        if args.task == "101":
            localize_viewer_state(args, task)
        if not env._setup_task(task, False)[0]:
            raise RuntimeError("The pinned website setup did not complete")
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
