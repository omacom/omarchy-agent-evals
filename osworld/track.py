#!/usr/bin/env python3
"""Verify and freeze an OSWorld 2.1 subset, or tally recorded worker trials."""

import argparse
import ast
from collections import Counter, defaultdict
from hashlib import file_digest, sha256
import json
import math
from pathlib import Path
import re
from statistics import mean, median

from ports import ADAPTERS


RELEASE = "osworld-v2.1"
UPSTREAM_PINS = {
    "benchmark_commit": "3d778a3c9a34a079316f70df023b166700445792",
    "task_revision": "0a1aadad95aa79b00b3783e717d865089ab06e26",
    "asset_revision": "384b3834faba5700a7b589e6cc181490c9808949",
    "website_commit": "60c89fe6a8ed934668619d8d26132848239eb8ee",
}
TASK_MANIFEST_HASH = "c54d428329be5ca72742a6becd49ee83cf739df5dea429bba182e1f3f21badfb"
ASSET_MANIFEST_HASH = "a009e3ff72fe79e2e5657e50a4a1873ba6a4910f5c7572fb7cfa16c44b2299f0"
ASSET_COUNT = 1084
OFFLINE_LIST_HASH = "a14975fe0972530993d634d380ba574ecbd19b730d14716a392efe02faa62257"
TASK_IDS = {f"{number:03}" for number in range(1, 109)}
DOMAINS = {
    "chrome", "calc", "writer", "impress", "vscode", "gimp", "vlc", "thunderbird",
    "os-terminal", "multi-app", "other-desktop",
}
SEED = "20261216"
RESERVED_IDS = {"004", "014", "020"}
SELECTION = "eligible-offline-census"
MAX_STEPS = 500
MAX_SECONDS = 1800


def read_json(path):
    return json.loads(path.read_bytes())


def verify_tasks(manifest_path, task_dir):
    manifest = manifest_path.read_bytes()
    if sha256(manifest).hexdigest() != TASK_MANIFEST_HASH:
        raise ValueError("expected the official OSWorld 2.1 task hash manifest")
    files = json.loads(manifest)["files"]
    if set(files) != {f"task_{task_id}.py" for task_id in TASK_IDS}:
        raise ValueError("unexpected release task IDs")
    if set(files) != {path.name for path in task_dir.glob("task_*.py")}:
        raise ValueError("task directory must contain exactly the 108 release task files")
    for name, expected in sorted(files.items()):
        data = (task_dir / name).read_bytes()
        if len(data) != expected["size"] or sha256(data).hexdigest() != expected["sha256"]:
            raise ValueError(f"release hash mismatch for {name}")
    return TASK_IDS


def verify_assets(manifest_path, asset_dir, *, task_id=None):
    manifest = manifest_path.read_bytes()
    if sha256(manifest).hexdigest() != ASSET_MANIFEST_HASH:
        raise ValueError("expected the verified OSWorld 2.1 fixture checksum list")
    files = {}
    for line in manifest.decode().splitlines():
        digest, separator, path = line.partition("  assets/")
        relative = Path(path)
        if (not separator or not valid_hex(digest, 64) or not relative.parts
                or relative.is_absolute() or ".." in relative.parts or relative in files):
            raise ValueError("invalid fixture checksum entry")
        files[relative] = digest
    if len(files) != ASSET_COUNT:
        raise ValueError("unexpected fixture count")
    if not asset_dir.is_dir() or asset_dir.is_symlink():
        raise ValueError("expected a regular asset directory")
    if task_id is None:
        entries = list(asset_dir.rglob("*"))
    else:
        if task_id not in TASK_IDS:
            raise ValueError("unknown fixture task")
        task_folder = asset_dir / f"task_{task_id}"
        files = {path: digest for path, digest in files.items() if path.parts[0] == task_folder.name}
        if not files and not task_folder.exists() and not task_folder.is_symlink():
            return 0
        if not task_folder.is_dir() or task_folder.is_symlink():
            raise ValueError("expected a regular fixture directory")
        entries = list(task_folder.rglob("*"))
    if (any(path.is_symlink() or not (path.is_file() or path.is_dir()) for path in entries)
            or set(files) != {path.relative_to(asset_dir) for path in entries if path.is_file()}):
        raise ValueError("fixture directory must contain exactly the verified release files")
    for relative, expected in files.items():
        with (asset_dir / relative).open("rb") as fixture:
            if file_digest(fixture, "sha256").hexdigest() != expected:
                raise ValueError(f"release hash mismatch for fixture {relative}")
    return len(files)


