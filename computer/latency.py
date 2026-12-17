"""Measure worker-observed action delays on the monotonic clock shared with the gate."""

import json
from statistics import median


OBSERVATIONS = {"windows", "tabs", "controls", "read", "screenshot"}
ACTIONS = {"press", "type", "key", "sequence", "click", "click-at", "move", "scroll", "drag",
           "open", "back", "forward", "reload", "tab", "download", "dialog"}


def summarize(path, started_ns: int) -> dict:
    first, last_observed = None, None
    samples = []
    if not path.exists():
        return None
    with path.open() as log:
        rows = sorted((json.loads(line) for line in log), key=lambda row: row.get("started_ns", 0))
    timed = False
    for row in rows:
        start, finish = row.get("started_ns"), row.get("finished_ns")
        if start is None or finish is None or start < started_ns:
            continue
        timed = True
        if row["exit"] != 0:
            continue
        if row["verb"] in ACTIONS:
            if first is None:
                first = (start - started_ns) / 1e6
            if last_observed is not None and start >= last_observed:
                samples.append(round((start - last_observed) / 1e6, 2))
                last_observed = None
        if row["verb"] in OBSERVATIONS:
            last_observed = finish
    if not timed:
        return None
    return {"first_action_ms": None if first is None else round(first, 2),
            "see_to_act_ms": samples, "median_see_to_act_ms": round(median(samples), 2) if samples else None}
