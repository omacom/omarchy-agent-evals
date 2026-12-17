"""Summarize a finished native desktop pilot from the worker's protected evidence."""

import argparse
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path

from control_inputs import private_root, verified_path
from native_desktop import ACTIONS, BROWSER_ACTIONS
from track import MAX_SECONDS, distribution, within


def summarize(log, result, *, require_observation=True):
    events = [json.loads(line) for line in log.splitlines()]
    finishes = [event for event in events if event["event"] == "finish"]
    observations = [event for event in events if event["event"] == "observation"]
    if len(finishes) != 1 or finishes[0] is not events[-1] or (require_observation and not observations):
        raise ValueError("Require the completed native tool log and at least one observation")
    elapsed = finishes[0]["received"] - observations[0]["sent"] if observations else None
    actions = [event for event in events if event["event"] == "tool"
               and event["verb"] in (BROWSER_ACTIONS if event.get("route") == "browser" else ACTIONS)]
    latencies = [event["see_to_act_seconds"] for event in actions if event["see_to_act_seconds"] is not None]
    calls = finishes[0]["calls"]
    reward = float(result)
    if ((elapsed is not None and (not isfinite(elapsed) or elapsed <= 0)) or type(calls) is not int
            or calls < len(actions) or not within(reward, 1)
            or any(elapsed is None or not within(latency, elapsed) for latency in latencies)):
        raise ValueError("Invalid native tool telemetry or original evaluator reward")
    return {
        "reward": reward,
        "elapsed_seconds": elapsed,
        "within_wall_budget": elapsed is None or elapsed <= MAX_SECONDS,
        "mcp_calls": calls,
        "attempted_actions": len(actions),
        "see_to_act_seconds": distribution(latencies),
        "tools_sha256": sha256(log).hexdigest(),
        "evaluator_sha256": sha256(result).hexdigest(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tools_jsonl", type=Path)
    parser.add_argument("result_txt", type=Path)
    args = parser.parse_args()
    root = private_root()
    log = verified_path(root, args.tools_jsonl).read_bytes()
    result = verified_path(root, args.result_txt).read_bytes()
    print(json.dumps(summarize(log, result), indent=2))


if __name__ == "__main__":
    main()