def task_requirements(path, task_id):
    tree = ast.parse(path.read_bytes(), filename=path.name)
    task = next((node for node in tree.body if isinstance(node, ast.ClassDef)
                 and node.name == f"Task{task_id}"), None)
    if task is None:
        raise ValueError(f"missing task class for {task_id}")
    fields = {}
    for node in task.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            fields[node.target.id] = node.value
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    fields[target.id] = node.value

    setup_calls = set()
    evaluator_calls = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        receiver = node.func.value
        if isinstance(receiver, ast.Name) and receiver.id == "setup_controller":
            setup_calls.add(node.func.attr)
        if (isinstance(receiver, ast.Attribute) and receiver.attr in {"controller", "setup_controller"}
                and isinstance(receiver.value, ast.Name) and receiver.value.id == "env"):
            evaluator_calls.add(f"{receiver.attr}.{node.func.attr}")

    declared_apps = fields.get("related_apps")
    try:
        apps = ast.literal_eval(declared_apps) if declared_apps else []
    except (ValueError, TypeError):
        apps = None
    simulator = fields.get("user_simulator")
    proxy = fields.get("proxy")
    return {
        "id": task_id,
        "declared_apps": apps if isinstance(apps, list) and all(isinstance(app, str) for app in apps) else None,
        "setup_calls": sorted(setup_calls),
        "evaluator_controller_calls": sorted(evaluator_calls),
        "declares_user_simulator": simulator is not None and not (isinstance(simulator, ast.Constant) and not simulator.value),
        "declares_proxy": proxy is not None and not (isinstance(proxy, ast.Constant) and not proxy.value),
        "declares_multiphase": any((isinstance(base, ast.Name) and base.id == "MultiPhaseTask")
                                   or (isinstance(base, ast.Attribute) and base.attr == "MultiPhaseTask")
                                   for base in task.bases),
    }


def official_offline_ids(offline_list):
    offline_bytes = offline_list.read_bytes()
    if sha256(offline_bytes).hexdigest() != OFFLINE_LIST_HASH:
        raise ValueError("expected the official OSWorld 2.1 offline list")
    offline_ids = json.loads(offline_bytes)["tasks"]
    offline = set(offline_ids)
    if len(offline_ids) != 82 or len(offline) != 82 or not offline <= TASK_IDS:
        raise ValueError("unexpected OSWorld 2.1 offline task IDs")
    return offline


def inventory(manifest, task_dir, offline_list):
    ids = verify_tasks(manifest, task_dir)
    offline = official_offline_ids(offline_list)
    return {"release": RELEASE, "tasks": [
        {**task_requirements(task_dir / f"task_{task_id}.py", task_id), "official_offline": task_id in offline}
        for task_id in sorted(ids)
    ]}


def classify(rows):
    if not isinstance(rows, list) or {row["id"] for row in rows} != TASK_IDS or len(rows) != len(TASK_IDS):
        raise ValueError("classify every release task exactly once")
    for row in rows:
        if set(row) != {"id", "domain", "infeasible", "port", "reason", "equivalence_evidence_sha256"}:
            raise ValueError(f"unexpected classification fields for {row['id']}")
        if (row["domain"] not in DOMAINS
                or type(row["infeasible"]) is not bool or not isinstance(row["reason"], str)
                or row["port"] not in {"unchanged", "adapted", "excluded"}
                or (row["port"] != "unchanged" and not row["reason"].strip())):
            raise ValueError(f"invalid classification for {row['id']}")
        if not valid_hex(row["equivalence_evidence_sha256"], 64):
            raise ValueError(f"missing or invalid port review evidence hash for {row['id']}")
        if row["id"] in RESERVED_IDS and row["port"] != "excluded":
            raise ValueError(f"task {row['id']} is reserved for qualification")
    return sorted(rows, key=lambda row: row["id"])


