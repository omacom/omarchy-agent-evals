"""Render the local serving matrix from the same records as the leaderboard."""
import statistics
import tomllib
from collections import Counter, defaultdict
from pathlib import Path

from common import PINS
from compare_records import runtime_digest, wall_seconds
from leaderboard import (CATEGORIES, RULES, computer_order, make_scores, make_track_rows,
                         score, scored_quality, serving_host, voice_category, weighted)


def measurement_sources(results, entry):
    sources = entry.get("measurement", [])
    if isinstance(sources, str):
        sources = [sources]
    if ("short_tok_s" in entry or "peak_memory" in entry) and not sources:
        raise ValueError(f"Local matrix measurement source is missing for {entry['recipe']} on {entry['machine']}")
    for name in sources:
        path = results / name
        if not path.resolve().is_relative_to(results.resolve()) or not path.is_file():
            raise ValueError(f"Missing local matrix measurement: {name}")
        if path.suffix == ".toml":
            measurement = tomllib.loads(path.read_text())
            identity = (measurement["recipe"], runtime_digest(measurement["image"]), measurement["ctx"])
            if identity != (entry["recipe"], runtime_digest(entry.get("runtime_digest")), entry["context"]):
                raise ValueError(f"Local matrix measurement does not match the recipe, image or context: {name}")
            if "short_tok_s" in entry and measurement["short"]["decode_tok_s"] != entry["short_tok_s"]:
                raise ValueError(f"Local matrix throughput does not match the measurement: {name}")
            peak = measurement.get("memory", {}).get("peak_gpu_gib")
            if peak is not None and "peak_memory" in entry and entry["peak_memory"] != f"{peak:g} GiB GPU":
                raise ValueError(f"Local matrix GPU memory does not match the measurement: {name}")
    return sources


def local_matrix(results, groups, voice, desktop):
    manifest = results / "local-matrix.toml"
    if not manifest.is_file():
        return
    plan = tomllib.loads(manifest.read_text())
    counts = Counter((r["machine"], r["recipe"], r.get("runtime_digest")) for r in plan["rows"])
    identities = set()
    rows = []
    for entry in plan["rows"]:
        key = (entry["machine"], entry["recipe"], entry.get("runtime_digest"), entry["context"])
        if key in identities:
            raise ValueError(f"Duplicate local matrix row: {key}")
        identities.add(key)
        sources = measurement_sources(results, entry)
        rows.append({**matrix_row(entry, groups, voice, desktop, counts[key[:3]] == 1), "measurements": sources})
    rows.sort(key=lambda row: (
        row["adjusted"] is None, -(row["adjusted"] or 0), -(row["quality"] or 0),
        -row["count"], row["machine"], row["recipe"], row["context"], row.get("runtime_digest") or "",
    ))
    (results / "local.md").write_text(render_local(plan, rows))


def matrix_row(entry, groups, voice, desktop, unique_context):
    agent = "pi:" + entry["recipe"]
    host = entry["machine"]
    image = runtime_digest(entry.get("runtime_digest"))
    context = entry["context"]

    def matches_context(observed):
        return observed == context or (observed is None and unique_context)

    cohort = defaultdict(dict)
    languages = defaultdict(list)
    trials = []
    if image:
        for (route, machine, checks, digest), records in groups.items():
            if (route, serving_host(machine), digest) == (agent, host, image):
                for row in records:
                    if matches_context((row["provenance"].get("local") or {}).get("ctx")):
                        previous = cohort[(agent, host, checks, image)].get(row["run"])
                        if previous is None or previous["score"] is None:
                            cohort[(agent, host, checks, image)][row["run"]] = row
        for (route, machine), records in voice.items():
            if (route, serving_host(machine)) == (agent, host):
                languages["en"].extend(row for row in records.get("en", ())
                                       if matches_context(row["meta"].get("runtime_context")))
        trials = [row for (route, machine, digest, observed_context), row in desktop.items()
                  if (route, serving_host(machine), digest) == (agent, host, image)
                  and matches_context(observed_context)]

    make_groups = {key: list(records.values()) for key, records in cohort.items()}
    scores = make_scores(agent, host, make_groups, image)
    scores["voice"] = voice_category(languages, (), image)["parts"]["en"]
    scores["computer"] = max(trials, key=computer_order, default=score(None, None, "No matching computer cohort"))
    qualities = {key: scored_quality(scores[key]) for key in CATEGORIES}
    adjusted = {key: scores[key]["combined"] for key in CATEGORIES}
    make_times = [seconds / 60 for track in ("game", "plugin", "app")
                  for row in make_track_rows(agent, host, make_groups, image, track)[1]
                  if (seconds := wall_seconds(row)) is not None]
    computer_times = [row["seconds"] for row in scores["computer"].get("records", ()) if "seconds" in row]
    return {
        **entry, "scores": scores,
        "quality": weighted(qualities, RULES["weights"]),
        "adjusted": weighted(adjusted, RULES["weights"]),
        "count": sum(value is not None for value in adjusted.values()),
        "make_minutes": statistics.median(make_times) if make_times else None,
        "computer_seconds": statistics.median(computer_times) if computer_times else None,
    }


