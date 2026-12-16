#!/usr/bin/python3
"""Turn one pi bash tool command into a computer CLI process without a shell."""

import contextlib
import io
import json
import os
from pathlib import Path
import re
import shlex
import sys
import time
from urllib.parse import urlsplit

VERBS = {"windows", "controls", "press", "read", "type", "key", "sequence", "click", "click-at", "move", "scroll", "drag", "screenshot"}
OMARCHY = "/usr/share/omarchy/bin/omarchy"
sys.path.insert(0, "/usr/share/omarchy/default/computer")


def within(window, x, y):
    return window["x"] <= x < window["x"] + window["width"] and window["y"] <= y < window["y"] + window["height"]


def guard(verb, words, workspace_mode=None, observed=None):
    from omarchy_computer.cli import _parser
    from omarchy_computer.errors import Usage

    if (verb == "windows" and observed is None) or words in (["--help"], ["-h"]):
        return
    if workspace_mode and verb == "screenshot":
        words = [f"--region={words[i + 1]}" if word == "--region" and i + 1 < len(words) and words[i + 1].startswith("-") else word
                 for i, word in enumerate(words) if not (i and words[i - 1] == "--region" and word.startswith("-"))]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            args = _parser(verb).parse_args(words)
    except (Usage, SystemExit):
        return  # Let the real CLI render usage and argument errors.
    if observed is not None:
        for name in ("foreground", "boxes", "json", "no_changes", "limit"):
            if hasattr(args, name) and getattr(args, name) is not None:
                observed[name] = getattr(args, name)
        for name in ("find", "role"):
            if getattr(args, name, None) is not None:
                observed[name] = True
        if verb == "press":
            observed["control"] = "number" if args.role is None and re.fullmatch(r"[0-9]+", args.control) else "name"
    return guard_parsed(verb, args, workspace_mode)


def guard_parsed(verb, args, workspace_mode):
    from omarchy_computer import capture, hypr, keyboard
    from omarchy_computer.errors import ComputerError, NotFound, Usage

    if verb == "windows":
        return
    if verb == "ask":
        return "There is no person to wait for in this trial. Say what help you need." if args.wait else None
    if verb == "sequence":
        for name, action in args.steps:
            action.window = args.window
            action.foreground = args.foreground
            if reason := guard_parsed(name, action, workspace_mode):
                return reason
        return None
    if workspace_mode:
        if workspace_mode == "hidden" and args.foreground:
            return "Work on the agent's hidden workspace for this task."
        hypr.FOREGROUND = args.foreground
        if verb in ("click", "click-at", "move", "scroll", "drag") and not args.foreground:
            return  # Let the CLI explain why it cannot move the pointer.
        if verb == "screenshot" and (args.window is None or args.monitor is not None or args.region is not None):
            return "Capture the task window with --window."
    if verb == "screenshot" and args.out is not None:
        return "Use the default screenshot path."

    try:
        windows = hypr.windows()
        targets = json.loads(os.environ["EVAL_COMPUTER_TARGETS"])
        chooser = os.environ.get("EVAL_COMPUTER_CHOOSER") == "1"
        def allowed(window):
            return {"pid": window["pid"], "address": window["address"]} in targets or (
                chooser and window["class"] == "folio-chooser" and window["title"] == "Save File"
            )

        if verb in ("click", "click-at", "move", "scroll", "drag"):
            focused = hypr.find(None, windows)
            if not allowed(focused):
                return "The focused window is outside this task."
            if verb == "drag":
                points = [(args.x1 + (args.x2 - args.x1) * i / args.steps,
                           args.y1 + (args.y2 - args.y1) * i / args.steps) for i in range(args.steps + 1)]
            elif verb == "click-at":
                x, y, photographed = capture.screenshot_point(args.shot, args.x, args.y)
                if photographed["address"] != focused["address"]:
                    return "Use a screenshot of the focused task window."
                points = [(x, y)]
            else:
                points = [(args.x, args.y)]
            if verb == "scroll" and points == [(None, None)]:
                cursor = hypr.cursor()
                points = [(cursor["x"], cursor["y"])]
            if any(
                x is None or y is None or not within(focused, x, y) or
                any(w["visible"] and not allowed(w) and within(w, x, y) for w in windows)
                for x, y in points
            ):
                return "Keep pointer input inside the focused task window."
            return

        window = hypr.find(args.window, windows)
        if not allowed(window):
            return "Choose a window belonging to this task."
        if verb == "press" and args.window is None and args.role is None and re.fullmatch(r"[0-9]+(?:@[0-9a-f]{6})?", args.control):
            refs = capture.runtime_dir() / "controls.json"
            if refs.is_file():
                address = json.loads(refs.read_text()).get("address")
                if not any(w["address"] == address and allowed(w) for w in windows):
                    return "List controls in a task window before using a number."
        if verb == "key":
            try:
                parsed = [keyboard.parse_combo(combo) for combo in args.combos]
            except Usage:
                return  # The CLI reports invalid key syntax.
            if any("Mod4" in mods or ("Mod1" in mods and key in ("Tab", "F2", "F4")) for mods, key in parsed):
                return "Use app keys in the task window."
    except NotFound:
        if verb in ("click", "click-at", "move", "scroll", "drag") or (verb in ("key", "type") and args.window is None):
            return "Choose a focused task window first."
        return  # Keep the CLI's ambiguity and missing-window output.
    except ComputerError as error:
        return str(error)