def select_tasks(rows):
    eligible = [row["id"] for row in rows if row["port"] != "excluded"]
    if not eligible:
        raise ValueError("no equivalent tasks to register")
    return sorted(eligible, key=lambda task_id: sha256(f"{SEED}/{task_id}".encode()).digest())


def adapter_digest():
    root = Path(__file__).resolve().parent
    scripts = sorted({root / "prepare-worker", root / "site-images.json",
                      *(path for path in root.glob("*.py") if not path.name.startswith("test_"))})
    manifest = [(path.name, sha256(path.read_bytes()).hexdigest()) for path in scripts]
    return sha256(json.dumps(manifest, separators=(",", ":")).encode()).hexdigest()


def qualification_digest():
    return sha256(Path(__file__).with_name("census-qualification.md").read_bytes()).hexdigest()


def freeze(manifest, task_dir, asset_manifest, asset_dir, offline_list, classification):
    verify_tasks(manifest, task_dir)
    offline = official_offline_ids(offline_list)
    rows = classify(read_json(classification))
    evidence_digest = qualification_digest()
    if any(row["equivalence_evidence_sha256"] != evidence_digest for row in rows):
        raise ValueError("The screening decisions must name the exact reviewed qualification record")
    selected = select_tasks(rows)
    if not set(selected) <= offline:
        raise ValueError("eligible tasks must belong to the official offline subset")
    root = Path(__file__).resolve().parent
    if unsupported := {task_id for task_id in selected if not (root / ADAPTERS.get(task_id, "missing")).is_file()}:
        raise ValueError(f"missing worker adapters for {', '.join(sorted(unsupported))}")
    for task_id in selected:
        verify_assets(asset_manifest, asset_dir, task_id=task_id)
    return {"release": RELEASE, "pins": UPSTREAM_PINS, "seed": SEED, "selection": SELECTION,
            "official_offline_sha256": OFFLINE_LIST_HASH, "task_hash_manifest": TASK_MANIFEST_HASH,
            "asset_manifest_sha256": ASSET_MANIFEST_HASH,
            "adapter_sha256": adapter_digest(),
            "equivalence_sha256": evidence_digest,
            "max_steps": MAX_STEPS, "max_seconds": MAX_SECONDS, "classification": rows, "selected": selected}


def wilson(successes, total):
    if not total:
        return None
    z = 1.95996398454
    p = successes / total
    scale = 1 + z ** 2 / total
    center = (p + z ** 2 / (2 * total)) / scale
    half_width = z * math.sqrt(p * (1 - p) / total + z ** 2 / (4 * total ** 2)) / scale
    return [max(0, center - half_width), min(1, center + half_width)]


def bounded_mean_interval(values):
    center = mean(values)
    radius = math.sqrt(math.log(40) / (2 * len(values)))
    return [max(0, center - radius), min(1, center + radius)]


def within(value, ceiling):
    return type(value) in (int, float) and 0 <= value <= ceiling


def valid_hex(value, length):
    return isinstance(value, str) and len(value) == length and re.fullmatch("[0-9a-f]+", value)


def verify_artifact(path, expected_hash):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected_hash:
        raise ValueError(f"artifact hash mismatch for {path}")
    return data


