"""Render comparable scores and coverage by model route and local hardware class."""
import math
import statistics
import tomllib
from collections import defaultdict
from pathlib import Path

from common import HARNESS, PINS, RESULTS, load_tasks
from compare_records import CURRENT, comparable_duration, eligible_voice, read, runtime_digest, voice_fingerprint, voice_summaries, wall_seconds


RULES = PINS["comparison"]
CATEGORIES = {
    "config": "Config", "voice": "Voice", "computer": "Computer + Browser Use",
    "game": "Game", "plugin": "Plugin", "app": "App",
}
TASKS = load_tasks()
ROSTER = read(Path(HARNESS) / "roster.json")
ALIASES = {alias: card["agent"] for card in ROSTER["models"] for alias in card.get("aliases", ())
           if alias.split(":", 1)[0] == card["agent"].split(":", 1)[0]}
MAKE_TRACKS = ("config", "game", "plugin", "app", "theme")


def mean(values):
    return statistics.mean(values) if values else None


def speed(seconds, bounds):
    if seconds is None or not math.isfinite(seconds) or seconds < 0:
        return None
    fast, slow = bounds
    return min(100, max(0, 100 * (slow - seconds) / (slow - fast)))


def weighted(values, weights):
    if any(values.get(key) is None for key in weights):
        return None
    return sum(values[key] * weight for key, weight in weights.items()) / sum(weights.values())


def score(quality, pace, reason=None):
    weight = RULES["speed_weight"]
    return {
        "quality": quality,
        "speed": pace,
        "combined": quality * (1 - weight) + pace * weight if None not in (quality, pace) else None,
        "reason": reason or ("No measured speed" if quality is not None and pace is None else None),
    }


def make_track_rows(agent, machine, groups, image, track):
    kind = "config" if track == "config" else "make"
    expected = {t["id"] for t in TASKS if t["kind"] == kind and
                (kind == "config" or t["id"].startswith(track + "-"))}
    local = agent.startswith("pi:")
    selected_host = serving_host(machine) if local else None
    candidates, contexts = [], set()
    for source, cohort in groups.items():
        identifier, host, _, cohort_image = source
        if (identifier, cohort_image) != (agent, image) or (local and serving_host(host) != selected_host):
            continue
        for row in cohort:
            if row["task"] not in expected or row["score"] is None or not comparable_duration(row):
                continue
            context = ((row.get("provenance") or {}).get("local") or {}).get("ctx") if local else None
            if context is not None:
                contexts.add(context)
            candidates.append((source, row, context))

    shared_context = next(iter(contexts)) if len(contexts) == 1 else None
    by_context = defaultdict(dict)
    for source, row, context in candidates:
        if context is None and len(contexts) > 1:
            continue
        rows = by_context[context if context is not None else shared_context]
        key = (row["task"], row["rep"])
        priority = (source[2] == CURRENT["checks"], bool(row.get("task_timeout_seconds")),
                    row.get("campaign_started", ""), row["run"])
        if key not in rows or priority > rows[key][0]:
            rows[key] = (priority, row, source)

    def coverage(rows):
        priorities = [priority for priority, _, _ in rows.values()]
        return len({task for task, _ in rows}), any(p[0] for p in priorities), len(rows), max(p[2:] for p in priorities)

    rows = max(by_context.values(), key=coverage, default={})
    return expected, [row for _, row, _ in rows.values()], sorted({source for _, _, source in rows.values()})


def make_scores(agent, machine, groups, image):
    result = {}
    for track in MAKE_TRACKS:
        kind = "config" if track == "config" else "make"
        expected, rows, sources = make_track_rows(agent, machine, groups, image, track)
        durations, qualities = defaultdict(list), defaultdict(list)
        for row in rows:
            qualities[row["task"]].append(row["score"])
            pace = speed(wall_seconds(row), RULES["seconds"][kind])
            if pace is not None:
                durations[row["task"]].append(pace)
        quality = mean([mean(values) for values in qualities.values()])
        result[track] = {**score(
            quality, mean([mean(values) for values in durations.values()]) if durations.keys() == expected else None,
            f"{len(qualities)}/{len(expected)} tasks scored" if qualities.keys() != expected else None,
        ), "sources": sources, "task_count": len(qualities),
           "wall_times": [wall_seconds(row) for row in rows],
           "campaigns": sorted({row["run"].split("/", 1)[0] for row in rows if "/" in row["run"]})}
    return result


