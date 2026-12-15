"""Render comparable scores and coverage by model route and machine."""
import math
import statistics
from collections import defaultdict
from pathlib import Path

from common import PINS, RESULTS, load_tasks
from compare_records import CURRENT, eligible_voice, read, runtime_digest, voice_fingerprint, voice_summaries


RULES = PINS["comparison"]
CATEGORIES = {
    "config": "Config", "voice": "Voice", "computer": "Computer + Browser Use",
    "game": "Game", "plugin": "Plugin", "app": "App",
}
TASKS = load_tasks()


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


def make_scores(agent, machine, groups, image):
    result = {}
    for track in ("config", "game", "plugin", "app", "theme"):
        kind = "config" if track == "config" else "make"
        expected = {t["id"] for t in TASKS if t["kind"] == kind and
                    (kind == "config" or t["id"].startswith(track + "-"))}
        variants = []
        for (identifier, host, checkers, cohort_image), cohort in groups.items():
            if (identifier, host, cohort_image) != (agent, machine, image):
                continue
            matching = [row for row in cohort if row["task"] in expected and row["score"] is not None]
            coverage = defaultdict(set)
            for row in matching:
                coverage[row["task"]].add(row["rep"])
            priority = (len(coverage), min(map(len, coverage.values()), default=0), checkers == CURRENT["checks"])
            variants.append((priority, matching, checkers))
        _, rows, version = max(variants, key=lambda variant: variant[0], default=((), [], None))
        durations, qualities = defaultdict(list), defaultdict(list)
        for row in rows:
            qualities[row["task"]].append(row["score"])
            seconds = row.get("wall_seconds")
            if seconds is None and row.get("minutes") is not None:
                seconds = row["minutes"] * 60
            pace = speed(seconds, RULES["seconds"][kind])
            if pace is not None:
                durations[row["task"]].append(pace)
        quality = mean([mean(values) for values in qualities.values()])
        result[track] = {**score(
            quality, mean([mean(values) for values in durations.values()]) if durations.keys() == expected else None,
            f"{len(qualities)}/{len(expected)} tasks scored" if qualities.keys() != expected else None,
        ), "checkers": version}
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
            "tag": tag, "meta": model["meta"], "first_clause_p50": first, "total_p50": total,
            "cost_usd": model.get("cost_usd"), "current": current,
        })
    return by_route


def voice_category(languages, smoke_locales, image):
    selected = {}
    for language, records in languages.items():
        current = [record for record in records if record["current"] and
                   (not image or runtime_digest(record["meta"].get("runtime_image")) == image)]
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
    weights = RULES["voice_weights"]
    parts = {"en": en, "da": da, "smoke": score(
        smoke_quality, smoke_speed, None if full_smoke else f"{len(smoke)}/{len(smoke_locales)} locales scored",
    )}
    quality = weighted({key: value.get("quality") for key, value in parts.items()}, weights)
    pace = weighted({key: value.get("speed") for key, value in parts.items()}, weights)
    return {
        **score(quality, pace, "English, Danish and every smoke locale required" if quality is None else None),
        "parts": parts, "locales": selected, "records": dict(languages),
    }


def route_name(agent):
    return {"pi": "pi (local)", "claude": "Claude Code", "codex": "Codex", "agy": "Antigravity",
            "openrouter": "pi via OpenRouter", "fireworks": "pi via Fireworks"}.get(agent.split(":", 1)[0], agent)


