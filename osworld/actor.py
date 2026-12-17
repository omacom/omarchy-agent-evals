"""Run desktop commands as the worker's ordinary graphical user."""

import os
from pathlib import Path
import pwd
import subprocess


ACTOR = "user"
HOME = Path("/home/user")
OMARCHY = Path("/opt/osworld-omarchy")
DESKTOP_ENVIRONMENT = {"DISPLAY", "WAYLAND_DISPLAY", "HYPRLAND_INSTANCE_SIGNATURE", "XAUTHORITY"}


class Actor:
    def __init__(self):
        self.uid = pwd.getpwnam(ACTOR).pw_uid
        self.runtime = Path(f"/run/user/{self.uid}")
        runtime = self.runtime
        if Path("/sys/class/dmi/id/sys_vendor").read_text().strip() != "QEMU" or self.uid == os.getuid():
            raise RuntimeError("Run the collector outside the worker's desktop identity")
        self.prefix = ["/usr/bin/sudo", "-n", "-u", ACTOR, "--", "/usr/bin/env", "-i",
                       f"HOME={HOME}", f"USER={ACTOR}", f"XDG_RUNTIME_DIR={runtime}",
                       f"DBUS_SESSION_BUS_ADDRESS=unix:path={runtime}/bus", "LANG=C.UTF-8",
                       f"OMARCHY_PATH={OMARCHY}", f"PATH={OMARCHY}/bin:/usr/bin",
                       "XDG_CURRENT_DESKTOP=Hyprland", "XDG_SESSION_TYPE=wayland", "NO_AT_BRIDGE=0"]
        if os.environ.get("OSWORLD_FROZEN_DESKTOP") == "1":
            return
        variables = self.run(["/usr/bin/systemctl", "--user", "show-environment"], text=True).stdout
        desktop = {line.split("=", 1)[0]: line for line in variables.splitlines()
                   if line.partition("=")[0] in DESKTOP_ENVIRONMENT}
        if not {"WAYLAND_DISPLAY", "HYPRLAND_INSTANCE_SIGNATURE"} <= desktop.keys():
            raise RuntimeError("The benchmark desktop is not ready")
        self.prefix.extend(desktop[key] for key in sorted(desktop))

    def run(self, args, *, input=None, text=False, check=True, timeout=25):
        return subprocess.run([*self.prefix, *args], cwd="/", input=input, capture_output=True,
                              text=text, check=check, timeout=timeout)

    def computer(self, verb, *args):
        return self.run([str(OMARCHY / "bin/omarchy-agent-computer"), verb, *args], text=True)

    def trial_command(self, args, **options):
        return self.run(["/usr/bin/systemd-run", "--user", "--scope", "--quiet", "--collect", "--", *args], **options)

    def launch(self, *args):
        self.run(["/usr/bin/systemd-run", "--user", "--collect", "--quiet", "--", *args])

    def read_file(self, path, *, ceiling=32 * 1024 * 1024):
        # The trusted collector must never follow an actor-owned path with its own privileges.
        command = """import os, stat, sys
fd = os.open(sys.argv[1], os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
with os.fdopen(fd, "rb") as stream:
    if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
        sys.exit(1)
    limit = int(sys.argv[2])
    data = stream.read(limit + 1)
    if len(data) > limit:
        sys.exit(2)
    sys.stdout.buffer.write(data)
"""
        result = self.run(["/usr/bin/python3", "-I", "-c", command, str(path), str(ceiling)], check=False)
        if result.returncode == 2:
            raise ValueError("The desktop file exceeds the collector's transfer limit")
        if result.returncode == 0:
            return result.stdout
        return None
