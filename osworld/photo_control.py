"""Transport the original Task 061 photo workflow and export fallbacks."""

import argparse
import json
import os
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace

from actor import Actor
from control_inputs import desktop_lock, score_environment, task_environment, verify_inputs


GIMP_CLASSES = {"gimp", "org.gimp.gimp"}
DARKTABLE_CLASSES = {"darktable", "org.darktable.darktable"}
REMOTE_SETUP = ["bash", "-c", "echo '{CLIENT_PASSWORD}' | sudo -S flatpak remote-add --if-not-exists "
                "flathub https://dl.flathub.org/repo/flathub.flatpakrepo"]
APP_SETUP = ["bash", "-c", "echo '{CLIENT_PASSWORD}' | sudo -S flatpak install -y flathub org.darktable.Darktable"]


def qualify(args, actor):
    args.output.mkdir(mode=0o700)
    temp = args.output / "tmp"
    temp.mkdir(mode=0o700)
    os.environ["TMPDIR"] = tempfile.tempdir = str(temp)
    env, task = task_environment(args, "061")
    from desktop_env.controllers.setup import SetupController
    from desktop_env.evaluators.getters import general

    picture = f"{task.pictures_dir}/{task.input_photo_filename}"
    edited = task.edited_photo_vm_path
    unpack = ["bash", "-c", f"unzip -jo {task.zip_path} -d {task.pictures_dir} && rm -f {task.zip_path}"]
    reference_path = "/tmp/task061_IMG_7318_edited.jpg"
    darktable_export = ["bash", "-c", "flatpak run --command=darktable-cli org.darktable.Darktable -- "
                        f"'{picture}' '{picture}.xmp' '{edited}' 2>&1"]
    gimp_probe = ["bash", "-c", "wmctrl -lx 2>/dev/null | grep -i gimp || true"]
    gimp_export = ["python3", "-c", "import pyautogui, time; pyautogui.hotkey('alt', '1'); "
                   "time.sleep(1.0); pyautogui.hotkey('shift', 'ctrl', 'e'); time.sleep(1.0); "
                   "pyautogui.hotkey('ctrl', 'a'); time.sleep(0.2); "
                   f"pyautogui.write('{edited}', interval=0.01); time.sleep(1.0); "
                   "pyautogui.press('enter'); time.sleep(2.0); pyautogui.press('enter'); "]

    def windows(classes):
        return [window for window in json.loads(actor.run(["/usr/bin/hyprctl", "clients", "-j"], text=True).stdout)
                if window["class"].casefold() in classes]

    def dispatch(verb, window):
        actor.run(["/usr/bin/hyprctl", "dispatch", f'hl.dsp.{verb}({{window = "address:{window["address"]}"}})'])

    class Controller:
        setup = SetupController.setup
        _sleep_setup = SetupController._sleep_setup

        def ensure_ready(self, use_proxy=False):
            if use_proxy:
                raise ValueError("The photo workflow uses only local inputs")
            actor.computer("windows", "--foreground", "--json")
            return True

        def execute(self, command):
            if command == ["mkdir", "-p", task.pictures_dir]:
                actor.run(["/usr/bin/mkdir", "-p", task.pictures_dir])
            elif command == REMOTE_SETUP:
                remotes = actor.run(["/usr/bin/flatpak", "remotes", "--system", "--columns=name"], text=True).stdout
                if "flathub" not in remotes.splitlines():
                    raise ValueError("Install the original system Flathub remote in the worker before setup")
            elif command == APP_SETUP:
                actor.run(["/usr/bin/flatpak", "info", "--system", "org.darktable.Darktable"])
            elif command == unpack:
                actor.run(["/usr/bin/bash", *command[1:]])
            else:
                raise ValueError("Use the pinned photo setup")

        def download(self, files):
            if files == [{"url": task.zip_url, "path": task.zip_path}]:
                actor.run(["/usr/bin/tee", task.zip_path], input=Path(task.zip_url).read_bytes())
            elif files != [{"url": task.ground_truth_url, "path": reference_path}]:
                raise ValueError("Use the assigned photo fixture")

        def launch(self, command):
            if command != ["gimp", picture]:
                raise ValueError("Open only the original photo in GIMP")
            actor.launch("/usr/bin/gimp", picture)

        def get_file(self, path):
            if path == reference_path:
                return Path(task.ground_truth_url).read_bytes()
            if path != edited:
                raise ValueError("Read only the edited photo")
            return actor.read_file(path)

        def _close_window_setup(self, window_name, strict=False):
            if (window_name, strict) != ("darktable", False):
                raise ValueError("Close only the original Darktable window")
            for window in windows(DARKTABLE_CLASSES):
                dispatch("window.close", window)

        def _activate_window_setup(self, window_name, strict=False):
            if (window_name, strict) != ("GIMP", False):
                raise ValueError("Focus only the original GIMP window")
            window, = [candidate for candidate in windows(GIMP_CLASSES)
                       if candidate["initialTitle"] == "GNU Image Manipulation Program"]
            self.gimp_pid = window["pid"]
            dispatch("focus", window)

        def _execute_setup(self, command):
            if command != gimp_export:
                raise ValueError("Use the original GIMP export sequence")
            for verb, value, pause in [("key", "alt+1", 1), ("key", "ctrl+shift+e", 1), ("key", "ctrl+a", 0.2),
                                       ("type", edited, 1), ("key", "Return", 2), ("key", "Return", None)]:
                window = json.loads(actor.run(["/usr/bin/hyprctl", "activewindow", "-j"], text=True).stdout)
                if pause is None and (window.get("class"), window.get("title")) != ("file-jpeg", "Export Image as JPEG"):
                    raise ValueError("The JPEG export confirmation did not acquire focus")
                if window.get("pid") != self.gimp_pid:
                    if pause is not None:
                        raise ValueError("The original GIMP export lost focus")
                    parent = actor.run(["/usr/bin/ps", "-o", "ppid=", "-p", str(window["pid"])], text=True).stdout
                    if parent.strip() != str(self.gimp_pid):
                        raise ValueError("The JPEG export dialog belongs to another GIMP process")
                actor.computer(verb, "--foreground", "--window", window["address"], value)
                if pause is not None:
                    time.sleep(pause)

    def command_transport(url, json):
        command, timeout = json.get("command"), json.get("timeout")
        if url != "http://127.0.0.1:1/execute" or json.get("shell") is not False:
            raise ValueError("Use the evaluator's original command transport")
        if (command, timeout) == (darktable_export, 300):
            result = actor.run(["/usr/bin/bash", *darktable_export[1:]], text=True, timeout=timeout, check=False)
            payload = {"returncode": result.returncode, "output": result.stdout, "error": result.stderr}
        elif (command, timeout) == (gimp_probe, 20):
            payload = {"returncode": 0, "output": "\n".join(window["class"] for window in windows(GIMP_CLASSES))}
        else:
            raise ValueError("Run only the original Darktable export and GIMP window probe")
        return SimpleNamespace(status_code=200, json=lambda: payload)

    env.setup_controller = env.controller = Controller()
    env.vm_ip = "127.0.0.1"
    env.server_port = 1
    general.requests = SimpleNamespace(post=command_transport)
    if args.operation == "setup":
        if not env._setup_task(task, False)[0]:
            raise RuntimeError("The original photo setup did not complete")
    else:
        print(score_environment(env, args.output))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("setup", "score"))
    for field in ("release_code", "task_files", "assets", "output"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    actor = Actor()
    root = verify_inputs(args, "061")
    with desktop_lock(root):
        qualify(args, actor)


if __name__ == "__main__":
    main()