def leaderboard(out, roster, groups):
    from sys import path

    path.insert(0, str(Path(RESULTS).parent / "voice"))
    import voicebench as voicebench

    voice = voice_scores(voicebench)
    legacy = {(value["agent"], value["machine"]): value for value in out["agents"].values()}
    desktop = {}
    for path in sorted((Path(RESULTS) / "computer").glob("*.json")):
        trial = read(path, {})
        if not trial.get("agent") or trial.get("pins") != PINS.get("computer"):
            continue
        key = trial["agent"], trial["machine"], runtime_digest(trial.get("serving", {}).get("image")) or ""
        existing = desktop.get(key, {})
        order = lambda r: (r.get("quality") is not None, r.get("reps", 0), r.get("written", ""))
        if not existing or order(trial) > order(existing):
            desktop[key] = {**trial, **score(trial["quality"], trial["speed"], trial.get("reason"))}
    models = []
    computer_routes = {key[:2] for key in desktop}
    for agent, machine in sorted(legacy.keys() | voice.keys() | computer_routes):
        record = legacy.get((agent, machine))
        images = record["provenance"]["image"] if record else []
        image = runtime_digest(images[0]) if images else ""
        if not record and agent.startswith("pi:"):
            observed = [(trial.get("written") or "", key[2]) for key, trial in desktop.items()
                        if key[:2] == (agent, machine) and trial["quality"] is not None and key[2]]
            observed.extend((record["meta"].get("written") or "", runtime_digest(record["meta"]["runtime_image"]))
                            for records in voice.get((agent, machine), {}).values() for record in records
                            if record["current"] and record["meta"].get("runtime_image"))
            _, image = max(observed, default=("", ""))
        card = roster.get(f"{agent}@{machine}") or roster.get(agent, {})
        scores = make_scores(agent, machine, groups, image) if record else {
            key: score(None, None, "No scored campaign on this machine") for key in ("config", "game", "plugin", "app", "theme")
        }
        scores["voice"] = voice_category(voice.get((agent, machine), {}), voicebench.smoke.LOCALES, image)
        scores["computer"] = desktop.get((agent, machine, image), score(None, None, "No scored computer or browser campaign at this runtime"))
        quality = weighted({key: s["quality"] if not s["reason"] or s["reason"] == "No measured speed" else None
                            for key, s in scores.items()}, RULES["weights"])
        combined = weighted({key: s["combined"] for key, s in scores.items()}, RULES["weights"])
        make_cost = record.get("api_usd") if record and agent.startswith(("openrouter:", "fireworks:")) else None
        charges = [make_cost, scores["computer"].get("cost_usd"),
                   *(r["cost_usd"] for r in scores["voice"]["locales"].values())]
        known_charges = [cost for cost in charges if cost is not None]
        models.append({
            "agent": agent, "name": card.get("name", agent.split(":", 1)[-1]), "route": route_name(agent),
            "machine": machine, "quality_overall": quality, "combined_overall": combined,
            "categories": scores, "make_quality": record["make"] if record else None,
            "make_config_dev": record["dev"] if record else None,
            "make_config_heldout": record["heldout"] if record else None,
            "make_minutes": record["minutes_median"].get(machine, {}).get("make") if record else None,
            "recorded_api_usd": sum(known_charges) if known_charges else None,
        })
    models.sort(key=lambda m: (-(m["combined_overall"] if m["combined_overall"] is not None else -1),
                              m["name"].casefold(), m["route"], m["machine"]))
    out["comparison"] = {"rules": RULES, "models": models}
    return render(models)


def render(models):
    def number(value):
        return "" if value is None else f"{value:.1f}"

    def category(result):
        values = [number(result[key]) for key in ("quality", "speed", "combined")]
        return " / ".join(values) if any(values) else ""

    def row(values):
        cells = (str(value).replace("|", "&#124;").replace("\n", " ") for value in values)
        return "| " + " | ".join(cells) + " |"

    labels = ["Model", "Route", "Machine", "Overall quality", "Overall adjusted", *CATEGORIES.values(),
              "Theme", "Make", "Dev (make/config)", "Held-out (make/config)", "Voice (en)", "Voice (da)",
              "Languages smoke", "First clause (s)", "Whole turn (s)",
              "Make minutes/run", "Recorded API $", "Coverage"]
    lines = [
        "# Omarchy agent evals: leaderboard", "",
        "Each category shows quality / speed / adjusted, all out of 100. Overall requires all six categories. Theme and the legacy make score sit alongside the six categories. Recorded API cost sums the charges available in the records.", "",
        row(labels), row(["---"] * len(labels)),
    ]
    for model in models:
        categories = model["categories"]
        voice = categories["voice"]["parts"]
        en = voice["en"]
        gaps = [f"{CATEGORIES.get(key, key.title())} ({s['reason']})" for key, s in categories.items() if s["reason"]]
        if gaps:
            gaps.extend(f"Voice {lang} ({voice[lang].get('reason') or 'No scored record'})"
                        for lang in ("en", "da", "smoke") if voice[lang].get("quality") is None)
        lines.append(row([
            model["name"], model["route"], model["machine"], number(model["quality_overall"]),
            number(model["combined_overall"]), *(category(categories[key]) for key in CATEGORIES),
            category(categories["theme"]), number(model["make_quality"]), number(model["make_config_dev"]),
            number(model["make_config_heldout"]), number(en.get("quality")),
            number(voice["da"].get("quality")), number(voice["smoke"]["quality"]), number(en.get("first_clause_p50")),
            number(en.get("total_p50")), number(model["make_minutes"]), number(model["recorded_api_usd"]), ", ".join(gaps),
        ]))
    return lines