def check_trial(trial, directory, registered_adapter):
    result_path = directory / "result.txt"
    if "reward" in trial:
        raise ValueError("store evaluator output in result.txt")
    if trial["status"] in {"infrastructure", "provider-limit"}:
        if result_path.exists():
            raise ValueError("an unscored attempt has evaluator output")
        verify_artifact(directory / "attempt.log", trial["artifact_sha256"])
        return trial
    if trial["status"] != "scored":
        raise ValueError("expected scored, infrastructure, or provider-limit")
    reward = float(verify_artifact(result_path, trial["artifact_sha256"]))
    latencies = trial["see_to_act_seconds"]
    if (not within(reward, 1) or not within(trial["elapsed_seconds"], MAX_SECONDS) or trial["elapsed_seconds"] == 0
            or trial["adapter_sha256"] != registered_adapter or trial["outcome"] not in {"completed", "timeout"}
            or not within(trial["raw_elapsed_seconds"], MAX_SECONDS + 2)
            or trial["elapsed_seconds"] != min(trial["raw_elapsed_seconds"], MAX_SECONDS)
            or type(trial["mcp_calls"]) is not int or trial["steps"] != min(trial["mcp_calls"], MAX_STEPS)
            or type(trial["steps"]) is not int or not within(trial["steps"], MAX_STEPS)
            or type(trial["actions"]) is not int or trial["actions"] < 0
            or not isinstance(latencies, list) or len(latencies) > trial["actions"]
            or any(not within(seconds, trial["elapsed_seconds"]) for seconds in latencies)):
        raise ValueError(f"invalid score or telemetry for {trial['id']}")
    return {**trial, "reward": reward}


def summarize(ids, records):
    attempts = [trial for task_id in ids for trial in records.get(task_id, [])]
    scored = [trial for trial in attempts if trial["status"] == "scored"]
    rewards = [trial["reward"] for trial in scored]
    passes = rewards.count(1)
    complete = bool(ids) and len(scored) == len(ids)
    return {
        "planned": len(ids), "missing": sum(task_id not in records for task_id in ids), "complete": complete,
        "scored": len(scored), "unscored": dict(Counter(t["status"] for t in attempts if t["status"] != "scored")),
        "passes": passes, "success_rate": passes / len(scored) if complete else None,
        "wilson_95": wilson(passes, len(scored)) if complete else None,
        "mean_partial_reward": mean(rewards) if complete else None,
        "partial_reward_hoeffding_95": bounded_mean_interval(rewards) if complete else None,
        "minutes": distribution([trial["elapsed_seconds"] / 60 for trial in scored]),
        "steps": distribution([trial["steps"] for trial in scored]),
        "actions": sum(trial["actions"] for trial in scored),
        "see_to_act_seconds": distribution([t for trial in scored for t in trial["see_to_act_seconds"]]),
    }


def distribution(values):
    return {"count": len(values), "mean": mean(values) if values else None,
            "median": median(values) if values else None}


