#!/usr/bin/env python3
"""Run pinned Shotcut and GIMP task controls through isolated file transport."""

import argparse
import os
from pathlib import Path
import tempfile

from actor import Actor, HOME
from control_inputs import desktop_lock, score_environment, task_environment, verify_inputs


DESKTOP = HOME / "Desktop"
INPUTS = {"044": ("promo_video.mp4",), "051": ("materials.zip", "background.xcf")}
OUTPUTS = {"044": {"promo_video.mp4", "promo_video_v1.mp4", "promo_video.mlt"}, "051": {"final.xcf"}}
LAUNCHES = {"044": ["shotcut"], "051": ["gimp", str(DESKTOP / "background.xcf")]}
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
            folder = args.assets / f"task_{args.task}"
            inputs = INPUTS[args.task]
            expected = [{"url": str(folder / name), "path": str(DESKTOP / name)} for name in inputs]
            if files != expected:
                raise ValueError("Use the media task's verified source files")
            actor.run(["/usr/bin/mkdir", "-p", str(DESKTOP)])
            for name in inputs:
                actor.run(["/usr/bin/tee", str(DESKTOP / name)], input=(folder / name).read_bytes())

        def execute(self, command):
            if args.task != "051" or command != UNPACK_GIMP:
                raise ValueError("Unsupported media task setup command")
            actor.run(["/usr/bin/bash", *command[1:]])

        def launch(self, command):
            if command != LAUNCHES[args.task]:
                raise ValueError("Launch the release task's application")
            actor.launch(f"/usr/bin/{command[0]}", *command[1:])

        def get_file(self, path):
            file = Path(path)
            if file.parent != DESKTOP or file.name not in OUTPUTS[args.task]:
                raise ValueError("Read only the files requested by the original media scorer")
            return actor.read_file(path, ceiling=64 * 1024 * 1024)

    env.setup_controller = env.controller = Controller()
    if args.operation == "setup":
        if not env._setup_task(task, False)[0]:
            raise RuntimeError("The original media setup did not complete")
    else:
        print(score_environment(env, args.output))


if __name__ == "__main__":
    main()
