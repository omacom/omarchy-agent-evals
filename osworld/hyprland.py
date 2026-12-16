"""OSWorld guest setup transport for the manually calibrated Writer task."""

from pathlib import Path
import os
import re
import subprocess
import time

from desktop_env.controllers.setup import SetupController
from omarchy_computer import hypr


SAVE_WITH_PYAUTOGUI = re.compile(
    r"import pyautogui;\s*import time;\s*pyautogui\.hotkey\('ctrl',\s*'s'\);\s*time\.sleep\(0\.5\);?"
)


class HyprlandSetupController(SetupController):
    def __init__(self, *, document, omarchy_source, **settings):
        super().__init__(**settings)
        self.document = Path(document).resolve()
        self.omarchy_source = Path(omarchy_source).resolve(strict=True)
        computer = self.omarchy_source / "default/computer"
        if not Path(hypr.__file__).resolve().is_relative_to(computer):
            raise ValueError("Load the computer package from the selected Omarchy source")
        self.agent_computer = self.omarchy_source / "bin/omarchy-agent-computer"
        if not self.agent_computer.is_file():
            raise ValueError("The selected Omarchy source has no computer command")
        self.saved_window = None

    def setup(self, config, use_proxy=False):
        if not super().setup(config, use_proxy):
            raise RuntimeError("The original setup or evaluator postconfig did not finish")
        return True

    def _open_setup(self, path):
        document = Path(path)
        if document.resolve() != self.document or not document.is_file():
            raise ValueError("Open the assigned Writer document on the worker")
        self.launch(["xdg-open", path])
        self._activate_window_setup(document.name)

    def _activate_window_setup(self, window_name, strict=False, by_class=False):
        self.saved_window = None
        if strict or by_class or window_name != self.document.name:
            raise ValueError("Activate the assigned Writer document by its file name")
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            matches = [window for window in hypr.windows() if self._document_window(window)]
            if len(matches) == 1:
                hypr.focus(matches[0])
                if hypr.active_address() != matches[0]["address"]:
                    raise RuntimeError("The Writer document did not take focus")
                self.saved_window = matches[0]
                return
            time.sleep(0.2)
        raise RuntimeError("The original task window did not become uniquely available")

    def _document_window(self, window):
        return (window["class"] == "libreoffice-writer"
                and window["title"] in {self.document.name, f"{self.document.name} — LibreOffice Writer",
                                        f"{self.document.name} - LibreOffice Writer"})

    def _execute_setup(self, command, *options, **settings):
        is_pyautogui = (isinstance(command, list) and len(command) == 3 and command[:2] == ["python", "-c"]
                        and isinstance(command[2], str) and "pyautogui" in command[2])
        if not is_pyautogui:
            return super()._execute_setup(command, *options, **settings)
        if not SAVE_WITH_PYAUTOGUI.fullmatch(command[2]):
            raise ValueError("Unsupported PyAutoGUI command in Writer postconfig")
        bound = self.saved_window
        self.saved_window = None
        if not bound or hypr.active_address() != bound["address"] or not any(
            self._document_window(window) and window["address"] == bound["address"] and window["pid"] == bound["pid"]
            for window in hypr.windows()
        ):
            raise RuntimeError("The evaluator postconfig did not focus the Writer document")
        subprocess.run(
            [self.agent_computer, "key", "--foreground", "--window", bound["address"], "ctrl+s"],
            check=True, timeout=10, stdout=subprocess.DEVNULL,
            env={**os.environ, "OMARCHY_PATH": str(self.omarchy_source), "PATH": f"{self.omarchy_source}/bin:/usr/bin"},
        )
        time.sleep(0.5)
