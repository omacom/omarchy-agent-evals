#!/usr/bin/env python3
"""Run original KiCad project scoring on the isolated worker."""

import argparse
import os
from pathlib import Path
import sys

from actor import Actor
from control_inputs import desktop_lock, score_environment, task_environment, verify_inputs


def control(args, actor):
    args.output.mkdir(mode=0o700)
    env, task = task_environment(args, args.task)
    module = sys.modules[type(task).__module__]
    fixtures = args.assets / f"task_{args.task}"
    inputs = {module.SEED_ZIP_VM: fixtures / module.SEED_ZIP_NAME,
              module.REVIEW_NOTE_VM: fixtures / module.REVIEW_NOTE_NAME}
    unpack = (f"rm -rf {module.PROJECT_DIR_VM!r} && mkdir -p {module.PROJECT_DIR_VM!r} && "
              f"unzip -q {module.SEED_ZIP_VM!r} -d {module.PROJECT_DIR_VM!r}")
    install = module.KICAD_INSTALL_CMD if args.task == "107" else module._kicad_install_command("")
    compat = ["/usr/bin/env", "LD_LIBRARY_PATH=/opt/osworld-kicad-compat/usr/lib"] if args.task == "108" else []

    class Controller:
        client_password = ""

        def ensure_ready(self, use_proxy=False):
            if use_proxy:
                raise ValueError("Use the local KiCad workflow")
            actor.computer("windows", "--foreground", "--json")
            return True

        def execute(self, command, *, shell=False, timeout, check=False):
            if args.operation != "setup":
                raise ValueError("The KiCad scorer only reads the submitted archive")
            if shell and command == install:
                installed = actor.run([*compat, "/usr/bin/kicad-cli", "version"], text=True).stdout.strip()
                if (args.task == "107" and not installed.startswith("10.0.")) or (
                    args.task == "108" and installed != "10.0.6"
                ):
                    raise ValueError("The original workflow uses KiCad 10.0")
            elif args.task == "108" and shell and check and command == module.KICAD_CHECK_CMD:
                actor.run([*compat, "/usr/bin/bash", "-lc", command], timeout=timeout)
            elif not shell and command == ["bash", "-lc", unpack]:
                actor.run(["/usr/bin/bash", "-lc", unpack], timeout=timeout)
            else:
                raise ValueError("Use the original KiCad setup command")

        def download(self, files):
            if args.operation != "setup":
                raise ValueError("The KiCad scorer only reads the submitted archive")
            for file in files:
                destination = file["path"]
                source = Path(file["url"])
                if (args.task == "108" and destination == module.KICAD_BUNDLE_VM
                        and source == fixtures / module.KICAD_BUNDLE_NAME):
                    continue  # The verified Arch package supplies the same required KiCad version.
                if inputs.get(destination) != source:
                    raise ValueError("Stage only the pinned seed and review note")
                actor.run(["/usr/bin/dd", f"of={destination}", "status=none"], input=source.read_bytes())

        def launch(self, command):
            if args.operation != "setup" or command != ["kicad", module.PROJECT_FILE_VM]:
                raise ValueError("Open the original KiCad project")
            actor.launch(*compat, "/usr/bin/kicad", module.PROJECT_FILE_VM)

        def get_file(self, path):
            if path != module.OUTPUT_ZIP_VM:
                raise ValueError("Read the assigned KiCad project archive")
            return actor.read_file(path)

    env.setup_controller = env.controller = Controller()
    if args.operation == "setup":
        if not env._setup_task(task, False)[0]:
            raise RuntimeError("The original KiCad setup did not complete")
    else:
        print(score_environment(env, args.output))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("setup", "score"))
    for key in ("release_code", "task_files", "assets", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--task", choices=("107", "108"), required=True)
    args = parser.parse_args()
    os.umask(0o077)
    with desktop_lock(verify_inputs(args, args.task)):
        control(args, Actor())


if __name__ == "__main__":
    main()