def observed_command(entry, words, observed):
    log_path = os.environ.pop("OMARCHY_COMPUTER_LOG")  # The gate records this call for both workspace arms.
    started = time.monotonic_ns()
    try:
        with contextlib.redirect_stdout(io.StringIO()) as output, contextlib.redirect_stderr(io.StringIO()) as errors:
            status = entry(words)
    except SystemExit as error:
        status = error.code
    stdout, stderr = output.getvalue(), errors.getvalue()
    finished = time.monotonic_ns()
    row = {"verb": words[0] if words else None, "exit": status, "ms": (finished - started) / 1_000_000,
           "started_ns": started, "finished_ns": finished,
           "output_bytes": len(stdout.encode()) + len(stderr.encode()), "args": observed}
    with open(log_path, "a") as log:
        log.write(json.dumps(row) + "\n")
    sys.stdout.write(stdout)
    sys.stderr.write(stderr)
    raise SystemExit(status)


def main(command):
    try:
        words = shlex.split(command)
    except ValueError as error:
        return str(error)
    if os.environ.get("EVAL_BROWSER_ORIGIN"):
        if words[:3] != ["omarchy", "agent", "browser"]:
            return "Use one omarchy agent browser command per call."
        browser = words[3:]
        verbs = {"open", "controls", "press", "read", "scroll", "back", "forward", "reload", "tabs", "tab", "download"}
        if not browser or browser[0] not in verbs:
            return "Use open, controls, press, read, scroll, back, forward, reload, tabs, tab or download."
        if browser[0] == "open":
            site = urlsplit(os.environ["EVAL_BROWSER_ORIGIN"])
            try:
                url = urlsplit(browser[1]) if len(browser) == 2 else None
            except ValueError:
                url = None
            if not url or (url.scheme, url.netloc) != (site.scheme, site.netloc):
                return "Open the assigned fixture URL."
        if browser[0] == "download":
            from omarchy_computer.browser import _parser
            from omarchy_computer.errors import Usage
            try:
                parsed = _parser("download").parse_args(browser[1:])
            except (Usage, SystemExit):
                return "Use download CONTROL --folder NAME."
            folder = os.environ.get("EVAL_DOWNLOAD_FOLDER")
            if not folder or parsed.folder != folder:
                return "Use the assigned Downloads folder for this task."
        from omarchy_computer.browser import main as browser_main
        observed_command(browser_main, browser, {})
    if words[:3] == ["omarchy", "agent", "computer"]:
        words = words[3:]
    elif words[:2] == ["omarchy", "computer"]:
        words = words[2:]
    elif words[:1] == ["omarchy-computer"]:
        words = words[1:]
    else:
        return "Use one omarchy computer command per call."
    workspace_mode = os.environ.get("EVAL_COMPUTER_WORKSPACE")
    verbs = VERBS | {"ask"} if workspace_mode else VERBS
    observed = {} if workspace_mode else None
    if words and words[0] not in verbs | {"--help", "-h"}:
        return "Choose a verb from the omarchy-computer skill."
    if workspace_mode == "foreground" and words and words[0] in VERBS:
        words.insert(1, "--foreground")
    if words and words[0] in verbs:
        blocked = guard(words[0], words[1:], workspace_mode, observed)
        if blocked:
            return blocked
    if workspace_mode and words and words[0] in verbs:
        from omarchy_computer.cli import main as computer_main
        observed_command(computer_main, words, observed)
    prefix = ["omarchy", "agent", "computer"] if Path("/usr/share/omarchy/bin/omarchy-agent-computer").is_file() else ["omarchy", "computer"]
    os.execv(OMARCHY, [*prefix, *words])


if __name__ == "__main__":
    reason = main(sys.argv[1])
    print(reason, file=sys.stderr)
    sys.exit(125)