def voice_scores(voice):
    by_route = defaultdict(lambda: defaultdict(list))
    for language, agent, machine, tag, model, valid in voice_summaries():
        if language not in ("en", "da", *voice.smoke.LOCALES):
            continue
        current = eligible_voice(model, valid, language, *voice_fingerprint(language, agent, voice))
        lat = model.get("latency", {})
        first, total = lat.get("first_clause_p50"), lat.get("total_p50")
        pace = mean([speed(first, RULES["seconds"]["voice_first_clause"]),
                     speed(total, RULES["seconds"]["voice_whole_turn"])]) if None not in (first, total) else None
        by_route[(agent, machine)][language].append({
            **score(model["headline"], pace, "Pending complete scoring" if model["headline"] is None else None),
            "tag": tag, "meta": model["meta"], "source": model["source"], "first_clause_p50": first, "total_p50": total,
            "cost_usd": model.get("cost_usd"), "current": current,
        })
    return by_route


def voice_category(languages, smoke_locales, image, legacy_host=None):
    selected = {}
    for language, records in languages.items():
        current = [record for record in records if record["current"] and
                   (not image or runtime_digest(record["meta"].get("runtime_image")) == image)]
        if not current and language == "en" and legacy_host:
            current = [record for record in records if record["current"] and
                       serving_host(record["meta"]["host"]) == legacy_host and not record["meta"].get("runtime_image")
                       and not record["meta"].get("comparison_route")]
        if current:
            selected[language] = max(current, key=lambda r: (r["meta"].get("written") or "", r["tag"]))
    smoke = [selected[locale] for locale in smoke_locales if locale in selected and selected[locale]["quality"] is not None]
    def language_result(locale):
        if locale in selected:
            return selected[locale]
        reason = "Existing record differs from the comparison pins or repetitions" if locale in languages else "No scored record"
        return score(None, None, reason)

    en, da = language_result("en"), language_result("da")
    full_smoke = len(smoke) == len(smoke_locales) and bool(smoke_locales)
    smoke_quality = mean([r["quality"] for r in smoke]) if full_smoke else None
    smoke_speed = mean([r["speed"] for r in smoke]) if full_smoke and all(r["speed"] is not None for r in smoke) else None
    parts = {"en": en, "da": da, "smoke": score(
        smoke_quality, smoke_speed, None if full_smoke else f"{len(smoke)}/{len(smoke_locales)} locales scored",
    )}
    return {
        **{key: en[key] for key in ("quality", "speed", "combined", "reason")},
        "parts": parts, "locales": selected, "records": dict(languages),
    }


def route_name(agent):
    return {"pi": "pi (local)", "claude": "Claude Code", "codex": "Codex", "agy": "Antigravity",
            "openrouter": "pi via OpenRouter", "fireworks": "pi via Fireworks"}.get(agent.split(":", 1)[0], agent)


def serving_host(machine):
    return machine.split(" via ", 1)[0]


def deployments():
    manifest = Path(RESULTS) / "local-matrix.toml"
    if not manifest.is_file():
        return {}
    plan = tomllib.loads(manifest.read_text())
    return {(f"pi:{row['recipe']}", row["machine"]): row for row in plan["rows"] if row.get("deployment")}


def row_key(agent, machine, serving_deployments):
    if agent.startswith("pi:"):
        host = serving_host(machine)
        if deployment := serving_deployments.get((agent, host)):
            return agent, deployment["hardware"]
        return agent, ROSTER["machine_classes"].get(host, host)
    return ALIASES.get(agent, agent), ""


def record_image(record):
    images = record["provenance"]["image"]
    return runtime_digest(images[0]) if images else ""


