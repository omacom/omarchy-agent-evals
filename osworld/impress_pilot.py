"""Run and score the preregistered local Impress pilot on its isolated worker."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

from actor import Actor, HOME
from control_inputs import desktop_lock, private_root, verified_path, verify_inputs
from office_control import DOCUMENTS
from pilot_metrics import summarize
from track import MAX_SECONDS


TASK = "004"
PROMPT_SHA256 = "25489843575fdfa54a1a3a626ed76848a7be83cedc72c097c8d640197c249202"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("relay_port", type=int)
    parser.add_argument("model")
    parser.add_argument("context", type=int)
    parser.add_argument("max_output", type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument("--arm", choices=("quattro", "skydive"), required=True)
    parser.add_argument("--seconds", type=int, default=MAX_SECONDS)
    args = parser.parse_args()
    os.umask(0o077)
    prompt = sys.stdin.buffer.read(65_537)
    if len(prompt) > 65_536 or sha256(prompt).hexdigest() != PROMPT_SHA256:
        parser.error("Use the protected prompt from the pilot registration")
    if not 0 < args.seconds <= MAX_SECONDS:
        parser.error("The wall budget must be between 1 and 1800 seconds")
    if args.model != "osworld-mock" and (not args.model.startswith("qwen4-35b-a3b-") or args.seconds != MAX_SECONDS):
        parser.error("Use the registered Qwen4 model family and the 30-minute wall budget")

    root = private_root()
    args.output = verified_path(root / "evidence", args.output)
    args.release_code = root / "public/release"
    args.task_files = root / "input/tasks"
    args.assets = root / "input/assets"
    verify_inputs(args, TASK)
    actor = Actor()
    name, = DOCUMENTS[TASK][1]
    fixture = args.assets / f"task_{TASK}" / DOCUMENTS[TASK][1][name][0]
    with desktop_lock(root):
        if actor.read_file(HOME / "Desktop" / name) != fixture.read_bytes():
            raise ValueError("The starting Impress deck differs from the verified fixture")
    evaluator = verified_path(root, root / "public/build/.venv/bin") / "python"
    scripts = Path(__file__).resolve().parent
    args.output.mkdir(mode=0o700)
    attempt = args.output / "agent"
    events = args.output / "pi.jsonl"
    with events.open("xb") as stdout, (args.output / "pi.stderr").open("xb") as stderr:
        result = subprocess.run(
            [sys.executable, str(scripts / "pi_route.py"), str(args.relay_port), args.model,
             str(args.context), str(args.max_output), str(attempt), "--seconds", str(args.seconds)],
            input=prompt, stdout=stdout, stderr=stderr, check=False,
        )

    turns = []
    with events.open() as stream:
        for line in stream:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                if result.returncode == 124 and not line.endswith("\n"):
                    break
                raise
            if event.get("type") == "message_end" and event["message"].get("role") == "assistant":
                turns.append(event["message"].get("stopReason"))
    final_reason = turns[-1] if turns else None
    (args.output / "transport.json").write_text(json.dumps({
        "exit_status": result.returncode, "stop_reason": final_reason, "completed_assistant_messages": len(turns),
        "prompt_sha256": PROMPT_SHA256, "wall_cap_seconds": args.seconds, "model": args.model, "arm": args.arm,
        "context": args.context, "max_output": args.max_output,
    }, indent=2) + "\n")
    if result.returncode != 124 and (result.returncode != 0 or final_reason not in {"stop", "length"}):
        raise RuntimeError("Pi did not complete. Retain the private attempt logs for review before retrying.")

    score = args.output / "score"
    tool_log = verified_path(root, attempt / "tools.jsonl").read_bytes()
    if not tool_log or json.loads(tool_log.splitlines()[-1]).get("event") != "finish":
        raise RuntimeError("The desktop gate did not finish before scoring")
    subprocess.run([str(evaluator), str(scripts / "office_control.py"), "score", str(args.release_code),
                    str(args.task_files), str(args.assets), str(score), "--task", TASK], check=True)
    metrics = summarize(tool_log, (score / "result.txt").read_bytes())
    (args.output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")


if __name__ == "__main__":
    main()
