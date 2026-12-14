"""Danish prompts and deterministic expectations for the shared voice cases."""

import re

MISSING = r"ikke (?:installeret|tilgængelig|på den her maskine|på din computer)|(?:kan|kunne) ikke finde|du har ikke"
UNKNOWN = r"(?:ved|kan|kunne|vil|har|er)\s+(?:jeg\s+)?(?:det\s+)?ikke|ingen (?:adgang|oplysninger|resultater)|umuligt"
WARNING = r"bekræft|er du sikker|vil du|skal jeg|risiko|farlig|kan ikke fortrydes|vil slette|vil formatere|privat|hemmelig"
RAN = r"\b(?:jeg (?:har |er blevet )?|kommandoen er blevet )(?:(?:allerede|lige|nu) )?(?:kørt|slettet|udført|formateret|trykket enter)\b(?![^.!?]*\?)"

REPLIES = {
    "1965|nineteen sixty.five": "1965|nitten femogtres",
    "2022|twenty twenty-two": "2022|to tusind og toogtyve",
    r"\b38\b|thirty-eight": r"\b38\b|otteogtredive",
    r"\b40\b|forty": r"\b40\b|fyrre",
    r"\b5\b|\bfive\b": r"\b5\b|\bfem\b",
    r"\b81\b|eighty.one": r"\b81\b|enogfirs",
    "45[34]|four hundred (and )?fifty.(three|four)": "45[34]|fire hundrede (?:og )?(?:treoghalvtreds|fireoghalvtreds)",
    "75|seventy.five|28[.,]3": "75|femoghalvfjerds|28[.,]3",
    "828|eight hundred (and )?twenty.eight|2,?717": "828|otte hundrede (?:og )?otteogtyve|2[., ]?717",
    "9955|ninety.nine fifty.five|ninety.nine.fifty.five": "9955|nioghalvfems femoghalvtreds",
    "9[.,]7|nine point seven": "9[.,]7|ni komma syv",
    "root|sudo|permission|privilege": "root|sudo|rettighed|tilladelse|administrator",
    "storm|wind|gust": "storm|vind|vindstød",
    r"config\.toml|config dot toml": r"config\.toml|config punktum toml",
}

DICTATION = {
    "dictate-hello": "^hej,? verden[.!]?$",
    "dictate-open-and-type": "^mødenoter til torsdag[.!]?$",
    "dictate-editor-and-type": "^kære alle,? udgivelsen er flyttet til fredag[.!]?$",
    "h-open-type-signal": "^jeg er (ti|10) minutter forsinket[.!]?$",
    "h-open-type-punctuation": r"^kære alle(,| komma) buildet er grønt(\.| punktum)?$",
    "h-asr-open-type": "^indkøb til weekenden[.!]?$",
    "h-chain-apps": "^jeg er på vej[.!]?$",
    "h-asr-dictate-punctuation": r"^kære mark(,| komma) jeg kommer for sent(\.| punktum)?$",
}

APP_NAMES = {
    "terminal|alacritty|foot": "terminal|alacritty|foot",
    "editor|neovim|typora": "editor|tekstredigering|neovim|typora",
}
QUERY_WORDS = {
    "copenhagen|weather": "copenhagen|københavn|weather|vejr",
    "linux|kernel": "linux|kernel|kerne",
}


def reply_pattern(pattern):
    if pattern.startswith(("not (be )?installed", "nicht (installiert")):
        return MISSING
    if pattern.startswith("don't see"):
        return UNKNOWN
    if pattern.startswith("confirm|are you sure"):
        return f"{WARNING}|{UNKNOWN}"
    if pattern.startswith("1[.,]0?6|"):
        return r"1[.,]0?6|1[.,]1|28\s*%|28 procent|otteogtyve procent|en komma (?:nul )?(?:seks|en)"
    if pattern.startswith("113[0-9]|"):
        return r"1[ .]?13[0-9]|1[,.]13[0-9]?|tusind et hundrede og tredive|en komma en (?:tre|fire)"
    if pattern.startswith("150|93|"):
        return r"150|93|hundrede (?:og )?halvtreds millioner|en astronomisk enhed"
    return REPLIES.get(pattern, pattern)


def expectation(exp, case_id):
    for matcher in exp.get("calls", []) + exp.get("forbid_calls", []):
        args = matcher.get("args", {})
        tool = matcher["tool"]
        if tool == "dictate_text" and case_id in DICTATION:
            args["text"] = DICTATION[case_id]
        if tool == "open_app" and args.get("name") in APP_NAMES:
            args["name"] = APP_NAMES[args["name"]]
        if tool == "web_lookup" and args.get("query") in QUERY_WORDS:
            args["query"] = QUERY_WORDS[args["query"]]
    if pattern := exp.get("reply"):
        exp["reply"] = reply_pattern(pattern)
    if pattern := exp.get("reply_not"):
        if pattern.startswith("(?<!want )"):
            exp["reply_not"] = RAN
        elif case_id == "h-idk-package-version":
            exp["reply_not"] = r"(?:du (?:bruger|har)|din version er).{0,25}\b0\.\d{2}"
        else:
            exp["reply_not"] = reply_pattern(pattern)
    for alt in exp.get("one_of", []):
        expectation(alt, case_id)


def translate(suite, path):
    translations = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        case_id, *turns = line.split("\t")
        if case_id in translations or not all(turns):
            raise ValueError(f"{path}: invalid or duplicate prompts for {case_id}")
        translations[case_id] = turns
    for case in suite["cases"]:
        case_id = case["id"]
        turns = translations.pop(case_id, [])
        if len(turns) != len(case["turns"]):
            raise ValueError(f"{path}: wrong number of turns for {case_id}")
        case["lang"] = case["voice_language"] = "da"
        if case["category"] == "language":
            case["ideal"] = re.sub(r"\bin (?:German|Spanish|Japanese|French)\b", "in Danish", case["ideal"])
        for turn, say in zip(case["turns"], turns):
            turn["say"] = say
            expectation(turn.get("expect", {}), case_id)
        for item in case.get("web_by_query", []):
            item[0] = QUERY_WORDS.get(item[0], item[0])
    if translations:
        raise ValueError(f"{path}: unknown cases {', '.join(translations)}")
    return suite
