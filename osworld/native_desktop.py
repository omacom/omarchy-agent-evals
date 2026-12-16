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
from urllib.parse import urlsplit

from actor import Actor, OMARCHY
from control_inputs import desktop_lock, private_root, verified_path
from quiesce import quiesce
from track import MAX_SECONDS, MAX_STEPS


OBSERVATIONS = {"windows", "controls", "read", "screenshot", "watch"}
ACTIONS = {"press", "type", "key", "click", "click-at", "move", "scroll", "drag"}
BROWSER_OBSERVATIONS = {"controls", "read", "screenshot", "tabs"}
BROWSER_ACTIONS = {"open", "press", "download", "type", "key", "scroll", "back", "forward", "reload", "tab",
                   "close", "dialog"}
BROWSER_ACTIONS_WITH_OBSERVATION = BROWSER_ACTIONS - {"close", "dialog", "download"}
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
    def __init__(self, actor, log, seconds, steps, parser, usage_error, browser_parser=None, browser_hosts=(),
                 start=None, state_boundary=None):
        self.actor = actor
        self.log = log
        self.deadline = (time.monotonic() if start is None else start) + seconds
        self.steps = steps
        self.calls = 0
        self.last_observed = None
        self.parser = parser
        self.usage_error = usage_error
        self.browser_parser = browser_parser
        self.browser_hosts = browser_hosts
        self.registered = start is not None
        self.terminal_action = None
        self.state_boundary = state_boundary
        self.quiesced = False

    def record(self, **fields):
        self.log.write(json.dumps(fields) + "\n")
        self.log.flush()

    def quiesce(self):
        if self.state_boundary is not None and not self.quiesced:
            mode, evidence = self.state_boundary
            quiesce(self.actor, mode, evidence)
            self.quiesced = True

    def command(self, command):
        words = shlex.split(command, comments=False, posix=True)
        if self.terminal_action:
            raise ValueError("The task has already ended")
        if self.registered and words in (["finish", "DONE"], ["finish", "FAIL"]):
            self.terminal_action = words[1]
            self.record(event="terminal", action=self.terminal_action, received=time.monotonic())
            self.quiesce()
            return {"content": [{"type": "text", "text": "Task ended. Give your final answer."}],
                    "isError": False}, False
        if words in (["help"], ["omarchy", "agent", "computer", "--help"], ["omarchy", "agent", "computer", "help"]):
            verbs = ", ".join(sorted(OBSERVATIONS | ACTIONS))
            help_text = f"Use omarchy agent computer VERB. Available: {verbs}."
            if self.browser_hosts:
                browser_verbs = ", ".join(sorted(BROWSER_OBSERVATIONS | BROWSER_ACTIONS))
                help_text += f" Use omarchy agent browser VERB for the assigned sites. Available: {browser_verbs}."
            if self.registered:
                help_text += " End with finish DONE or finish FAIL."
            return {"content": [{"type": "text", "text": help_text}],
                    "isError": False}, False
        if len(words) < 4 or words[:2] != ["omarchy", "agent"] or words[2] not in {"browser", "computer"}:
            raise ValueError("Use one Omarchy agent command per call")
        route = words[2]
        verb, *args = words[3:]
        if route == "browser":
            if not self.browser_hosts or verb not in BROWSER_OBSERVATIONS | BROWSER_ACTIONS:
                raise ValueError("Use an available browser command on the assigned offline sites")
            observations, actions, command_parser = BROWSER_OBSERVATIONS, BROWSER_ACTIONS, self.browser_parser
        else:
            if verb not in OBSERVATIONS | ACTIONS:
                raise ValueError("Use windows, controls, read, screenshot, watch or an input verb")
            observations, actions, command_parser = OBSERVATIONS, ACTIONS, self.parser
        try:
            parser = command_parser(verb)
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
        if route == "browser" and verb == "open":
            url = urlsplit(parsed.url if "://" in parsed.url else "http://" + parsed.url)
            if url.scheme not in {"http", "https"} or url.netloc not in self.browser_hosts:
                raise ValueError("Open an assigned offline site")
        received = time.monotonic()

        latency = None
        if verb in actions and self.last_observed is not None:
            latency = received - self.last_observed
            self.last_observed = None
        deadline = min(5 if verb == "watch" else 25, self.deadline - received)
        flags = ["--foreground"] if route == "computer" else []
        command = [str(OMARCHY / f"bin/omarchy-agent-{route}"), verb, "--json", *flags, *args]
        try:
            runner = self.actor.trial_command if self.registered else self.actor.run
            result = runner(command, text=True, check=False, timeout=deadline)
            output, status = result.stdout + result.stderr, result.returncode
        except subprocess.TimeoutExpired as error:
            output, status = (error.stdout or b"").decode(errors="replace"), 124
        success = status == 0 or bool(verb == "watch" and status == 124 and output.strip())
        content = [{"type": "text", "text": output[:24_000] or "(no output)"}]
        if verb == "screenshot" and success:
            path = Path(json.loads(output)["path"])
            names = r"shot\.(png|jpg)" if route == "browser" else r"screenshot-[\d-]+\.(png|jpg)"
            if path.parent != self.actor.runtime / f"omarchy-{route}" or not re.fullmatch(names, path.name):
                raise ValueError("The tool did not return a worker screenshot")
            data = self.actor.read_file(path, ceiling=10 * 1024 * 1024)
            if not data or not data.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
                raise ValueError("The tool did not return a usable image")
            content.append({"type": "image", "data": b64encode(data).decode(),
                            "mimeType": "image/png" if path.suffix == ".png" else "image/jpeg"})
        self.record(event="tool", route=route, verb=verb, received=received, exit_status=status,
                    see_to_act_seconds=latency)
        browser_reply = (route == "browser" and verb in BROWSER_ACTIONS_WITH_OBSERVATION
                         and not getattr(parsed, "no_changes", False))
        return {"content": content, "isError": not success}, bool(success and (verb in observations or browser_reply))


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
            if desktop.registered and desktop.calls == desktop.steps and not desktop.quiesced:
                desktop.record(event="step-limit", received=time.monotonic())
                desktop.quiesce()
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
    parser.add_argument("--browser-hosts", type=Path)
    parser.add_argument("--started", type=Path)
    args = parser.parse_args()
    if not 0 < args.seconds <= MAX_SECONDS or not 0 < args.steps <= MAX_STEPS:
        parser.error("The supplied tool budget exceeds the protocol")
    os.umask(0o077)
    actor = Actor()
    sys.path.insert(0, str(OMARCHY / "default/computer"))
    from omarchy_computer.browser import _parser as browser_parser
    from omarchy_computer.cli import _parser
    from omarchy_computer.errors import Usage

    root = private_root()
    started = None
    boundary = None
    if args.started:
        start_path = verified_path(root, args.started)
        started = float(start_path.read_text())
        mode = verified_path(root, start_path.with_name("quiesce-mode")).read_text()
        boundary = (mode, start_path.parent)
        if not time.monotonic() - args.seconds < started <= time.monotonic():
            raise ValueError("Use a live trial start time from this worker")
    browser_hosts = ()
    if args.browser_hosts:
        browser_hosts = json.loads(verified_path(root, args.browser_hosts).read_bytes())
        if not isinstance(browser_hosts, list) or any(not isinstance(host, str) or not re.fullmatch(
            r"[a-z0-9.-]+\.localhost", host
        ) for host in browser_hosts):
            parser.error("Use the protected offline site list from setup")
    with desktop_lock(root), verified_path(root, args.log).open("x") as log:
        desktop = Desktop(actor, log, args.seconds, args.steps, _parser, Usage, browser_parser, browser_hosts, started,
                          state_boundary=boundary)
        try:
            # The trial timeout sends SIGTERM. Keep the final telemetry for scoring.
            signal.signal(signal.SIGTERM, stop_session)
            if started is not None:
                signal.signal(signal.SIGALRM, stop_session)
                signal.setitimer(signal.ITIMER_REAL, max(0.001, desktop.deadline - time.monotonic()))
            serve(desktop)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            ended = time.monotonic()
            desktop.quiesce()
            desktop.record(event="finish", received=ended, calls=desktop.calls, quiesced=desktop.quiesced)


if __name__ == "__main__":
    main()
