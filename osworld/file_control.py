#!/usr/bin/env python3
"""Run pinned file-management and workbook workflows on the isolated actor."""

import argparse
from pathlib import Path

from actor import Actor, HOME
from control_inputs import desktop_lock, score_environment, task_environment, verify_inputs


PDF_OUTPUTS = HOME / "Desktop/final_review"
VALUATION_Q4 = HOME / "Desktop/Valuation_Reporting_2024/2024_Q4"
VALUATION_OUTPUTS = {VALUATION_Q4 / name for name in ("BEL_Cal_vFinal.xlsx", "Market_Data_Yield_Curve_Dec24.xlsx")}
SETUP_COMMANDS = {"012": {"bash", "rm", "rmdir", "unzip"}, "040": {"unzip"}}


def qualify(args, actor):
    args.output.mkdir(mode=0o700)
    env, task = task_environment(args, args.task)
    fixtures = args.assets / f"task_{args.task}"
    commands = SETUP_COMMANDS[args.task]

    class Controller:
        def ensure_ready(self, use_proxy=False):
            if use_proxy:
                raise ValueError("The local desktop control requires no proxy")
            actor.computer("windows", "--foreground", "--json")
            return True

        def execute(self, command):
            if args.operation != "setup" or not command or command[0] not in commands:
                raise ValueError("Unsupported file setup command")
            actor.run([f"/usr/bin/{command[0]}", *command[1:]])

        def download(self, files):
            if args.operation != "setup":
                raise ValueError("The file scorer only reads the staged task state")
            for file in files:
                source = Path(file["url"])
                path = Path(file["path"])
                if source.parent != fixtures or not source.is_file() or not path.is_relative_to(HOME) or ".." in path.parts:
                    raise ValueError("Use the pinned file-task fixtures and actor's home directory")
                actor.run(["/usr/bin/mkdir", "-p", str(path.parent)])
                actor.run(["/usr/bin/tee", str(path)], input=source.read_bytes())

        def get_file(self, path):
            path = Path(path)
            if args.task == "040":
                allowed = path in VALUATION_OUTPUTS
            else:
                allowed = path.parent == PDF_OUTPUTS and path.suffix == ".pdf"
            if not allowed:
                raise ValueError("Read only the assigned task output")
            return actor.read_file(path)

    env.setup_controller = env.controller = Controller()
    if args.operation == "setup":
        if not env._setup_task(task, False)[0]:
            raise RuntimeError("The original file setup did not complete")
    else:
        print(score_environment(env, args.output))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("setup", "score"))
    parser.add_argument("release_code", type=Path)
    parser.add_argument("task_files", type=Path)
    parser.add_argument("assets", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--task", choices=SETUP_COMMANDS, required=True)
    args = parser.parse_args()
    actor = Actor()
    root = verify_inputs(args, args.task)
    with desktop_lock(root):
        qualify(args, actor)


if __name__ == "__main__":
    main()