def tally(frozen_path, evidence_path, registered_sha256):
    frozen_bytes = frozen_path.read_bytes()
    frozen = json.loads(frozen_bytes)
    evidence = read_json(evidence_path)
    if (frozen["release"] != RELEASE or frozen["pins"] != UPSTREAM_PINS or frozen["seed"] != SEED
            or frozen["selection"] != SELECTION or frozen["official_offline_sha256"] != OFFLINE_LIST_HASH
            or frozen["max_steps"] != MAX_STEPS or frozen["max_seconds"] != MAX_SECONDS
            or frozen["task_hash_manifest"] != TASK_MANIFEST_HASH
            or frozen["asset_manifest_sha256"] != ASSET_MANIFEST_HASH
            or evidence["subset_sha256"] != registered_sha256
            or registered_sha256 != sha256(frozen_bytes).hexdigest()):
        raise ValueError("evidence does not match the frozen OSWorld 2.1 subset and budget")
    provenance = evidence["provenance"]
    worker_hashes = ("worker_image_sha256", "packages_sha256", "adapter_sha256")
    if (set(provenance) != {*UPSTREAM_PINS, "omarchy_commit", "asset_manifest_sha256", *worker_hashes}
            or any(provenance.get(key) != value for key, value in UPSTREAM_PINS.items())
            or provenance["asset_manifest_sha256"] != ASSET_MANIFEST_HASH
            or provenance.get("adapter_sha256") != frozen["adapter_sha256"]
            or not valid_hex(provenance.get("omarchy_commit"), 40)
            or any(not valid_hex(provenance.get(key), 64) for key in worker_hashes)):
        raise ValueError("evidence is missing release, worker, or port provenance")
    rows = classify(frozen["classification"])
    if any(row["equivalence_evidence_sha256"] != frozen["equivalence_sha256"] for row in rows):
        raise ValueError("The classification evidence does not match the registered qualification record")
    if frozen["selected"] != select_tasks(rows):
        raise ValueError("frozen subset differs from the eligible census")
    classification = {row["id"]: row for row in rows}
    selected = set(frozen["selected"])
    attempt_root = evidence_path.parent / "attempts"
    records = defaultdict(list)
    accounted = set()
    for trial in evidence["trials"]:
        task_id = trial["id"]
        if task_id not in selected or (records[task_id] and records[task_id][-1]["status"] == "scored"):
            raise ValueError(f"unexpected task or repeat after a score for {task_id}")
        directory = attempt_root / task_id / str(len(records[task_id]) + 1)
        records[task_id].append(check_trial(trial, directory, frozen["adapter_sha256"]))
        accounted.add(directory)
    if any(path.is_dir() and path not in accounted for path in attempt_root.glob("*/*")):
        raise ValueError("some saved attempt directories are absent from the evidence index")

    domains = defaultdict(set)
    for task_id in selected:
        domains[classification[task_id]["domain"]].add(task_id)
    return {"release": RELEASE, "subset_sha256": evidence["subset_sha256"],
            "contestant": evidence["contestant"], "arm": evidence["arm"],
            "provenance": provenance, "evaluator_attestation": "requires independent runner review",
            "overall": summarize(sorted(selected), records),
            "domains": {domain: summarize(sorted(ids), records) for domain, ids in sorted(domains.items())}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    preflight = commands.add_parser("verify-tasks", help="check all 108 task hashes without importing task code")
    assets_parser = commands.add_parser("verify-assets", help="check the complete pinned fixture snapshot")
    assets_parser.add_argument("manifest", type=Path)
    assets_parser.add_argument("asset_dir", type=Path)
    inventory_parser = commands.add_parser("inventory", help="read declared task requirements without importing task code")
    freeze_parser = commands.add_parser("freeze", help="register every equivalent offline task before running")
    for command in (preflight, inventory_parser, freeze_parser):
        command.add_argument("manifest", type=Path)
        command.add_argument("task_dir", type=Path)
    inventory_parser.add_argument("offline_list", type=Path)
    freeze_parser.add_argument("asset_manifest", type=Path)
    freeze_parser.add_argument("asset_dir", type=Path)
    freeze_parser.add_argument("offline_list", type=Path)
    freeze_parser.add_argument("classification", type=Path)
    tally_parser = commands.add_parser("tally", help="summarize scored results and show unscored coverage")
    tally_parser.add_argument("subset", type=Path)
    tally_parser.add_argument("evidence", type=Path)
    tally_parser.add_argument("--registered-sha256", required=True)
    args = parser.parse_args()

    try:
        if args.command == "verify-tasks":
            ids = verify_tasks(args.manifest, args.task_dir)
            result = {"release": RELEASE, "verified_tasks": len(ids)}
        elif args.command == "verify-assets":
            result = {"release": RELEASE, "verified_assets": verify_assets(args.manifest, args.asset_dir)}
        elif args.command == "inventory":
            result = inventory(args.manifest, args.task_dir, args.offline_list)
        elif args.command == "freeze":
            result = freeze(args.manifest, args.task_dir, args.asset_manifest, args.asset_dir, args.offline_list,
                            args.classification)
        else:
            result = tally(args.subset, args.evidence, args.registered_sha256)
    except (OSError, SyntaxError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"osworld: {error}\n")
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
