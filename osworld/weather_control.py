"""Probe the original pinned GIMP and Impress workflow on a worker."""

import argparse
import json
import os
from pathlib import Path
import re
import sys
import time
from types import SimpleNamespace

from actor import Actor, HOME
from control_inputs import desktop_lock, score_environment, task_environment, verified_path, verify_inputs
from judge_queue import subscription_judge
from office_control import SAVE_WITH_PYAUTOGUI


DESKTOP = HOME / "Desktop"
DECK = DESKTOP / "weather_of_hongkong.pptx"
INPUTS = {"city.zip": "city.zip", "filter.zip": "filter.zip", DECK.name: "weather_hongkong.pptx"}
COMPOSITE = r"/home/user/Desktop/hk_(?:rainy|snowy)_pic[0-9]+[& _-]*filter[0-9]+\.png"


def run(args, actor, root):
    args.output.mkdir(mode=0o700)
    env, task = task_environment(args, "003")
    from desktop_env.controllers.setup import SetupController
    from desktop_env.evaluators.getters import general

    class Controller:
        setup = SetupController.setup
        _sleep_setup = SetupController._sleep_setup

        def ensure_ready(self, use_proxy=False):
            if use_proxy:
                raise ValueError("Use the pinned local media inputs")
            actor.computer("windows", "--foreground", "--json")
            return True

        def download(self, files):
            actor.run(["/usr/bin/mkdir", "-p", str(DESKTOP)])
            for entry in files:
                path = Path(entry["path"])
                if path.parent != DESKTOP or path.name not in INPUTS:
                    raise ValueError("Use the assigned Desktop input")
                source = args.assets / "task_003" / INPUTS[path.name]
                if Path(entry["url"]) != source:
                    raise ValueError("Use only the pinned media input")
                actor.run(["/usr/bin/tee", str(path)], input=source.read_bytes())

        def launch(self, command):
            if command == ["gimp"]:
                actor.launch("/usr/bin/gimp")
            elif command == ["libreoffice", "--impress", str(DECK)]:
                actor.launch("/usr/bin/libreoffice", *command[1:])
            else:
                raise ValueError("Launch the assigned image editor or deck")

        def _activate_window_setup(self, window_name, strict=False):
            if window_name != f"{DECK.name} - LibreOffice Impress":
                raise ValueError("Use the assigned Impress window")
            clients = json.loads(actor.run(["/usr/bin/hyprctl", "clients", "-j"], text=True).stdout)
            titles = {window_name, f"{DECK.name} — LibreOffice Impress"}
            self.window, = [window for window in clients if window["class"] == "libreoffice-impress" and window["title"] in titles]
            address = self.window["address"]
            actor.run(["/usr/bin/hyprctl", "dispatch", f'hl.dsp.focus({{window = "address:{address}"}})'])

        def _execute_setup(self, command):
            if (not isinstance(command, list) or len(command) != 3 or command[:2] != ["python", "-c"]
                    or not SAVE_WITH_PYAUTOGUI.fullmatch(command[2])):
                raise ValueError("Use the original save shortcut")
            active = json.loads(actor.run(["/usr/bin/hyprctl", "activewindow", "-j"], text=True).stdout)
            if any(active.get(key) != self.window[key] for key in ("address", "pid", "class", "title")):
                raise ValueError("The assigned Impress window is no longer focused")
            actor.computer("key", "--foreground", "--window", active["address"], "ctrl+s")
            time.sleep(0.5)

        def get_file(self, path):
            if Path(path) != DECK and not re.fullmatch(COMPOSITE, path):
                raise ValueError("Read only the assigned deck and composite images")
            return actor.read_file(path)

    allowed = {f"ls /home/user/Desktop/hk_{weather}_pic*filter*.png 2>/dev/null || echo NONE"
               for weather in ("rainy", "snowy")}

    def execute(url, json):
        command = json.get("command")
        if (url != "http://127.0.0.1:1/execute" or json.get("shell") is not False
                or not isinstance(command, list) or len(command) != 3 or command[:2] != ["bash", "-c"]
                or not isinstance(command[2], str)
                or (command[2] not in allowed
                    and not re.fullmatch(rf"test -f '(?:{re.escape(str(DECK))}|{COMPOSITE})' && echo EXISTS \|\| echo MISSING", command[2]))):
            raise ValueError("Use only the original file presence checks")
        result = actor.run(["/usr/bin/bash", *command[1:]], text=True)
        body = {"status": "success", "returncode": result.returncode, "output": result.stdout, "error": result.stderr}
        return SimpleNamespace(status_code=200, json=lambda: body)

    env.controller = env.setup_controller = Controller()
    env.vm_ip = "127.0.0.1"
    env.server_port = 1
    general.requests = SimpleNamespace(post=execute)

    if args.operation == "setup":
        if not env._setup_task(task, False)[0]:
            raise RuntimeError("The original weather workflow setup did not complete")
    else:
        directory = verified_path(root, args.judge_dir)
        directory.mkdir(mode=0o700)
        sys.modules[type(task).__module__].generate_text = subscription_judge(
            root, directory, expected_options={"max_tokens": 5, "temperature": 0.0}, image_count=2)
        print(score_environment(env, args.output))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("setup", "score"))
    for field in ("release_code", "task_files", "assets", "output"):
        parser.add_argument(field, type=Path)
    parser.add_argument("--judge-dir", type=Path)
    args = parser.parse_args()
    if args.operation == "score" and args.judge_dir is None:
        parser.error("Provide a fresh protected --judge-dir")
    os.umask(0o077)
    actor = Actor()
    root = verify_inputs(args, "003")
    with desktop_lock(root):
        run(args, actor, root)


if __name__ == "__main__":
    main()
