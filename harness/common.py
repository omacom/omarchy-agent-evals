# Imported by the Python harness scripts: the same paths as common.sh.
import json, os

ROOT = os.path.realpath(os.path.join(os.path.dirname(__file__), ".."))
HARNESS = f"{ROOT}/harness"
PINS = json.load(open(f"{HARNESS}/pins.json"))
DATA = os.environ.get("EVAL_DATA", f"{ROOT}/data")
CLONE = os.environ.get("OMARCHY_CLONE", f"{DATA}/omarchy-{PINS['omarchy']['rev'][:12]}")
CAMPAIGN = os.environ.get("CAMPAIGN", "scratch")
CAMPAIGN_DIR = os.environ.get("CAMPAIGN_DIR", f"{DATA}/campaigns/{CAMPAIGN}")
RUNS = f"{CAMPAIGN_DIR}/runs"
JUDGING = os.environ.get("JUDGING_DIR", f"{CAMPAIGN_DIR}/judging")
RESULTS = f"{ROOT}/results"
# The sandbox mounts each run's home at the real home's path, so paths an agent
# writes are the ones a user's machine has.
HOME = os.path.expanduser("~")


def rubric_version(kind):
    """A digest of everything that decides a judge's score: the prompt, the
    rubric, the task specs, what the judge is shown and how, and the judge
    models. Scores judged under another version are kept apart."""
    import hashlib
    h = hashlib.sha256()
    for f in ("rubric-preamble.md", f"rubric-{kind}.md", "tasks.json", "judge", "judge-prep", "judge-valid"):
        h.update(open(f"{HARNESS}/{f}", "rb").read())
    h.update(json.dumps(PINS["judges"], sort_keys=True).encode())
    return h.hexdigest()[:12]


def write_json(path, data):
    """Written whole or not at all, so a crash never leaves half a file."""
    with open(f"{path}.tmp", "w") as f:
        json.dump(data, f, indent=1)
    os.replace(f"{path}.tmp", path)


def checks_version():
    """A digest of what measures the automatic items: change a checker and the
    measured points of earlier campaigns need re-measuring from their archives."""
    import hashlib
    h = hashlib.sha256()
    import glob
    files = ["probe", "playtest", "check-make", "check-config", "hyprstate.lua", "hyprbinds.py", "seed-home", "tasks.json",
             "sandbox", "run", "make-prompt"] + sorted(glob.glob("stubs/*", root_dir=HARNESS) + glob.glob("hooktest/*", root_dir=HARNESS))
    for f in files:
        h.update(f.encode() + (os.readlink(f"{HARNESS}/{f}").encode() if os.path.islink(f"{HARNESS}/{f}") else open(f"{HARNESS}/{f}", "rb").read()))
    return h.hexdigest()[:12]


def benchmark_version():
    """Everything a score's meaning depends on. Records that differ in any of it
    are never averaged together."""
    return {"omarchy": PINS["omarchy"]["rev"], "make": rubric_version("make"), "config": rubric_version("config"),
            "checks": checks_version(), "weights": PINS["weights"]}