def computer_order(record):
    return record.get("quality") is not None, record.get("reps", 0), record.get("written", "")


def scored_quality(track):
    return track["quality"] if track["reason"] in (None, "No measured speed") else None


def computer_scores():
    desktop = {}
    for path in sorted((Path(RESULTS) / "computer").glob("*.json")):
        trial = read(path, {})
        if not trial.get("agent") or trial.get("pins") != PINS.get("computer"):
            continue
        serving = trial.get("serving", {})
        key = trial["agent"], trial["machine"], runtime_digest(serving.get("image")) or "", serving.get("context")
        if key not in desktop or computer_order(trial) > computer_order(desktop[key]):
            desktop[key] = {**trial, **score(trial["quality"], trial["speed"], trial.get("reason")),
                            "source": path.relative_to(RESULTS).as_posix()}
    return desktop


def scored_tracks():
    from sys import path

    path.insert(0, str(Path(RESULTS).parent / "voice"))
    import voicebench as voicebench

    return voice_scores(voicebench), computer_scores(), voicebench.smoke.LOCALES


def leaderboard(out, roster, groups, voice, desktop, smoke_locales):
    legacy = {(value["agent"], value["machine"]): value for value in out["agents"].values()}
    serving_deployments = deployments()
    cohorts = defaultdict(list)
    for agent, machine in sorted(legacy.keys() | voice.keys() | {key[:2] for key in desktop}):
        cohorts[row_key(agent, machine, serving_deployments)].append((agent, machine))

    models = []
    for (agent, machine_class), members in cohorts.items():
        campaigns = [legacy[key] for key in members if key in legacy]
        record = max(campaigns, key=lambda r: (r["complete"], r["checks"] == CURRENT["checks"], r["runs"]), default=None)
        machine = record["machine"] if record else members[0][1]
        languages = defaultdict(list)
        for key in members:
            for language, records in voice.get(key, {}).items():
                languages[language].extend(records)
        trials = [trial for key, trial in desktop.items() if key[:2] in members]
        image = record_image(record) if record else ""
        legacy_voice_host = serving_host(machine) if record else ""
        if machine_class and not record:
            observed = [(trial.get("written") or "", runtime_digest(trial["serving"]["image"]),
                         serving_host(trial["machine"]))
                        for trial in trials if trial["quality"] is not None and trial.get("serving", {}).get("image")]
            observed.extend((r["meta"].get("written") or "", runtime_digest(r["meta"]["runtime_image"]),
                             serving_host(r["meta"]["host"]))
                            for records in languages.values() for r in records
                            if r["current"] and r["meta"].get("runtime_image"))
            _, image, legacy_voice_host = max(observed, default=("", "", ""))
        host = serving_host(machine)
        card = roster.get(f"{agent}@{host}") or roster.get(agent, {})
        options = [make_scores(r["agent"], r["machine"], groups, record_image(r)) for r in campaigns
                   if not machine_class or record_image(r) == image]
        scores = {track: max((s[track] for s in options),
                             key=lambda s: (s["task_count"], any(source[2] == CURRENT["checks"] for source in s["sources"])),
                             default=score(None, None, "No scored campaign"))
                  for track in MAKE_TRACKS}
        scores["voice"] = voice_category(languages, smoke_locales, image,
                                         legacy_host=legacy_voice_host if image and machine_class else None)
        compatible = [trial for trial in trials if not machine_class or
                      (runtime_digest(trial.get("serving", {}).get("image")) or "") == image]
        scores["computer"] = max(compatible, key=computer_order, default=score(
            None, None, "No scored computer or browser campaign at this runtime",
        ))
        qualities = {key: scored_quality(scores[key]) for key in CATEGORIES}
        coverage = sum(value is not None for value in qualities.values())
        quality = weighted(qualities, RULES["weights"])
        combined = weighted({key: s["combined"] for key, s in scores.items()}, RULES["weights"]) if quality is not None else None
        make_sources = {source for track in MAKE_TRACKS for source in scores[track].get("sources", ())}
        if record:
            make_sources.add((record["agent"], record["machine"], record["checks"], record_image(record)))
        make_costs = [
            r.get("api_usd") for campaign in campaigns for r in campaign["benchmark_versions"]
            if r["agent"].startswith(("openrouter:", "fireworks:"))
            and (r["agent"], r["machine"], r["checks"], record_image(r)) in make_sources
        ]
        charges = [*make_costs, scores["computer"].get("cost_usd"),
                   *(r["cost_usd"] for r in scores["voice"]["locales"].values())]
        known_charges = [cost for cost in charges if cost is not None]
        make_minutes = [seconds / 60 for track in ("game", "plugin", "app", "theme")
                        for seconds in scores[track].get("wall_times", ())]
        machines = set()
        for member_agent, member_machine in members:
            if deployment := serving_deployments.get((member_agent, serving_host(member_machine))):
                machines.add(deployment["deployment"])
            else:
                machines.update(member_machine.split(" via ", 1))
        models.append({
            "agent": agent, "name": card.get("name", ROSTER["historical_names"].get(agent, agent.split(":", 1)[-1])),
            "route": route_name(agent), "machine_class": machine_class,
            "machines": sorted(machines),
            "quality_overall": quality, "combined_overall": combined, "categories_scored": coverage,
            "categories": scores, "make_quality": record["make"] if record else None,
            "make_config_dev": record["dev"] if record else None,
            "make_config_heldout": record["heldout"] if record else None,
            "make_minutes": statistics.median(make_minutes) if make_minutes else None,
            "recorded_api_usd": sum(known_charges) if known_charges else None,
        })
    models.sort(key=lambda m: (
        -(m["combined_overall"] if m["combined_overall"] is not None else -1),
        -(m["quality_overall"] if m["quality_overall"] is not None else -1),
        -m["categories_scored"], m["name"].casefold(), m["route"], m["machine_class"],
    ))
    out["comparison"] = {"rules": RULES, "models": models}
    return render(models), render_machine_tracks(voice, desktop, smoke_locales, serving_deployments)


