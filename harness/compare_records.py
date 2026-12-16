"""Record identities shared by compare and scores."""
import hashlib
import json
import math
from pathlib import Path

from common import PINS, RESULTS, benchmark_version

# December's published campaign predates verification of the frozen source.
# It used the same tasks, checks and rubrics, with a different source stamp.
DECEMBER = {
    "omarchy": "70a1063c4f0184e467b6dc121ae8bf58cebb4a40",
    "make": "ad4faea891f5",
    "config": "6c5efcc1c9fe",
    "checks": "c8a454f6ea86",
    "weights": {"make": {"spec": .6, "feedback": .4},
                "config": {"checks": .7, "judge": .3},
                "overall": {"make": .5, "config": .5}},
}
CURRENT = dict(benchmark_version(), pinned_source="verified")
# The first verified-source results predate presenting a capped first delivery to judges.
VERIFIED_PRE_CAP = dict(DECEMBER, make="65cd89968275", config="58ecc07ac8e2",
                        checks="635b11eec56d", pinned_source="verified")
COMPARABLE = (CURRENT, VERIFIED_PRE_CAP, DECEMBER)


def wall_seconds(row):
    if row.get("legacy_wall_seconds") is not None:
        return row["legacy_wall_seconds"]
    if row.get("wall_seconds") is not None:
        return row["wall_seconds"]
    if row.get("minutes") is not None:
        return row["minutes"] * 60


def comparable_duration(row):
    seconds = wall_seconds(row)
    limit = PINS["task_timeout"]
    if not isinstance(seconds, (int, float)) or not math.isfinite(seconds) or not 0 <= seconds <= limit:
        return False
    recorded_limits = [row.get(key) for key in ("task_timeout_seconds", "turn_timeout_seconds")]
    return not (row.get("timed_out") and any(isinstance(value, (int, float)) and value < limit
                                             for value in recorded_limits))


def read(path, default=None):
    if path.is_file():
        return json.loads(path.read_text())
    return default


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:16]


def runtime_digest(image):
    return image.rsplit("@", 1)[-1] if image else None


def campaign_version(record):
    version = dict(record.get("version") or {})
    if (record.get("manifest") or {}).get("omarchy_worktree"):
        version.setdefault("omarchy_worktree", record["manifest"]["omarchy_worktree"])
    for key in ("omarchy", "checks"):
        if isinstance(version.get(key), list) and len(version[key]) == 1:
            version[key] = version[key][0]
    return version


def campaigns(names=()):
    result_dir = Path(RESULTS)
    legacy = read(result_dir / "legacy-task-durations.json", {})
    folder = result_dir / "campaigns"
    paths = [folder / f"{name}.json" for name in names] if names else sorted(folder.glob("*.json"))
    for path in paths:
        if names or not path.name.startswith("smoke-"):
            record = json.loads(path.read_text())
            recovered = legacy.get(record["campaign"], {})
            archive = record.get("archive") or {}
            expected = archive.get("sha256")
            digest = recovered.get("archive_sha256")
            if digest and (expected is None or digest == expected):
                for row in record["rows"]:
                    run = row["run"].split("/", 1)[-1]
                    timing = recovered.get("runs", {}).get(run)
                    if timing and not row.get("task_timeout_seconds"):
                        if expected is None:
                            original = wall_seconds(row)
                            if original is None or abs(original - timing["turn_seconds"]) > .31:
                                continue
                            row["archive_matched_by_turn_duration"] = True
                        row["legacy_wall_seconds"] = timing["wall_seconds"]
            yield record


def voice_agent(meta):
    if route := meta.get("comparison_route"):
        return route
    spec = meta.get("spec") or ""
    if spec.startswith("agent:"):
        return spec.removeprefix("agent:")
    if spec.startswith("local:"):
        return "pi:" + spec.removeprefix("local:")
    if spec.startswith(("openrouter:", "fireworks:")):
        return spec
    return None


def voice_summaries():
    folder = Path(RESULTS) / "voice"
    paths = [("en", folder / "summary.json"), ("da", folder / "da/summary.json")]
    paths.extend((p.parent.parent.name, p) for p in sorted(folder.glob("*/tally/summary.json"))
                 if p.parent.parent.name not in ("heldout", "da"))
    paths.extend((p.parent.parent.name, p) for p in sorted(folder.glob("comparisons/*/*/summary.json")))
    # Smoke locales have only the dev split.
    for language, path in paths:
        summary = read(path, {})
        judges = {j.get("model") for j in summary.get("judges", {}).values()}
        valid = {"gpt-6.2-sol-high", "gemini-4-neon-high"} <= judges
        for tag, model in summary.get("models", {}).items():
            meta = model["meta"]
            agent = voice_agent(meta)
            if agent and meta.get("host") and meta.get("mode") != "router":
                yield language, agent, meta["host"], tag, {**model, "source": path.relative_to(RESULTS).as_posix()}, valid


def eligible_voice(model, valid, language, commit, cases_sha, fixtures_sha, reps, image=None):
    meta = model["meta"]
    return (valid and model["headline"] is not None and meta.get("omarchy_commit") == commit
            and meta.get("cases_sha") == cases_sha and meta.get("fixtures_sha") == fixtures_sha
            and model.get("locale", language) == language and not meta.get("asr")
            and (image is None or runtime_digest(meta.get("runtime_image")) == image)
            and meta.get("brain_tree_diff_sha256") is None and meta.get("reps", 0) >= reps)


def voice_fingerprint(locale, agent, voice):
    localized_pin = PINS["comparison"]["localized_voice_commit"]
    brain = localized_pin if locale != "en" or agent.startswith("agy:") else (voice.HERE / "brain.commit").read_text().strip()
    data = voice.CASES.read_bytes() if locale == "en" else json.dumps(voice.load_suite(locale), sort_keys=True).encode()
    reps = 3 if locale in ("en", "da") else 1
    return brain, hashlib.sha256(data).hexdigest()[:12], voice.fixtures_sha(), reps
