"""Set up and score one registered OSWorld trial on a disposable worker."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.parse import urlsplit

from actor import Actor, OMARCHY
from client_outcome import client_outcome
from control_inputs import desktop_lock, private_root, task_environment, verified_path, verify_inputs
from pilot_metrics import summarize
from ports import ADAPTERS, SITES, WEBSITE_ONLY
from quiesce import stopped
from track import MAX_SECONDS, MAX_STEPS, SELECTION, UPSTREAM_PINS, adapter_digest, classify, qualification_digest, select_tasks


INSTRUCTION = "Use only the Omarchy desktop MCP tool. This is an offline benchmark with synthetic fixtures. " \
              "Work through the assigned applications and their visible interfaces. " \
              "Use help for tool syntax. End with finish DONE when complete or finish FAIL when unable to complete.\n\n"
SITE_SERVICES = {
    "formcraft.localhost": {"formcraft_web_frontend", "formcraft_web_backend"},
    "cloudcrm.localhost": {"cloudcrm_web_frontend", "cloudcrm_web_backend"},
    "teamchat.localhost": {"teamchat_web_frontend", "teamchat_web_backend"},
    "mailhub.localhost": {"mailhub_web_frontend", "mailhub_web_backend"},
    "calendar.localhost": {"calendar_web"},
    "reviewsphere.localhost": {"reviewsphere"},
}


def registered_task(manifest, digest, task_id):
    data = manifest.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError("The subset must match its registered SHA-256")
    frozen = json.loads(data)
    if (frozen["selection"] != SELECTION or frozen["adapter_sha256"] != adapter_digest()
            or frozen["equivalence_sha256"] != qualification_digest()
            or frozen["selected"] != select_tasks(classify(frozen["classification"]))
            or task_id not in frozen["selected"] or task_id not in ADAPTERS):
        raise ValueError("Use a task with a registered worker adapter")


def deployed_sites(task_id, actor):
    hosts = SITES.get(task_id, ())
    if not hosts:
        return {}
    pin = json.loads(Path(__file__).with_name("site-images.json").read_bytes())
    if pin["source_commit"] != UPSTREAM_PINS["website_commit"]:
        raise ValueError("Use images built from the pinned mock-site source")
    services = {"caddy", *(service for host in hosts for service in SITE_SERVICES[host])}
    docker = ["/usr/bin/sudo", "-n", "/usr/bin/docker"]
    containers = subprocess.check_output([*docker, "ps", "-q", "--filter",
                                          "label=com.docker.compose.project=osworld-census"], text=True).split()
    if not containers or any(not re.fullmatch(r"[0-9a-f]{12,64}", value) for value in containers):
        raise ValueError("Deploy the task's pinned mock-site containers")
    fmt = '{{index .Config.Labels "com.docker.compose.service"}} {{.Image}} {{.State.Pid}}'
    images = {}
    for entry in subprocess.check_output([*docker, "inspect", "--format", fmt, *containers], text=True).splitlines():
        service, digest, pid = entry.split()
        if service not in services:
            continue
        if service in images or digest != pin["images"][service] or int(pid) <= 1:
            raise ValueError(f"The worker does not serve the pinned {service} image")
        status = Path(f"/proc/{int(pid)}/status").read_text().splitlines()
        uids = next(line.split()[1:] for line in status if line.startswith("Uid:"))
        if str(actor.uid) in uids:
            raise ValueError("The graphical actor must not own a mock-site backend")
        images[service] = digest
    if images.keys() != services:
        raise ValueError("The task's pinned mock-site deployment is incomplete")
    return images


def run_adapter(args, operation, output):
    adapter = ADAPTERS[args.task]
    command = [sys.executable, str(Path(__file__).with_name(adapter)), operation, str(args.release_code),
               str(args.task_files), str(args.assets), str(output), "--task", args.task]
    if adapter == "site_control.py":
        if operation == "score":
            command += ["--setup-dir", str(args.attempt / "setup")]
        else:
            command += ["--browser-seed", str(args.attempt / "browser-start.json")]
    subprocess.run(command, check=True)


def secure_actor(actor):
    rules = (
        "table inet osworld_offline {\n"
        "  chain output {\n"
        "    type filter hook output priority 0;\n"
        f"    meta skuid {actor.uid} oifname != \"lo\" reject\n"
        "  }\n"
        "}\n"
    )
    subprocess.run(["/usr/bin/sudo", "-n", "/usr/bin/nft", "-f", "-"], check=True, input=rules, text=True)


def setup(args, root):
    args.attempt.mkdir(mode=0o700)
    actor = Actor()
    secure_actor(actor)
    hosts = SITES.get(args.task, ())
    if hosts:
        os.environ["WEBSITE_HOST_SUFFIX"] = "localhost"
    with desktop_lock(root):
        with (root / "registered-attempt").open("x") as stream:
            stream.write(f"{args.attempt.relative_to(root)}\n")
        _, task = task_environment(args, args.task)
        instruction = task["instruction"]
        if not isinstance(instruction, str) or not instruction.strip():
            raise ValueError("The registered task has no instruction")
        (args.attempt / "prompt.txt").write_text(INSTRUCTION + instruction + "\n")
        snapshot = subprocess.check_output(["/usr/bin/pacman", "-Q"])
        (args.attempt / "packages.txt").write_bytes(snapshot)
        (args.attempt / "site-images.json").write_text(json.dumps(deployed_sites(args.task, actor), sort_keys=True))
        (args.attempt / "browser-hosts.json").write_text(json.dumps(hosts))
        (args.attempt / "quiesce-mode").write_text("network" if args.task in WEBSITE_ONLY else "desktop")
    run_adapter(args, "setup", args.attempt / "setup")
    if hosts:
        with desktop_lock(root):
            urls = json.loads((args.attempt / "browser-start.json").read_bytes())
            if not urls or any(urlsplit(url).netloc not in hosts for url in urls):
                raise ValueError("The original setup did not open the assigned offline sites")
            for index, url in enumerate(urls):
                flags = ["--new-tab"] if index else []
                actor.trial_command([str(OMARCHY / "bin/omarchy-agent-browser"), "open", url, "--json", *flags])

            # The scorer reads the seeded backend state directly. Only setup needs Chrome's debugging ports.
            subprocess.run(["/usr/bin/sudo", "-n", "/usr/bin/nft", "add", "rule", "inet", "osworld_offline",
                            "output", "meta", "skuid", str(actor.uid), "tcp", "dport", "{1337,9222}", "reject"],
                           check=True)
    (args.attempt / "ready").touch(exist_ok=False)


def score(args, root):
    client_log = verified_path(root, args.attempt / "client.jsonl")
    outcome = client_outcome(client_log, args.client, args.client_exit)
    (args.attempt / "outcome.json").write_text(json.dumps(outcome, indent=2) + "\n")
    if outcome["outcome"] not in {"completed", "timeout"}:
        summary = json.dumps(outcome, indent=2).encode() + b"\n"
        (args.attempt / "attempt.log").write_bytes(summary)
        record = {"id": args.task, "status": outcome["outcome"], "artifact_sha256": sha256(summary).hexdigest()}
        (args.attempt / "trial.json").write_text(json.dumps(record, indent=2) + "\n")
        return

    log = verified_path(root, args.attempt / "tools.jsonl").read_bytes()
    events = [json.loads(line) for line in log.splitlines()]
    if not events or events[-1].get("event") != "finish" or events[-1].get("quiesced") is not True:
        raise ValueError("The protected desktop gate must finish before scoring")
    if not any(event["event"] == "tools_list" for event in events):
        raise ValueError("The contestant did not connect to the registered tool")
    start = float((args.attempt / "started").read_text())
    end = next(event for event in events if event["event"] in {"terminal", "step-limit", "finish"})
    elapsed = end["received"] - start
    wall = min(MAX_SECONDS, elapsed)
    if not 0 < elapsed <= MAX_SECONDS + 2:
        raise ValueError("The finished tool trace falls outside the registered wall-clock window")
    if subprocess.check_output(["/usr/bin/pacman", "-Q"]) != (args.attempt / "packages.txt").read_bytes():
        raise ValueError("Worker packages changed during the trial")

    output = args.attempt / "score"
    mode = (args.attempt / "quiesce-mode").read_text()
    if mode == "desktop":
        os.environ["OSWORLD_FROZEN_DESKTOP"] = "1"
    actor = Actor()
    if not stopped(actor, mode):
        raise ValueError("The worker's scoring state is no longer sealed")
    site_images = deployed_sites(args.task, actor)
    if site_images != json.loads((args.attempt / "site-images.json").read_bytes()):
        raise ValueError("The mock-site deployment changed during the trial")
    run_adapter(args, "score", output)
    result = (output / "result.txt").read_bytes()
    metrics = summarize(log, result, require_observation=False)
    latencies = [event["see_to_act_seconds"] for event in events
                 if event.get("see_to_act_seconds") is not None]
    record = {"id": args.task, "status": "scored", "artifact_sha256": metrics["evaluator_sha256"],
              "elapsed_seconds": wall, "steps": min(MAX_STEPS, metrics["mcp_calls"]),
              "actions": metrics["attempted_actions"], "see_to_act_seconds": latencies,
              "raw_elapsed_seconds": elapsed, "mcp_calls": metrics["mcp_calls"],
              "outcome": outcome["outcome"], "adapter_sha256": adapter_digest(),
              "packages_sha256": sha256((args.attempt / "packages.txt").read_bytes()).hexdigest(),
              "site_images": site_images}
    (args.attempt / "result.txt").write_bytes(result)
    (args.attempt / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    (args.attempt / "trial.json").write_text(json.dumps(record, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("setup", "start", "score"))
    parser.add_argument("task", choices=ADAPTERS)
    parser.add_argument("subset_sha256")
    parser.add_argument("attempt", type=Path)
    parser.add_argument("--client", choices=("sol", "fable", "qwen"))
    parser.add_argument("--client-exit", type=int)
    args = parser.parse_args()
    os.umask(0o077)
    root = private_root()
    args.attempt = verified_path(root / "evidence", args.attempt)
    registered_task(verified_path(root, root / "subset.json"), args.subset_sha256, args.task)
    args.release_code = root / "public/release"
    args.task_files = root / "input/tasks"
    args.assets = root / "input/assets"
    args.output = args.attempt / "instruction"
    verify_inputs(args, args.task)
    if args.operation == "setup":
        setup(args, root)
    else:
        if (root / "registered-attempt").read_text().strip() != str(args.attempt.relative_to(root)):
            raise ValueError("Use the only attempt provisioned for this worker")
        if not (args.attempt / "ready").is_file():
            raise ValueError("The original setup must finish before a contestant starts")
        if args.operation == "start":
            with desktop_lock(root), (args.attempt / "started").open("x") as stream:
                stream.write(f"{time.monotonic()}\n")
        else:
            if args.client is None or args.client_exit is None:
                parser.error("Score requires the client identity and recorded exit status")
            score(args, root)


if __name__ == "__main__":
    main()
