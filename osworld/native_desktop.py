#!/usr/bin/env python3
"""Expose one MCP tool over worker SSH. All desktop processes run as the actor."""

import argparse
from base64 import b64encode
import contextlib
import io
import json
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess
import sys
import time

from actor import Actor, OMARCHY
from control_inputs import desktop_lock, private_root, verified_path
from track import MAX_SECONDS, MAX_STEPS


OBSERVATIONS = {"windows", "controls", "read", "screenshot", "watch"}
ACTIONS = {"press", "type", "key", "click", "click-at", "move", "scroll", "drag"}
TOOL = {
    "name": "desktop",
    "description": "Run one command of the form omarchy agent computer VERB on the trial desktop. "
                   "Use windows first, or help for the available verbs. Quote arguments as in bash.",
    "inputSchema": {
        "type": "object",
        "properties": {"command": {"type": "string", "maxLength": 4096}},
        "required": ["command"], "additionalProperties": False,
    },
}


class TrialTerminated(SystemExit):
    pass


def stop_session(signum, _frame):
    raise TrialTerminated(128 + signum)


class Desktop:
    def __init__(self, actor, log, seconds, steps, parser, usage_error):
        self.actor = actor
        self.log = log
        self.deadline = time.monotonic() + seconds
        self.steps = steps
        self.calls = 0
        self.last_observed = None
        self.parser = parser
        self.usage_error = usage_error

    def record(self, **fields):
        self.log.write(json.dumps(fields) + "\n")
        self.log.flush()

    def command(self, command):
        words = shlex.split(command, comments=False, posix=True)
        if words in (["help"], ["omarchy", "agent", "computer", "--help"], ["omarchy", "agent", "computer", "help"]):
            verbs = ", ".join(sorted(OBSERVATIONS | ACTIONS))
            return {"content": [{"type": "text", "text": f"Use omarchy agent computer VERB. Available: {verbs}."}],
                    "isError": False}, False
        if words[:3] != ["omarchy", "agent", "computer"] or len(words) < 4:
            raise ValueError("Use one omarchy agent computer command per call")
        verb, *args = words[3:]
        if verb not in OBSERVATIONS | ACTIONS:
            raise ValueError("Use windows, controls, read, screenshot, watch or an input verb")
        try:
            parser = self.parser(verb)
            parser.allow_abbrev = False
            with contextlib.redirect_stdout(io.StringIO()) as help_text:
                parsed = parser.parse_args(args)
        except TrialTerminated:
            raise
        except SystemExit as error:
            return {"content": [{"type": "text", "text": help_text.getvalue()}], "isError": bool(error.code)}, False
        except self.usage_error as error:
            raise ValueError(str(error)) from None
        if getattr(parsed, "out", None) is not None:
            raise ValueError("Use the default path for visual observations")
        if getattr(parsed, "confirm", False):
            raise ValueError("Run the action without waiting for a person in this trial")
        received = time.monotonic()

        latency = None
        if verb in ACTIONS and self.last_observed is not None:
            latency = received - self.last_observed
            self.last_observed = None
        deadline = min(5 if verb == "watch" else 25, self.deadline - received)
        command = [str(OMARCHY / "bin/omarchy-agent-computer"), verb, "--foreground", "--json", *args]
        try:
            result = self.actor.run(command, text=True, check=False, timeout=deadline)
            output, status = result.stdout + result.stderr, result.returncode
        except subprocess.TimeoutExpired as error:
            output, status = (error.stdout or b"").decode(errors="replace"), 124
        success = status == 0 or bool(verb == "watch" and status == 124 and output.strip())
        content = [{"type": "text", "text": output[:24_000] or "(no output)"}]
        if verb == "screenshot" and success:
            path = Path(json.loads(output)["path"])
            if path.parent != self.actor.runtime / "omarchy-computer" or not re.fullmatch(
                r"screenshot-[\d-]+\.(png|jpg)", path.name
            ):
                raise ValueError("The tool did not return a worker screenshot")
            data = self.actor.read_file(path, ceiling=10 * 1024 * 1024)
            if not data or not data.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
                raise ValueError("The tool did not return a usable image")
            content.append({"type": "image", "data": b64encode(data).decode(),
                            "mimeType": "image/png" if path.suffix == ".png" else "image/jpeg"})
        self.record(event="tool", verb=verb, received=received, exit_status=status,
                    see_to_act_seconds=latency)
        return {"content": content, "isError": not success}, bool(success and verb in OBSERVATIONS)


def serve(desktop):
    while line := sys.stdin.buffer.readline(65_537):
        if len(line) > 65_536:
            raise ValueError("Invalid MCP frame size")
        message = json.loads(line)
        if "id" not in message:
            continue
        response = {"jsonrpc": "2.0", "id": message["id"]}
        method = message.get("method")
        observation = False
        if method == "initialize":
            response["result"] = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}},
                                  "serverInfo": {"name": "omarchy-osworld-worker", "version": "1"}}
        elif method == "ping":
            response["result"] = {}
        elif method == "tools/list":
            response["result"] = {"tools": [TOOL]}
            desktop.record(event="tools_list")
        elif method == "tools/call":
            params = message.get("params", {})
            desktop.calls += 1
            try:
                if time.monotonic() >= desktop.deadline or desktop.calls > desktop.steps:
                    raise ValueError("The trial budget is spent. Give your final answer")
                arguments = params.get("arguments") if isinstance(params, dict) else None
                if not isinstance(arguments, dict):
                    raise ValueError("Expected one desktop command")
                command = arguments.get("command")
                if (params.get("name") != "desktop" or set(arguments) != {"command"}
                        or not isinstance(command, str) or not 0 < len(command) <= 4096):
                    raise ValueError("Expected one desktop command")
                response["result"], observation = desktop.command(command)
            except ValueError as error:
                desktop.record(event="rejected")
                response["result"] = {"content": [{"type": "text", "text": str(error)}],
                                      "isError": True}
            except (OSError, KeyError, TypeError):
                desktop.record(event="error")
                response["result"] = {"content": [{"type": "text", "text": "The desktop rejected this call"}],
                                      "isError": True}
        else:
            response["error"] = {"code": -32601, "message": "Unknown MCP method"}
        print(json.dumps(response), flush=True)
        if observation:
            desktop.last_observed = time.monotonic()
            desktop.record(event="observation", sent=desktop.last_observed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("--seconds", type=int, default=MAX_SECONDS)
    parser.add_argument("--steps", type=int, default=MAX_STEPS)
    args = parser.parse_args()
    if not 0 < args.seconds <= MAX_SECONDS or not 0 < args.steps <= MAX_STEPS:
        parser.error("The supplied tool budget exceeds the protocol")
    os.umask(0o077)
    actor = Actor()
    sys.path.insert(0, str(OMARCHY / "default/computer"))
    from omarchy_computer.cli import _parser
    from omarchy_computer.errors import Usage

    root = private_root()
    with desktop_lock(root), verified_path(root, args.log).open("x") as log:
        desktop = Desktop(actor, log, args.seconds, args.steps, _parser, Usage)
        try:
            # The trial timeout sends SIGTERM. Keep the final telemetry for scoring.
            signal.signal(signal.SIGTERM, stop_session)
            serve(desktop)
        finally:
            desktop.record(event="finish", received=time.monotonic(), calls=desktop.calls)


if __name__ == "__main__":
    main()
