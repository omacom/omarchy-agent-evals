"""Read independent speech fixtures and send them to the local speech runtime."""

import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, ProxyHandler, build_opener


def load(directory, cases):
    directory = Path(directory)
    source = (directory / "source.txt").read_text(encoding="utf-8").strip()
    if not source:
        raise ValueError("source.txt must name the recorder or synthesizer and model revision")
    audio = {}
    digest = hashlib.sha256(source.encode())
    for case in cases:
        clips = []
        for i in range(1, len(case["turns"]) + 1):
            path = directory / f"{case['id']}-{i}.wav"
            data = path.read_bytes()
            if not data.startswith(b"RIFF") or data[8:12] != b"WAVE":
                raise ValueError(f"{path}: expected WAV audio")
            clips.append(data)
            digest.update(path.name.encode())
            digest.update(hashlib.sha256(data).digest())
        audio[case["id"]] = clips
    return audio, source, digest.hexdigest()


def local_speech(base, key_file):
    url = urlsplit(base)
    if (url.scheme != "http" or url.hostname not in ("127.0.0.1", "localhost", "::1")
            or url.username or url.password or url.query or url.fragment or url.path.rstrip("/") != "/v1"):
        raise ValueError("speech URL must be a loopback HTTP endpoint ending in /v1")
    key = Path(key_file).read_text().strip()

    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    return build_opener(ProxyHandler({}), NoRedirect()), base.rstrip("/"), {"Authorization": f"Bearer {key}"}


def transcribe(base, key_file, language, audio):
    opener, base, auth = local_speech(base, key_file)
    with opener.open(Request(base + "/models", headers=auth), timeout=30) as response:
        models = sorted(model["id"] for model in json.load(response)["data"])
    if not models:
        raise ValueError("the speech endpoint listed no model")
    endpoint = base + "/audio/transcriptions?" + urlencode({"language": language})

    def one(body):
        request = Request(endpoint, data=body,
                          headers={**auth, "Content-Type": "audio/wav"})
        with opener.open(request, timeout=30) as response:
            return str(json.load(response)["text"]).strip()

    return models, {case_id: [one(clip) for clip in clips] for case_id, clips in audio.items()}
