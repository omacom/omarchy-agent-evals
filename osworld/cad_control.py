#!/usr/bin/env python3
"""Transport the pinned FreeCAD tasks between the actor and their original evaluator."""

import argparse
import os
from pathlib import Path
import sys
from types import SimpleNamespace

from actor import Actor
from control_inputs import desktop_lock, score_environment, task_environment, verify_inputs


def control(args, actor):
    args.output.mkdir(mode=0o700)
    env, task = task_environment(args, args.task)
    module = sys.modules[type(task).__module__]
    from requests import Response

    expected = {destination: args.assets / f"task_{args.task}" / name
                for name, destination in module.AGENT_ASSET_FILES.items()}
    install_probe = ("set -eu; if ! which freecad >/dev/null 2>&1; then "
                     f"{module._SUDO} apt-get update -qq; "
                     f"{module._SUDO} apt-get install -y --no-install-recommends freecad; fi")
    clean_paths = (f"mkdir -p {module.DESKTOP_DIR} {module.OUTPUT_DIR}; rm -f {module.OUTPUT_STEP} "
                   f"{module.OUTPUT_FCSTD}; rm -rf {module.EVAL_DIR_VM}")

    class Controller:
        http_server = "http://127.0.0.1:1"

        def ensure_ready(self, use_proxy=False):
            if use_proxy:
                raise ValueError("Use the local FreeCAD workflow")
            actor.computer("windows", "--foreground", "--json")
            return True

        def execute(self, command, *, shell, timeout):
            if args.operation != "setup" or not shell:
                raise ValueError("Use the original FreeCAD setup command")
            if command == install_probe:
                actor.run(["/usr/bin/test", "-x", "/usr/bin/freecad"])
            elif command == "pkill -f freecad 2>/dev/null || true":
                probe = actor.run(["/usr/bin/pgrep", "-u", str(actor.uid), "-xi", "freecad"], check=False)
                if probe.returncode != 1:
                    raise ValueError("Start with a fresh desktop without a running FreeCAD process")
            elif command == clean_paths:
                actor.run(["/usr/bin/bash", "-c", command], timeout=timeout)
            else:
                raise ValueError("Use the original FreeCAD setup command")

        def download(self, files):
            if args.operation != "setup":
                raise ValueError("The CAD scorer only reads the submitted STEP file")
            for file in files:
                destination = file["path"]
                source = Path(file["url"])
                if expected.get(destination) != source:
                    raise ValueError("Stage only the pinned drawings and design notes")
                actor.run(["/usr/bin/dd", f"of={destination}", "status=none"], input=source.read_bytes())

        def launch(self, command):
            if args.operation != "setup":
                raise ValueError("The CAD scorer runs only the original extraction process")
            if command == ["freecad"]:
                actor.launch("/usr/bin/freecad")
            elif len(command) == 2 and command[0] == "xdg-open" and command[1] in expected:
                actor.launch("/usr/bin/xdg-open", command[1])
            else:
                raise ValueError("Open only the pinned drawings and FreeCAD")

    env.setup_controller = env.controller = Controller()
    if args.operation == "setup":
        if not env._setup_task(task, False)[0]:
            raise RuntimeError("The original FreeCAD setup did not complete")
        return

    # The Arch FreeCAD module initializes the main namespace on first import.
    # Load it before the unchanged release extractor imports its own globals.
    startup = args.output / "python-startup"
    startup.mkdir(mode=0o700)
    (startup / "sitecustomize.py").write_text("import FreeCAD\n")
    os.environ[f"TASK_{args.task}_FREECAD_LIB"] = f"{startup}:/usr/lib/freecad/lib"

    def post(url, *, json=None, data=None, stream=False, timeout):
        from json import dumps

        response = Response()
        response.status_code = 200
        if url == f"{Controller.http_server}/execute" and json is not None:
            command = json.get("command")
            if (not isinstance(command, list) or len(command) != 3 or command[:2] != ["python3", "-c"]
                    or json.get("shell") is not False or json.get("timeout") != 20 or timeout != 40):
                raise ValueError("Use the original STEP precheck")
            result = actor.run(["/usr/bin/python3", "-I", "-c", command[2]], text=True, timeout=20)
            response._content = dumps({"returncode": result.returncode, "output": result.stdout}).encode()
        elif url == f"{Controller.http_server}/file" and data == {"file_path": module.OUTPUT_STEP} and stream:
            response._content = actor.read_file(module.OUTPUT_STEP, ceiling=module.MAX_STEP_BYTES)
            if response._content is None:
                response.status_code, response._content = 404, b""
        else:
            raise ValueError("Read only the assigned STEP submission")
        response._content_consumed = True
        return response

    module.requests = SimpleNamespace(post=post)
    print(score_environment(env, args.output))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("setup", "score"))
    parser.add_argument("release_code", type=Path)
    parser.add_argument("task_files", type=Path)
    parser.add_argument("assets", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--task", choices=("103", "104"), required=True)
    args = parser.parse_args()
    os.umask(0o077)
    root = verify_inputs(args, args.task)
    with desktop_lock(root):
        control(args, Actor())


if __name__ == "__main__":
    main()
