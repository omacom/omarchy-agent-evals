#!/usr/bin/env python3
"""Run pinned Shotcut and GIMP task controls through isolated file transport."""

import argparse
import json
import os
from pathlib import Path
import tempfile
import time

from actor import Actor, HOME
from control_inputs import desktop_lock, score_environment, task_environment, verify_inputs


DESKTOP = HOME / "Desktop"
INPUTS = {"042": ("raw_materials/A_roll.mp4", "raw_materials/BGM.mp3", "raw_materials/Logo.png"),
          "044": ("promo_video.mp4",), "051": ("materials.zip", "background.xcf"),
          "067": ("music.mp3", "music_init.mscz")}
OUTPUTS = {"042": {"HoK_Montage/HoK_Montage.mlt"}, "044": {"promo_video.mp4", "promo_video_v1.mp4", "promo_video.mlt"},
           "051": {"final.xcf"}, "067": {"music_done.mscz"}}
LAUNCHES = {"042": ["shotcut"], "044": ["shotcut"], "051": ["gimp", str(DESKTOP / "background.xcf")],
            "067": ["musescore", str(DESKTOP / "music_init.mscz")]}
UNPACK_GIMP = ["bash", "-c",
               f"unzip -o {DESKTOP}/materials.zip character1.png character2.jpeg character3.jpg reference.png "
               f"-d {DESKTOP} && rm -f {DESKTOP}/materials.zip"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("setup", "score"))
    parser.add_argument("release_code", type=Path)
    parser.add_argument("task_files", type=Path)
    parser.add_argument("assets", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--task", choices=INPUTS, default="044")
    args = parser.parse_args()
    actor = Actor()
    root = verify_inputs(args, args.task)
    with desktop_lock(root):
        qualify(args, actor)


def qualify(args, actor):
    args.output.mkdir(mode=0o700)
    temp = args.output / "tmp"
    temp.mkdir(mode=0o700)
    os.environ["TMPDIR"] = tempfile.tempdir = str(temp)
    env, task = task_environment(args, args.task)
    env.client_password = ""

    class Controller:
        def ensure_ready(self, use_proxy=False):
            if use_proxy:
                raise ValueError("This task requires no proxy")
            actor.computer("windows", "--foreground", "--json")
            return True

        def download(self, files):
            if args.operation != "setup":
                raise ValueError("The media scorer only reads the staged task state")
            folder = args.assets / f"task_{args.task}"
            inputs = INPUTS[args.task]
            expected = [{"url": str(folder / Path(name).name), "path": str(DESKTOP / name)} for name in inputs]
            if files != expected:
                raise ValueError("Use the media task's verified source files")
            for file in files:
                destination = Path(file["path"])
                actor.run(["/usr/bin/mkdir", "-p", str(destination.parent)])
                actor.run(["/usr/bin/tee", str(destination)], input=Path(file["url"]).read_bytes())

        def execute(self, command):
            if args.operation != "setup":
                raise ValueError("The media scorer only reads the staged task state")
            mkdir = {"042": DESKTOP / "raw_materials", "067": DESKTOP}.get(args.task)
            if mkdir is not None and command == ["mkdir", "-p", str(mkdir)]:
                actor.run(["/usr/bin/mkdir", *command[1:]])
            elif args.task == "051" and command == UNPACK_GIMP:
                actor.run(["/usr/bin/bash", *command[1:]])
            else:
                raise ValueError("Unsupported media task setup command")

        def launch(self, command):
            if args.operation != "setup" or command != LAUNCHES[args.task]:
                raise ValueError("Launch the release task's application")
            binary = "mscore" if args.task == "067" else command[0]
            actor.launch(f"/usr/bin/{binary}", *command[1:])

        def get_file(self, path):
            file = Path(path)
            if file not in {DESKTOP / name for name in OUTPUTS[args.task]}:
                raise ValueError("Read only the files requested by the original media scorer")
            return actor.read_file(path, ceiling=64 * 1024 * 1024)

        def _sleep_setup(self, seconds):
            time.sleep(seconds)

        def setup(self, config, use_proxy=False):
            if args.task != "067" or use_proxy or config != [
                {"type": "activate_window", "parameters": {"window_name": "MuseScore", "strict": False}},
                {"type": "sleep", "parameters": {"seconds": 2}},
            ]:
                raise ValueError("Use the pinned media evaluator's postconfig")
            windows = json.loads(actor.run(["/usr/bin/hyprctl", "clients", "-j"], text=True).stdout)
            matches = [window for window in windows if "musescore" in window["class"].lower()]
            if len(matches) == 1:
                actor.run(["/usr/bin/hyprctl", "dispatch", f'hl.dsp.focus({{window = "address:{matches[0]["address"]}"}})'])
            self._sleep_setup(2)
            return True

    env.setup_controller = env.controller = Controller()
    if args.operation == "setup":
        if not env._setup_task(task, False)[0]:
            raise RuntimeError("The original media setup did not complete")
    else:
        print(score_environment(env, args.output))


if __name__ == "__main__":
    main()
