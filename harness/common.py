# Imported by the Python harness scripts: the same paths as common.sh.
import json, os

# Inside the sandbox this directory is mounted as ~/.cache/eval-harness, so the
# harness is found by where this file is, not by its name.
HARNESS = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(HARNESS)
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


def load_tasks():
    """The dev tasks (tasks.json) and the held-out ones (heldout/tasks.json),
    each marked with its split. Held-out tasks prove that help added for the
    dev tasks generalises, so whoever improves Omarchy's skills never reads
    heldout/ (README.md, "Held-out tasks")."""
    out = []
    for f, split in (("tasks.json", "dev"), ("heldout/tasks.json", "heldout")):
        out += [dict(t, split=split) for t in json.load(open(f"{HARNESS}/{f}"))]
    return out


def rubric_version(kind):
    """A digest of everything that decides a judge's score: the prompt, the
    rubric, the task specs, what the judge is shown (judge-prep) and the judge
    models. Judgments under another version are judged again; campaign records
    of another version are not averaged together."""
    import hashlib
    h = hashlib.sha256()
    for f in ("rubric-preamble.md", f"rubric-{kind}.md", "tasks.json", "heldout/tasks.json", "judge-prep"):
        h.update(open(f"{HARNESS}/{f}", "rb").read())
    h.update(json.dumps(PINS["judges"], sort_keys=True).encode())
    return h.hexdigest()[:12]


# A storage key, or a setItem in the game's code, that holds a best score:
# snake-best, personalbest, highScore, HIGH_KEY, this.highest, lapRecord; not
# highlight, highContrast, lastScore or recordedAt. Matched case-insensitively.
BEST_KEY = r"best|highest|hi(gh)?[-_ ]?scores?|top[-_ ]?scores?|high(?![a-z])|record(?!ed|ing|[-_ ]?(time|at|date)(?![a-z]))"


def write_json(path, data):
    """Written whole or not at all, so a crash never leaves half a file."""
    import tempfile
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path) or ".", prefix=".tmp-")
    with os.fdopen(fd, "w") as f:
        json.dump(data, f, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def check_provenance(worktree):
    if worktree is not None:
        return {"omarchy_worktree": worktree}
    return {"omarchy_verified_pin": PINS["omarchy"]["rev"]}


def load_make_measurements(run, provenance):
    measurements = {}
    unverified = []
    for stage in ("pre", "final"):
        try:
            with open(f"{run}/{stage}/metrics.json") as f:
                data = json.load(f)
        except FileNotFoundError:
            continue
        except (json.JSONDecodeError, UnicodeError):
            data = None
        if not isinstance(data, dict) or data.get("provenance") != provenance:
            unverified.append(stage)
        measurements[stage] = data
    missing = "final" not in measurements or ("pre" not in measurements and os.path.exists(f"{run}/feedback-turn"))
    return measurements, unverified, missing


def verified_check_source(run, git_checkout=None):
    """Verify the frozen tree or a private copy of the pin used for a check."""
    import atexit, shutil, subprocess

    campaign = os.path.dirname(os.path.dirname(run))
    if git_checkout is not None:
        # The caller already made a private copy. Use the checkout for Git objects only.
        mode, checkout, source_dir = "verify-copy", git_checkout, CLONE
    else:
        mode, checkout = "remeasure", CLONE
        source_dir = subprocess.check_output(
            ["bash", "-c", 'source "$1/common.sh"; new_source_dir', "check-source", HARNESS], text=True).strip()
        atexit.register(shutil.rmtree, source_dir, ignore_errors=True)
    source = subprocess.run([f"{HARNESS}/omarchy-source", mode, PINS["omarchy"]["rev"], checkout, campaign, "", source_dir],
                            capture_output=True, text=True)
    if source.returncode:
        raise SystemExit(source.stderr.strip())
    worktree = json.loads(source.stdout)
    clone = source_dir if worktree is None else f"{campaign}/omarchy-worktree/tree"
    return clone, check_provenance(worktree)


def checks_version():
    """A digest of what measures the automatic items (not what made the runs:
    the harness commit in each run's provenance says that). Change a checker
    and runs are measured again: bench does it, from the runs or their archives."""
    import hashlib
    h = hashlib.sha256()
    import glob
    files = ["probe", "playtest", "check-make", "check-config", "hyprstate.lua", "hyprbinds.py", "tasks.json", "heldout/tasks.json", "common.py"] + \
        sorted(glob.glob("stubs/*", root_dir=HARNESS) + glob.glob("hooktest/*", root_dir=HARNESS))
    for f in files:
        h.update(f.encode() + (os.readlink(f"{HARNESS}/{f}").encode() if os.path.islink(f"{HARNESS}/{f}") else open(f"{HARNESS}/{f}", "rb").read()))
    return h.hexdigest()[:12]


def benchmark_version():
    """Everything a score's meaning depends on. Records that differ in any of it
    are never averaged together."""
    return {"omarchy": PINS["omarchy"]["rev"], "make": rubric_version("make"), "config": rubric_version("config"),
            "checks": checks_version(), "weights": PINS["weights"]}
