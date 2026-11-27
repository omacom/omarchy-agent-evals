#!/usr/bin/python3
# Usage: lua hyprstate.lua <home> binds | hyprbinds.py [-j]
# Prints the run's bindings the way `hyprctl binds` (or `hyprctl -j binds`) does.
import json, sys

mods = {"SUPER": 64, "SHIFT": 1, "CTRL": 4, "CONTROL": 4, "ALT": 8}
rows = []
for b in json.load(sys.stdin).get("binds") or []:
    parts = [p.strip() for p in b["keys"].split("+")]
    rows.append({"locked": False, "mouse": False, "release": False, "repeat": False, "non_consuming": False,
                 "has_description": bool(b["description"]), "modmask": sum(mods.get(p.upper(), 0) for p in parts[:-1]),
                 "submap": "", "key": parts[-1], "keycode": 0, "catch_all": False, "description": b["description"],
                 "dispatcher": b["dispatcher"], "arg": b["arg"]})
if "-j" in sys.argv[1:]:
    print(json.dumps(rows, indent=2))
else:
    for r in rows:
        print("bind")
        for k in ("flags", "modmask", "submap", "key", "keycode", "catchall", "description", "dispatcher", "arg"):
            v = {"flags": "", "catchall": "false"}.get(k, r.get(k, ""))
            print(f"\t{k}: {v}")
        print()
