"""Invoke the original office task setup and evaluator from the worker's control identity."""

import argparse
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import sys
import time

from actor import Actor, HOME
from control_inputs import desktop_lock, generated_control, score_environment, task_environment, verify_inputs


DOCUMENTS = {
    "004": ("impress", {"stanford-nlp-seminar-talk-v2.pptx": ("stanford-nlp-seminar-talk-v2_2.pptx", None)}),
    "014": ("writer", {"Gatsby_Beautiful_Days_Essay.docx": ("Gatsby_Beautiful_Days_Essay_update.docx",
                                                         "Gatsby_Beautiful_Days_Essay_update_gt.docx")}),
    "027": ("calc", {
        "daily.xlsx": ("daily_template_new.xlsx", "daily_gt_new.xlsx"),
        "summary.xlsx": ("summary_template_new.xlsx", "summary_gt_new.xlsx"),
    }),
}
SAVE_WITH_PYAUTOGUI = re.compile(
    r"import pyautogui;\s*import time;\s*pyautogui\.hotkey\('ctrl',\s*'s'\);\s*time\.sleep\(0\.5\);?"
)


def run_control(args, actor):
    args.output.mkdir(mode=0o700)
    env, task = task_environment(args, args.task)
    from desktop_env.controllers.setup import SetupController

    app, documents = DOCUMENTS[args.task]
    desktop = HOME / "Desktop"
    fixtures = args.assets / f"task_{args.task}"
    titles = {filename: {filename, f"{filename} — LibreOffice {app.title()}", f"{filename} - LibreOffice {app.title()}"}
              for filename in documents}

    class Controller:
        def ensure_ready(self, use_proxy=False):
            if use_proxy:
                raise ValueError("The office control uses no proxy")
            actor.computer("windows", "--foreground", "--json")
            return True

        def download(self, files):
            for file in files:
                source = Path(file["url"])
                document = Path(file["path"])
                if (document.parent != desktop or document.name not in documents
                        or source != fixtures / documents[document.name][0]):
                    raise ValueError("Use the assigned office fixture and destination")
                self.place(document, source.read_bytes())

        def place(self, document, data):
            actor.run(["/usr/bin/mkdir", "-p", str(document.parent)])
            actor.run(["/usr/bin/tee", str(document)], input=data)

        def _open_setup(self, path):
            document = Path(path)
            if document.parent != desktop or document.name not in documents:
                raise ValueError("Open the assigned office document")
            actor.launch("/usr/bin/libreoffice", f"--{app}", path)
            self._activate_window_setup(document.name)

        def _activate_window_setup(self, window_name, strict=False, by_class=False):
            candidates = [filename for filename, variations in titles.items() if window_name in variations]
            if by_class or len(candidates) != 1:
                raise ValueError("Focus the assigned office document")
            filename = candidates[0]
            # An exact Ubuntu title and an exact Wayland title may use different separators.
            match_titles = titles[filename] - {filename} if strict and window_name != filename else titles[filename]
            self.bound = None
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                windows = json.loads(actor.run(["/usr/bin/hyprctl", "clients", "-j"], text=True).stdout)
                matches = [window for window in windows if window["class"] == f"libreoffice-{app}"
                           and window["title"] in match_titles]
                if len(matches) == 1:
                    selected = matches[0]
                    actor.run(["/usr/bin/hyprctl", "dispatch",
                               f'hl.dsp.focus({{window = "address:{selected["address"]}"}})'])
                    self.bound = selected
                    self.check_focus()
                    return
                time.sleep(0.2)
            raise RuntimeError("The assigned office document did not open uniquely")

        def check_focus(self):
            active = json.loads(actor.run(["/usr/bin/hyprctl", "activewindow", "-j"], text=True).stdout)
            if not self.bound or any(active.get(key) != self.bound[key]
                                     for key in ("address", "pid", "class", "title")):
                raise RuntimeError("The original postconfig must act on the assigned office window")

        def _execute_setup(self, command, *options, **settings):
            if (not isinstance(command, list) or len(command) != 3 or command[:2] != ["python", "-c"]
                    or not SAVE_WITH_PYAUTOGUI.fullmatch(command[2])):
                raise ValueError("Unsupported office postconfig command")
            self.check_focus()
            actor.computer("key", "--foreground", "--window", self.bound["address"], "ctrl+s")
            time.sleep(0.5)

        def setup(self, config, use_proxy=False):
            if {item["type"] for item in config} - {"activate_window", "execute", "sleep"}:
                raise ValueError("Unsupported office postconfig")
            if not SetupController.setup(self, config, use_proxy):
                raise RuntimeError("The original office postconfig did not complete")
            return True

        _sleep_setup = SetupController._sleep_setup

        def get_file(self, path):
            document = Path(path)
            if document.parent != desktop or document.name not in documents:
                raise ValueError("Read only the assigned office documents")
            return actor.read_file(document)

    env.action_history = [args.finish] if args.finish else []
    env.setup_controller = env.controller = Controller()

    if args.operation == "setup":
        if not env._setup_task(task, False)[0]:
            raise RuntimeError("The original office setup did not complete")
    elif args.operation == "score":
        return score_environment(env, args.output)
    else:
        for filename, (_, reference) in documents.items():
            data = (generated_control(args.root, args.reference, args.reference_sha256) if args.reference
                    else (fixtures / reference).read_bytes())
            if args.operation == "nearby":
                from docx import Document

                doc = Document(BytesIO(data))
                first_run = next(run for p in doc.paragraphs for run in p.runs if len(run.text) >= 2)
                first_run.text = first_run.text[0] + "x" + first_run.text[1:]
                nearby = BytesIO()
                doc.save(nearby)
                data = nearby.getvalue()
            document = desktop / filename
            env.setup_controller.place(document, data)
            env.setup_controller._open_setup(str(document))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("setup", "reference", "nearby", "score"))
    parser.add_argument("release_code", type=Path)
    parser.add_argument("task_files", type=Path)
    parser.add_argument("assets", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--task", choices=DOCUMENTS, default="014")
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--reference-sha256")
    parser.add_argument("--finish", choices=("DONE", "FAIL"))
    args = parser.parse_args()
    if args.operation == "reference" and args.task == "004" and not (args.reference and args.reference_sha256):
        parser.error("Task 004 requires --reference and --reference-sha256 for its completed deck")
    if args.operation == "nearby" and args.task != "014":
        parser.error("The built-in nearby control is for Task 014")
    if args.task == "027" and args.reference:
        parser.error("Task 027 uses its two pinned reference workbooks")
    actor = Actor()
    args.root = verify_inputs(args, args.task)
    try:
        with desktop_lock(args.root):
            score = run_control(args, actor)
    except subprocess.CalledProcessError as error:
        sys.exit(f"Desktop command failed with exit status {error.returncode}")
    if score is not None:
        print(score)


if __name__ == "__main__":
    main()
