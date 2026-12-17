"""Stop model-controlled writes before the original scorer reads the worker."""

import json
from pathlib import Path
import subprocess


def root_command(*argv):
    return subprocess.run(["/usr/bin/sudo", "-n", *argv], capture_output=True, text=True, check=True, timeout=10)


def offline(actor):
    root_command("/usr/bin/nft", "add", "rule", "inet", "osworld_offline", "output", "meta", "skuid",
                 str(actor.uid), "reject", "comment", "osworld-trial-finished")


def stopped(actor, mode):
    rules = root_command("/usr/bin/nft", "list", "chain", "inet", "osworld_offline", "output").stdout
    if 'comment "osworld-trial-finished"' not in rules:
        return False
    if mode == "network":
        return True
    unit = f"user-{actor.uid}.slice"
    return root_command("/usr/bin/systemctl", "show", "-p", "FreezerState", "--value", unit).stdout.strip() == "frozen"


def quiesce(actor, mode, evidence):
    if mode not in {"network", "desktop"}:
        raise ValueError("Unknown trial state boundary")
    offline(actor)
    if mode == "desktop":
        unit = f"user-{actor.uid}.slice"
        scope = f"/user.slice/{unit}/"
        snapshot = subprocess.check_output(["/usr/bin/ps", "-U", str(actor.uid), "-o", "pid="], text=True)
        pids = sorted(map(int, snapshot.split()))
        (evidence / "actor-processes.json").write_text(json.dumps(pids) + "\n")
        root_command("/usr/bin/systemctl", "freeze", unit)
        for pid in pids:
            try:
                path = Path(f"/proc/{pid}/cgroup").read_text().strip().removeprefix("0::")
            except FileNotFoundError:
                continue
            if not path.startswith(scope):
                raise RuntimeError("A desktop process escaped the graphical session's frozen slice")
    if not stopped(actor, mode):
        raise RuntimeError("The worker did not stop model-controlled writes")
