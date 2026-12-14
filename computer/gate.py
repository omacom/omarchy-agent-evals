#!/usr/bin/python3
"""Turn one pi bash tool command into a computer CLI process without a shell."""

import contextlib
import io
import json
import os
import re
import shlex
import sys

VERBS = {"windows", "controls", "press", "read", "type", "key", "click", "move", "scroll", "drag", "screenshot"}
OMARCHY = "/usr/share/omarchy/bin/omarchy"
sys.path.insert(0, "/usr/share/omarchy/default/computer")


def within(window, x, y):
    return window["x"] <= x < window["x"] + window["width"] and window["y"] <= y < window["y"] + window["height"]


def guard(verb, words):
    from omarchy_computer import capture, hypr, keyboard
    from omarchy_computer.cli import _parser
    from omarchy_computer.errors import ComputerError, NotFound, Usage

    if verb == "windows" or words in (["--help"], ["-h"]):
        return
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            args = _parser(verb).parse_args(words)
    except (Usage, SystemExit):
        return  # Let the real CLI render usage and argument errors.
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

        if verb in ("click", "move", "scroll", "drag"):
            focused = hypr.find(None, windows)
            if not allowed(focused):
                return "The focused window is outside this task."
            if verb == "drag":
                points = [(args.x1 + (args.x2 - args.x1) * i / args.steps,
                           args.y1 + (args.y2 - args.y1) * i / args.steps) for i in range(args.steps + 1)]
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
        if verb in ("click", "move", "scroll", "drag") or (verb in ("key", "type") and args.window is None):
            return "Choose a focused task window first."
        return  # Keep the CLI's ambiguity and missing-window output.
    except ComputerError as error:
        return str(error)


def main(command):
    try:
        words = shlex.split(command)
    except ValueError as error:
        return str(error)
    if words[:2] == ["omarchy", "computer"]:
        words = words[2:]
    elif words[:1] == ["omarchy-computer"]:
        words = words[1:]
    else:
        return "Use one omarchy computer command per call."
    if words and words[0] not in VERBS | {"--help", "-h"}:
        return "Choose a verb from the omarchy-computer skill."
    if words and words[0] in VERBS:
        blocked = guard(words[0], words[1:])
        if blocked:
            return blocked
    os.execv(OMARCHY, ["omarchy", "computer", *words])


if __name__ == "__main__":
    reason = main(sys.argv[1])
    print(reason, file=sys.stderr)
    sys.exit(125)
