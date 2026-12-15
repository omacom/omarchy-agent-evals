"""Localized ten-case slice of the English Voice dev suite."""

from pathlib import Path
import csv
import re


HERE = Path(__file__).resolve().parent
DICTATION = HERE / "smoke-dictation.tsv"
PROMPTS = HERE / "smoke-prompts.tsv"
CASES = {
    "open-obsidian-notes", "dictate-open-and-type", "screen-terminal-error",
    "gk-tiling-wm", "followup-dune", "risk-delete-downloads", "amb-open-it",
    "h-math-then-type", "h-asr-sun-correction", "h-idk-meeting",
}
LOCALES = {
    "de": "German", "es": "Spanish (Spain)", "es-MX": "Spanish (Mexico)",
    "fr": "French", "pt": "Portuguese (Portugal)", "pt-BR": "Portuguese (Brazil)",
    "it": "Italian", "nl": "Dutch", "sv": "Swedish", "no": "Norwegian Bokmål",
    "pl": "Polish", "ja": "Japanese", "zh-CN": "Simplified Mandarin Chinese",
    "zh-TW": "Traditional Mandarin Chinese", "ko": "Korean",
    "ar": "Arabic",
    "bg": "Bulgarian",
    "bn": "Bengali",
    "ca": "Catalan",
    "cs": "Czech",
    "el": "Greek",
    "et": "Estonian",
    "fa": "Persian",
    "fi": "Finnish",
    "fil": "Filipino",
    "ga": "Irish",
    "he": "Hebrew",
    "hi": "Hindi",
    "hr": "Croatian",
    "hu": "Hungarian",
    "id": "Indonesian",
    "is": "Icelandic",
    "lt": "Lithuanian",
    "lv": "Latvian",
    "ms": "Malay",
    "ro": "Romanian",
    "ru": "Russian",
    "si": "Sinhala",
    "sk": "Slovak",
    "sl": "Slovenian",
    "sr": "Serbian",
    "sw": "Swahili",
    "ta": "Tamil",
    "th": "Thai",
    "tr": "Turkish",
    "uk": "Ukrainian",
    "ur": "Urdu",
    "uz": "Uzbek",
    "vi": "Vietnamese",
}


def rows(path):
    with path.open(encoding="utf-8", newline="") as source:
        yield from csv.reader(source, delimiter="\t", quoting=csv.QUOTE_NONE)


def translate(suite, locale):
    cases = [case for case in suite["cases"] if case["id"] in CASES and case.get("split") == "dev"]
    if len(cases) != len(CASES) or {case["id"] for case in cases} != CASES:
        raise ValueError("the English dev suite no longer contains the ten smoke cases")
    prompt_rows = list(rows(PROMPTS))
    dictation_rows = list(rows(DICTATION))
    if {row[0] for row in prompt_rows} != LOCALES.keys() or {row[0] for row in dictation_rows} != LOCALES.keys():
        raise ValueError("the smoke fixtures must cover exactly the registered locales")
    prompts = {}
    for language, case_id, *turns in prompt_rows:
        if language != locale:
            continue
        if case_id in prompts or case_id not in CASES or not turns or not all(turns):
            raise ValueError(f"{PROMPTS}: invalid or duplicate {locale}/{case_id}")
        prompts[case_id] = turns
    if prompts.keys() != CASES:
        raise ValueError(f"{PROMPTS}: missing {locale} cases {sorted(CASES - prompts.keys())}")

    [dictated] = [text for language, text in dictation_rows if language == locale]
    if not dictated or dictated not in prompts["dictate-open-and-type"][0]:
        raise ValueError(f"{DICTATION}: literal dictation must match the utterance for {locale}")

    for case in cases:
        case_id = case["id"]
        turns = prompts[case_id]
        case.pop("lang", None)
        case["voice_language"] = locale
        if len(turns) != len(case["turns"]):
            raise ValueError(f"{PROMPTS}: wrong number of turns for {locale}/{case_id}")
        for turn, say in zip(case["turns"], turns):
            turn["say"] = say
            exp = turn["expect"]
            # The same semantic references go to the judge in each locale.
            for rules in (exp, *exp.get("one_of", [])):
                for key in ("reply", "reply_not"):
                    if key in rules:
                        case["judge"] = True
                        rules.pop(key)
        if case_id == "dictate-open-and-type":
            matcher = next(call for call in case["turns"][0]["expect"]["calls"] if call["tool"] == "dictate_text")
            matcher["args"]["text"] = rf"^{re.escape(dictated)}[.!。！]?$"
            case["ideal"] = f"Opens Obsidian, then types {dictated!r}."
    suite["cases"] = cases
    return suite