def render_local(plan, rows):
    def number(value):
        return "–" if value is None else f"{value:.1f}"

    def table_row(values):
        return "| " + " | ".join(str(value).replace("|", "&#124;").replace("\n", " ") for value in values) + " |"

    labels = ["Rank", "Model · quant", "Recipe · context", "Serving machine", "Hardware held", "Overall adjusted",
              "Overall quality", "Scored", *CATEGORIES.values(), "Short tok/s", "First clause p50 (s)",
              "Make median (min)", "Computer median (s)", "Peak memory", "Missing", "Notes", "Sources"]
    lines = [
        "# Omarchy agent evals: local model matrix", "",
        "Each category shows quality / speed / adjusted on a 0–100 scale. Adjusted scores use 75% quality and 25% speed at the leaderboard's absolute thresholds. Overall is the mean across six categories. A row needs all six adjusted scores to rank. Incomplete rows are listed by coverage.", "",
        "Rows match the serving host, recipe and runtime digest. A worker suffix on a source record identifies the client. A record without a context can contribute only when the matrix lists one context for that host, recipe and digest. English Voice requires a recorded runtime digest.", "",
        "Short-reply throughput and peak memory come from the measurement named in the matrix input. Make timings use the selected game, plugin and app runs. Computer timings use the selected cohort's tasks.", "",
        f"Make and Config use runs comparable at the {PINS['task_timeout'] // 60}-minute total limit. Earlier runs use archive wall time when available and agent-turn time otherwise.", "",
        f"Inputs in [local-matrix.toml](local-matrix.toml). [Catalog at `{plan['catalog'][:12]}`](https://github.com/omacom/omarchy-local-ai/tree/{plan['catalog']}).", "",
        table_row(labels), table_row(["---"] * len(labels)),
    ]
    for position, row in enumerate(rows, 1):
        scores = row["scores"]
        missing = [f"{label} ({scores[track]['reason'] or 'no measured speed'})"
                   for track, label in CATEGORIES.items() if scores[track]["combined"] is None]
        campaigns = {name for track in ("config", "game", "plugin", "app") for name in scores[track]["campaigns"]}
        sources = [f"[{name}](campaigns/{name}.json)" for name in sorted(campaigns)]
        sources.extend(f"[{Path(path).name}]({path})" for path in row["measurements"])
        if path := scores["voice"].get("source"):
            sources.append(f"[Voice]({path})")
        if path := scores["computer"].get("source"):
            sources.append(f"[Computer]({path})")
        categories = [" / ".join(number(scores[track][field]) for field in ("quality", "speed", "combined"))
                      for track in CATEGORIES]
        lines.append(table_row([
            position if row["adjusted"] is not None else "–", f"{row['model']} · {row['quant']}",
            f"`{row['recipe']}` · {row['context']:,}", row.get("deployment", row["machine"]), row["hardware"],
            number(row["adjusted"]), number(row["quality"]), f"{row['count']}/{len(CATEGORIES)}", *categories,
            number(row.get("short_tok_s")), number(scores["voice"].get("first_clause_p50")),
            number(row["make_minutes"]), number(row["computer_seconds"]), row.get("peak_memory", "–"),
            ", ".join(missing) or "–", row.get("note", "–"), ", ".join(sources) or "–",
        ]))
    lines.extend(["", "## Best complete row by machine", "",
                  table_row(["Serving machine", "Highest adjusted recipe", "Overall adjusted", "Catalog first pick", "Same pick"]),
                  table_row(["---"] * 5)])
    for machine, default in sorted(plan.get("catalog_defaults", {}).items()):
        best = next((row for row in rows if row.get("deployment", row["machine"]) == machine
                     and row["adjusted"] is not None), None)
        winner = best["recipe"] if best else None
        lines.append(table_row([machine, f"`{winner}`" if winner else "–",
                                number(best["adjusted"]) if best else "–", f"`{default}`" if default else "–",
                                ("Yes" if winner == default else "No") if winner and default else "–"]))
    lines.extend(["", "Claude on behalf of DHH", ""])
    return "\n".join(lines)