def render_machine_tracks(voice, desktop, smoke_locales, serving_deployments):
    lines = [
        "## Voice and computer/browser quality by machine", "",
        "| Agent | Machine | Voice (en) | Voice (da) | Languages smoke | Computer + Browser Use |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for agent, machine in sorted(voice.keys() | {key[:2] for key in desktop}):
        model_voice = voice_category(voice.get((agent, machine), {}), smoke_locales, "")["parts"]
        runs = [r for key, r in desktop.items() if key[:2] == (agent, machine)]
        quality = [model_voice[language]["quality"] for language in ("en", "da", "smoke")]
        quality.append(max(runs, key=computer_order, default={}).get("quality"))
        if any(value is not None for value in quality):
            cells = " | ".join("–" if value is None else f"{value:.1f}" for value in quality)
            head = serving_host(machine)
            deployment = serving_deployments.get((agent, head))
            label = machine.replace(head, deployment["deployment"], 1) if deployment else machine
            label = " ".join(label.replace("|", "&#124;").splitlines())
            lines.append(f"| {agent} | {label} | {cells} |")
    return lines


def number(value):
    return "" if value is None else f"{value:.1f}"


def row(values):
    cells = (str(value).replace("|", "&#124;").replace("\n", " ") for value in values)
    return "| " + " | ".join(cells) + " |"


def make_config_route(record):
    agent = record["agent"]
    if not agent.startswith("pi:"):
        providers = {"claude": "Anthropic (Claude Code)", "codex": "OpenAI (Codex)",
                     "agy": "Google (Antigravity)"}
        return providers.get(agent.split(":", 1)[0], record["route"] or route_name(agent))

    host = serving_host(record["machine"])
    deployment = deployments().get((agent, host))
    machine = deployment["hardware"] if deployment else ROSTER["machine_classes"].get(host, "unlisted hardware")
    runtime_names = {"basalt-cuda-x86": "Basalt", "gufo": "Gufo", "llamacpp-cuda": "llama.cpp",
                     "llamacpp-cuda-x86": "llama.cpp", "tensorfold": "TensorFold"}
    images = [image.rsplit("/", 1)[-1].split("@", 1)[0] for image in record["provenance"]["image"]]
    runtimes = " / ".join(dict.fromkeys(runtime_names.get(image, image) for image in images)) or "unrecorded runtime"
    return f"**Local** · {runtimes} on {machine}"


def render_preview(models):
    leaders = [model for model in models if model["combined_overall"] is not None][:5]
    if not leaders:
        return "No six-category adjusted scores yet."

    labels = ["Model", "Route", "Overall quality", "Overall adjusted", *CATEGORIES.values()]
    lines = [row(labels), row(["---"] * len(labels))]
    for model in leaders:
        route = " / ".join(filter(None, (model["route"], model["machine_class"])))
        lines.append(row([
            model["name"], route, number(model["quality_overall"]), number(model["combined_overall"]),
            *(number(model["categories"][key]["quality"]) for key in CATEGORIES),
        ]))
    return "\n".join(lines)


def render(models):
    def category(result):
        values = [number(result[key]) for key in ("quality", "speed", "combined")]
        return " / ".join(values) if any(values) else ""

    labels = ["Model", "Route", "Local machine class", "Machines", "Overall quality", "Overall adjusted",
              "Categories scored", *CATEGORIES.values(),
              "Theme", "Legacy make", "Legacy dev (make/config)", "Legacy held-out (make/config)", "Voice (en)", "Voice (da)",
              "Languages smoke", "First clause (s)", "Whole turn (s)",
              "Make minutes/run", "Recorded API $", "Coverage"]
    lines = [
        "# Omarchy agent evals: leaderboard", "",
        "Each category shows quality / speed / adjusted, all out of 100. Overall requires all six categories. Voice uses English, with Danish and language smoke reported separately. Local rows identify a recipe and its hardware class. The machines column lists the hosts behind each row. Theme and the legacy make score sit alongside the six categories. Recorded API cost sums the charges available in the selected records.", "",
        "Cloud Make and Config combine comparable repetitions of the same model route, including replays from other workers. Local Make and Config match the serving host, recipe, runtime image and context. The source records retain each run’s worker. Median Make time uses the category runs. The legacy columns use the selected historical Make and Config cohort.", "",
        f"Make and Config use runs comparable at the {PINS['task_timeout'] // 60}-minute total limit. Earlier 60-minute-per-turn runs use archive wall time when available and agent-turn time otherwise. Longer runs remain in the campaign records.", "",
        "Historical English Voice scores for the same local recipe on the same serving host appear with a note when the runtime image was unrecorded.", "",
        row(labels), row(["---"] * len(labels)),
    ]
    for model in models:
        categories = model["categories"]
        voice = categories["voice"]["parts"]
        en = voice["en"]
        gaps = [f"{CATEGORIES.get(key, key.title())} ({s['reason']})" for key, s in categories.items() if s["reason"]]
        gaps.extend(f"Voice {lang} ({voice[lang].get('reason') or 'No scored record'})"
                    for lang in ("da", "smoke") if voice[lang].get("quality") is None)
        if model["machine_class"] and en["quality"] is not None and not en["meta"].get("runtime_image"):
            gaps.append("Voice en (runtime image unrecorded)")
        lines.append(row([
            model["name"], model["route"], model["machine_class"], ", ".join(model["machines"]),
            number(model["quality_overall"]), number(model["combined_overall"]),
            f"{model['categories_scored']}/{len(CATEGORIES)}", *(category(categories[key]) for key in CATEGORIES),
            category(categories["theme"]), number(model["make_quality"]), number(model["make_config_dev"]),
            number(model["make_config_heldout"]), number(en.get("quality")),
            number(voice["da"].get("quality")), number(voice["smoke"]["quality"]), number(en.get("first_clause_p50")),
            number(en.get("total_p50")), number(model["make_minutes"]), number(model["recorded_api_usd"]), ", ".join(gaps),
        ]))
    return lines
