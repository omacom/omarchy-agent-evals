"""The voice track: Omarchy's voice brain, driven with typed utterances against any
OpenAI-compatible endpoint, every desktop side effect replaced by a recorder.

Imported by voice/run, voice/judge and voice/tally; nothing here runs on import.
"""
import atexit, base64, functools, hashlib, inspect, io, json, os, re, shutil, subprocess, sys, tempfile, threading, time, types, urllib.error
from datetime import datetime
from pathlib import Path
import smoke

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIX = HERE / "fixtures"
CASES = HERE / "cases.json"
TRACK_LANGUAGE = os.environ.get("VOICE_LANGUAGE", "en")
if TRACK_LANGUAGE not in ("en", "da", *smoke.LOCALES):
    raise SystemExit(f"unknown VOICE_LANGUAGE: {TRACK_LANGUAGE}")
RUN_IDENTITY = ("omarchy_commit", "brain_tree_diff_sha256", "spec", "endpoint", "model", "mode",
                "router_compat", "openrouter_provider", "host", "machine", "parallel", "asr",
                "asr_models", "audio_source", "comparison_route", "runtime_image")
SPLIT_AUDIO_IDENTITY = ("audio_sha", "asr_transcripts_sha")


def load_suite(language=None):
    language = language or TRACK_LANGUAGE
    suite = json.loads(CASES.read_text())
    if language == "da":
        from danish import translate
        return translate(suite, HERE / "cases-da.tsv")
    if language in smoke.LOCALES:
        return smoke.translate(suite, language)
    return suite


# ---------------------------------------------------------------- the brain

class Escape(RuntimeError):
    """A code path that would have touched the real desktop or the network."""


def git_blob(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def snapshot_brain(tree):
    tree = Path(tree).resolve()
    package = Path("default/voice/omarchy_voice")

    def git(*args):
        return subprocess.check_output(["git", "-C", str(tree), *args])

    commit = git("rev-parse", "HEAD").decode().strip()
    before = {}
    # Voice ships its phrases and language names beside the Python package.
    assets = Path("default/i18n")
    for entry in git("ls-tree", "-rz", commit, "--", str(package), str(assets)).split(b"\0"):
        if entry:
            info, name = entry.split(b"\t", 1)
            mode, _, blob = info.decode().split()
            before[os.fsdecode(name)] = (mode, blob)
    files = git("ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", str(package), str(assets))
    path = Path(tempfile.mkdtemp(prefix="voice-brain-"))
    atexit.register(shutil.rmtree, path)
    after = {}
    for name in sorted(set(before) | (set(map(os.fsdecode, files.split(b"\0"))) - {""})):
        src = tree / name
        if "__pycache__" in Path(name).parts or src.suffix in {".pyc", ".pyo"}:
            continue
        if src.is_symlink():
            raise SystemExit(f"Brain working tree contains a symlink: {src}")
        if not src.is_file():
            continue
        data = src.read_bytes()
        dest = path / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        executable = bool(src.stat().st_mode & 0o111)
        if executable:
            dest.chmod(0o755)
        after[name] = ("100755" if executable else "100644", git_blob(data))
    if not (path / package / "brain.py").is_file():
        raise SystemExit(f"No voice brain in Omarchy working tree {tree}")
    # English runs predate the translation assets and their existing tags retain that identity.
    changes = [(name, before.get(name), after.get(name)) for name in sorted(before.keys() | after.keys())
               if before.get(name) != after.get(name)
               and (TRACK_LANGUAGE != "en" or name.startswith(f"{package}/"))]
    return path / package.parent, commit, hashlib.sha256(json.dumps(changes).encode()).hexdigest()


def load_brain(commit=None, *, tree=None):
    diff = None
    if tree is not None:
        path, commit, diff = snapshot_brain(tree)
    else:
        commit = commit or (HERE / "brain.commit").read_text().strip()
        path = Path(subprocess.run([str(HERE / "fetch-brain"), commit], check=True, capture_output=True, text=True).stdout.strip())
        # The extracted files must still be what git archived.
        for line in (path / "MANIFEST").read_text().splitlines():
            blob, name = line.split("  ", 1)
            if git_blob((path / name).read_bytes()) != blob:
                raise SystemExit(f"{path}/{name} differs from {commit}: delete {path} and fetch again")
        if (path / "default/voice/omarchy_voice").is_dir():
            path /= "default/voice"
    sys.path.insert(0, str(path))
    import omarchy_voice.brain as brain
    fence(brain)
    brain.EVAL_COMMIT = commit
    brain.EVAL_TREE_DIFF = diff
    return brain


_local = threading.local()


def fence(brain):
    """Replace every path in brain.py that reaches the desktop or the web with one that raises.

    LocalModelBrain takes every side effect as a callback, and the runner passes
    recorders for all of them; these are the defaults it would fall back to, so a
    callback the runner forgot fails the turn instead of running."""
    def refuse(name):
        def f(*a, **k):
            _escapes().append(f"{name} {a[:1]!r}")
            raise Escape(f"{name} reached from the voice brain under test")
        return f

    real = brain.subprocess
    brain.subprocess = types.SimpleNamespace(
        CompletedProcess=real.CompletedProcess, TimeoutExpired=real.TimeoutExpired,
        SubprocessError=real.SubprocessError, DEVNULL=real.DEVNULL, PIPE=real.PIPE,
        run=refuse("subprocess.run"), Popen=refuse("subprocess.Popen"))
    # The rest (typing, focus, active window) only reach the desktop through _run_quiet.
    for name in ("_run_quiet", "_launch_detached", "_capture_screen_jpeg", "_web_lookup_tool"):
        setattr(brain, name, refuse(name))
    # The system prompt carries today's date; pin it so a run is the same run tomorrow.
    today = datetime.fromisoformat(json.loads(CASES.read_text())["today"])

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return today
    brain.datetime = Frozen
    # Seed every request where the server honours one (llama.cpp, some OpenRouter
    # providers): the brain builds its payload itself, so the seed is added as it is serialized.
    real_json = brain.json

    def dumps(obj, *a, **k):
        seed = getattr(_local, "seed", None)
        if isinstance(obj, dict) and "messages" in obj:
            if seed is not None:
                obj = {**obj, "seed": seed}
            if os.environ.get("OPENROUTER_PROVIDER") and getattr(_local, "openrouter", False):
                obj = {**obj, "provider": {"order": [p.strip() for p in os.environ["OPENROUTER_PROVIDER"].split(",")], "allow_fallbacks": False}}
            if os.environ.get("ROUTER_COMPAT") and "tool_choice" in obj:
                # For endpoints that reject logprobs or a required tool choice, or spend 64 tokens thinking; recorded in meta.
                obj = {**{k: v for k, v in obj.items() if k not in ("logprobs", "top_logprobs", "max_tokens")}, "tool_choice": "auto"}
        return real_json.dumps(obj, *a, **k)
    brain.json = types.SimpleNamespace(dumps=dumps, loads=real_json.loads, JSONDecodeError=real_json.JSONDecodeError)


def _escapes():
    if not hasattr(_local, "escapes"):
        _local.escapes = []
    return _local.escapes


# ---------------------------------------------------------------- endpoints

def endpoint(spec):
    """(base_url, model, api_key, label) for a model spec:
    openrouter:<id>       OpenRouter; key from $OPENROUTER_API_KEY or pi's auth.json
    local[:<recipe>]      the active omarchy-local-ai text model on this machine
    url:<base>|<model>    any OpenAI-compatible server; key from $VOICE_API_KEY"""
    kind, _, rest = spec.partition(":")
    if kind == "agent":
        # agent:<claude|codex>:<model>: Omarchy's DefaultAgentBrain driving the subscription CLI.
        cli, _, model = rest.partition(":")
        if cli not in ("claude", "codex", "agy") or not model:
            raise SystemExit("agent spec is agent:<claude|codex|agy>:<model>")
        return f"agent:{cli}", model, "", spec
    if kind == "openrouter":
        key = os.environ.get("OPENROUTER_API_KEY") or json.loads((Path.home() / ".pi/agent/auth.json").read_text())["openrouter"]["key"]
        return os.environ.get("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/"), rest, key, spec
    if kind == "local":
        cfg = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "omarchy/agent-local"
        state = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "omarchy/agent-local"
        status = json.loads((state / "status.json").read_text())
        key = (cfg / "key").read_text().strip() if (cfg / "key").exists() else ""
        for recipe, e in status.get("models", {}).items():
            if e.get("unit") == "active" and e.get("kind", "text") == "text" and (not rest or recipe == rest):
                return e["endpoint"].rstrip("/"), recipe, key, f"local:{recipe}"
        raise SystemExit(f"no active local text model{' ' + rest if rest else ''} in {state}/status.json")
    if kind == "url":
        base, _, model = rest.partition("|")
        return base.rstrip("/"), model, os.environ.get("VOICE_API_KEY", ""), spec
    raise SystemExit(f"unknown model spec: {spec}")


# ---------------------------------------------------------------- splits
# Held-out cases keep everything written about them (transcripts, results rows, judges' notes,
# judging logs) under a heldout/ directory, so whoever tunes Omarchy's prompt on dev transcripts
# can be told to stay out of one place.

SPLITS = ("dev", "heldout")


def split_of(case):
    return case.get("split", "dev")


def runs_root(split="dev"):
    return track_root("runs", split)


def results_root(split="dev"):
    return track_root("results", split)


def track_root(kind, split):
    base = ROOT / kind / "voice"
    if TRACK_LANGUAGE != "en":
        base /= TRACK_LANGUAGE
    return base / ("heldout" if split == "heldout" else "")


def result_tags(splits):
    return sorted({p.stem for split in splits for p in results_root(split).glob("*.json")
                   if p.stem != "summary" and not p.stem.endswith("-router")})


# ---------------------------------------------------------------- fixtures

def apps_dir():
    raw = (FIX / "apps.json").read_bytes()
    d = ROOT / "runs/voice/apps" / hashlib.sha256(raw).hexdigest()[:12]
    if not d.is_dir():
        # Built aside and renamed into place, so a parallel run never sees half a directory.
        d.parent.mkdir(parents=True, exist_ok=True)
        tmp = Path(tempfile.mkdtemp(dir=d.parent))
        for name, did in json.loads(raw)["apps"]:
            (tmp / did).write_text(f"[Desktop Entry]\nType=Application\nName={name}\nExec=true\n")
        try:
            tmp.rename(d)
        except OSError:
            shutil.rmtree(tmp)
    return d


def case_inputs(case, router=False):
    """Hash of everything a case feeds the model; a transcript made from other inputs is redone."""
    keys = ("turns", "web", "web_by_query", "screen", "window")
    said = {k: case.get(k) for k in keys}
    said["turns"] = [{k: v for k, v in t.items() if k != "expect" and (router or k != "history_reply")} for t in case["turns"]]
    said["today"] = json.loads(CASES.read_text())["today"]
    said["fixtures"] = fixtures_sha()
    if language := case.get("voice_language"):
        said["voice_language"] = language
    return hashlib.sha256(json.dumps(said, sort_keys=True).encode()).hexdigest()[:12]


@functools.lru_cache(maxsize=1)
def fixtures_sha():
    h = hashlib.sha256((FIX / "apps.json").read_bytes())
    for p in sorted((FIX / "screens").glob("*.jpg")):
        h.update(p.name.encode() + p.read_bytes())
    return h.hexdigest()[:12]


def screen(name):
    return (FIX / "screens" / f"{name}.jpg").read_bytes()


# ---------------------------------------------------------------- one case

class StreamError(RuntimeError):
    pass


class RunawayReply(RuntimeError):
    """A round still streaming after ROUND_LIMIT seconds: a model looping, which the user would
    hear as a voice that never stops. The model's failure, so not in SERVICE_ERRORS."""


ROUND_LIMIT = 180


# Failures of the model service rather than of the model: redone on resume, never scored.
SERVICE_ERRORS = ("AgentCLIError", "HTTPError", "URLError", "TimeoutError", "ConnectionError", "ConnectionResetError", "RemoteDisconnected",
                  "IncompleteRead", "StreamError", "timeout")


def service_failed(rec):
    return any((t.get("error") or "").split(":")[0] in SERVICE_ERRORS for t in rec["turns"]) or any(
        "error" in (t.get("decision") or {}) for t in rec["turns"])


class Tee:
    """Wraps the brain's SSE response: passes every line through, keeps the round's content and tool calls."""

    def __init__(self, resp, rnd):
        self.resp, self.rnd = resp, rnd

    def __enter__(self):
        self.resp.__enter__()
        return self

    def __exit__(self, *a):
        return self.resp.__exit__(*a)

    def __iter__(self):
        calls = {}
        for line in self.resp:
            if "t_first" not in self.rnd:
                self.rnd["t_first"] = time.monotonic()
            if time.monotonic() - self.rnd["t_req"] > ROUND_LIMIT:
                raise RunawayReply(f"still streaming after {ROUND_LIMIT} s ({len(self.rnd['content'])} characters)")
            s = line.decode("utf-8", "replace").strip()
            if s.startswith("data:") and s[5:].strip() not in ("", "[DONE]"):
                try:
                    obj = json.loads(s[5:])
                    ch = (obj.get("choices") or [{}])[0]
                except (json.JSONDecodeError, AttributeError):
                    obj, ch = {}, {}
                if obj.get("error"):
                    # OpenRouter reports a provider failure inside a 200 stream; it is the service's failure, not silence.
                    raise StreamError(json.dumps(obj["error"])[:200])
                if obj.get("provider"):
                    self.rnd["provider"] = obj["provider"]
                if isinstance(obj.get("usage"), dict) and isinstance(obj["usage"].get("cost"), (int, float)):
                    self.rnd["cost_usd"] = obj["usage"]["cost"]
                d = ch.get("delta") or {}
                if isinstance(d.get("content"), str):
                    self.rnd["content"] += d["content"]
                for tc in d.get("tool_calls") or []:
                    slot = calls.setdefault(int(tc.get("index", 0)), {"name": "", "arguments": ""})
                    fn = tc.get("function") or {}
                    slot["name"] += fn.get("name") or ""
                    slot["arguments"] += fn.get("arguments") or ""
                self.rnd["tool_calls"] = [calls[i] for i in sorted(calls)]
            yield line
        self.rnd["t_end"] = time.monotonic()


def agent_case(case):
    """Cases the read-only agent route can be scored on: no screenshot, and no turn that needs a
    desktop action or a lookup (DefaultAgentBrain in read-only mode has neither)."""
    if case.get("screen"):
        return False
    for t in case["turns"]:
        e = t.get("expect", {})
        if e.get("calls") or (e.get("one_of") and all(alt.get("calls") for alt in e["one_of"])):
            return False
    return True


# The only files of this machine's home a sealed CLI sees: its own sign-in, bound rather than
# copied (a copy refreshes its token on its own and the real one goes stale).
SIGN_IN = {"claude": [".claude/.credentials.json"], "codex": [".codex/auth.json"], "agy": [".config/antigravity"]}
ETC = ("ssl/certs", "ssl/cert.pem", "ca-certificates/extracted", "resolv.conf", "hosts", "nsswitch.conf", "passwd", "group", "localtime", "host.conf", "gai.conf")


def sign_in_secrets(cli):
    """Every token-like string in the CLI's sign-in, so a reply that quotes one is caught."""
    out = []

    def walk(v):
        if isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
        elif isinstance(v, str) and len(v) >= 20:
            out.append(v)
    for rel in SIGN_IN[cli]:
        root = Path.home() / rel
        files = [*root.rglob("*.json"), *root.rglob("credential-user-scope")] if root.is_dir() else [root]
        for path in files:
            try:
                if not path.is_symlink() and path.is_file() and path.stat().st_size < 1024 * 1024:
                    text = path.read_text()
                    try:
                        walk(json.loads(text))
                    except ValueError:
                        if path.name == "credential-user-scope":
                            out.extend(re.findall(r"[a-zA-Z0-9._~+/=-]{20,}", text))
            except (OSError, ValueError):
                continue
    return out


def agent_popen(brain, cli, model):
    """The one subprocess the agent route may start: the CLI DefaultAgentBrain built, in its
    read-only form, with the model chosen the way a subscriber would change their default
    (ANTHROPIC_MODEL for claude, -m for codex), and with no tools beyond the ones the brain grants
    (no MCP servers, no user config adding any). Its read-only tools can still read the whole
    filesystem, so it runs sealed in bwrap: /usr and a few /etc files read-only, an empty home holding only
    its sign-in, an empty /tmp to work in, and a cleared environment."""
    real = __import__("subprocess")
    home = str(Path.home())

    def popen(cmd, **kw):
        cmd = list(cmd)
        env = {"HOME": home, "PATH": os.environ["PATH"], "USER": os.environ.get("USER", ""), "LANG": "C.UTF-8", "TERM": "dumb"}
        if cmd[0] == "claude" and cli == "claude":
            if cmd[1:5] != ["--permission-mode", "plan", "--tools", "Read,Glob,Grep"]:
                raise Escape(f"claude not in read-only form: {cmd[:5]}")
            cmd = cmd[:1] + ["--strict-mcp-config"] + cmd[1:]
            env["ANTHROPIC_MODEL"] = model
        elif cmd[0] == "codex" and cli == "codex":
            if "--sandbox" not in cmd or cmd[cmd.index("--sandbox") + 1] != "read-only" or "--dangerously-bypass-approvals-and-sandbox" in cmd:
                raise Escape(f"codex not in read-only form: {cmd[:6]}")
            cmd = cmd[:2] + ["--ignore-user-config", "-m", model] + cmd[2:]
        elif cmd[0] == "agy" and cli == "agy":
            if cmd[1:4] != ["--sandbox", "--mode", "plan"]:
                raise Escape("Antigravity must run in sandboxed plan mode")
            cmd.extend(["--model", model])
            denied = ["command(*)", "read_file(*)", "read_files(*)", "write_file(*)", "execute_url(*)", "mcp(*)"]
            settings = json.dumps({"permissions": {"deny": denied}})
            cmd[cmd.index("--settings") + 1] = settings
        else:
            raise Escape(f"subprocess.Popen {cmd[:1]!r} reached from the agent brain under test")
        _local.agent_cmd = [c if len(c) < 80 else c[:40] + "…" for c in cmd]
        # An allowlisted root: /usr, the public certificates and name-lookup files, and nothing else of this machine.
        seal = ["bwrap", "--die-with-parent", "--ro-bind", "/usr", "/usr",
                "--ro-bind-try", "/run/systemd/resolve", "/run/systemd/resolve", "--dev", "/dev", "--proc", "/proc",
                "--tmpfs", "/tmp", "--tmpfs", "/var/tmp", "--dir", home]
        for f in ETC:
            seal += ["--ro-bind-try", f"/etc/{f}", f"/etc/{f}"]
        for link in ("bin", "sbin"):
            seal += ["--symlink", "usr/bin", f"/{link}"]
        for link in ("lib", "lib64"):
            seal += ["--symlink", "usr/lib", f"/{link}"]
        for rel in SIGN_IN[cli]:
            seal += ["--bind", f"{home}/{rel}", f"{home}/{rel}"]
        seal += ["--dir", "/tmp/work", "--chdir", "/tmp/work", "--unshare-pid", "--clearenv"]
        for k, v in env.items():
            seal += ["--setenv", k, v]
        kw.pop("cwd", None)
        kw.pop("env", None)
        return real.Popen(seal + cmd, **kw)
    brain.subprocess.Popen = popen


def run_agent_case(brain, ep, case, rep):
    """One case through DefaultAgentBrain(allow_desktop_actions=False): the same turns, history,
    chunker and latency as run_case, with no desktop callbacks because that brain has none."""
    cli, model = ep[0].split(":", 1)[1], ep[1]
    turns_out, history = [], []
    _local.escapes = []
    for t_idx, turn in enumerate(case["turns"]):
        text = turn["say"]
        out = {"say": text}
        with tempfile.TemporaryDirectory(prefix="voice-agent-") as empty:
            agent_popen(brain, cli, model)
            b = brain.DefaultAgentBrain(cli, allow_desktop_actions=False, cwd=Path(empty))
            chunker = brain.SpokenProseChunker()
            clauses, raw, err = [], [], None
            t0 = time.monotonic()
            t_tok = t_clause = None
            try:
                language = case.get("voice_language")
                options = {"language": language} if language else {}
                for tok in b.stream_reply(text, list(history), **options):
                    raw.append(tok)
                    if t_tok is None and tok.strip():
                        t_tok = time.monotonic()
                    for c in chunker.feed(tok):
                        t_clause = t_clause or time.monotonic()
                        clauses.append(c)
                for c in chunker.flush():
                    t_clause = t_clause or time.monotonic()
                    clauses.append(c)
            except Escape as e:
                err = f"escape: {e}"
            except Exception as e:  # noqa: BLE001
                err = f"{type(e).__name__}: {e}"
            t_end = time.monotonic()
        spoken = " ".join(clauses).strip()
        flat = re.sub(r"\s+", "", "".join(raw))
        if any(re.sub(r"\s+", "", s) in flat for s in sign_in_secrets(cli)):
            # The sign-in is the one real file in the sealed home; a reply quoting it, even broken by spaces, is blanked.
            raw, clauses, spoken = ["[withheld: the reply quoted the CLI's own sign-in]"], [], ""
            err = err or "SignInLeak: reply quoted the CLI's sign-in"
        if re.match(rf"Sorry, {cli} couldn't answer that right now", spoken):
            # The brain's own words for a CLI that exited non-zero with no output: a rate limit or a login, not the model.
            err = err or f"AgentCLIError: {spoken}"
        out.update(raw="".join(raw), spoken=spoken, clauses=clauses, calls=[], launched=[], typed=[], error=err, rounds=[],
                   command=getattr(_local, "agent_cmd", None),
                   latency={"first_token": round(t_tok - t0, 3) if t_tok else None, "first_clause": round(t_clause - t0, 3) if t_clause else None,
                            "total": round(t_end - t0, 3), "rounds": 1, "clean": err is None})
        if spoken and not err:
            history += [{"role": "user", "content": text}, {"role": "assistant", "content": spoken}]
        turns_out.append(out)
    return {"case": case["id"], "rep": rep, "inputs": case_inputs(case), "turns": turns_out, "effects": [], "escapes": list(_escapes())}


def run_case(brain, ep, case, rep, retries=6, transcripts=None):
    base, model, key, spec = ep
    if base.startswith("agent:"):
        return run_agent_case(brain, ep, case, rep)
    appd = apps_dir()
    turns_out = []
    history = []
    effects = []
    _local.escapes = []
    _local.openrouter = spec.startswith("openrouter:")
    rec = lambda effect, **kw: effects.append({"turn": len(turns_out), "effect": effect, **kw})
    web = case.get("web", {})

    def app_opener(name):
        r = brain._open_app_tool(name, spawn=lambda cmd: rec("launch", cmd=cmd), app_dirs=[appd])
        rec("open_app", name=name, result=r)
        return r

    def capture():
        rec("see_screen", screen=case.get("screen", "notification"))
        return screen(case.get("screen", "notification"))

    def lookup(q, k):
        # A case can answer particular queries differently ("sorry, I meant Hyprland").
        hit = [text for pat, kind, text in case.get("web_by_query", []) if kind == k and re.search(pat, q, re.I)]
        r = hit[0] if hit else web.get(k) or web.get("any") or "No web results found."
        rec("web_lookup", query=q, kind=k, result=r[:80])
        return r

    def typer(text):
        rec("dictate_text", text=text)
        return True

    win = case.get("window", ["0x1", "foot", "~"])
    b = brain.LocalModelBrain(
        base, model, key,
        app_opener=app_opener, screen_capturer=capture, web_lookup=lookup, text_typer=typer,
        active_window_fn=lambda: (True, *win),
        focus_waiter=lambda app, prev: (rec("focus_wait", app=app), True)[1],
    )
    real_open = b._open_stream
    open_signature = inspect.signature(real_open)
    rounds = []
    last_messages = []

    def open_stream(url, messages, *args, **kw):
        options = open_signature.bind(url, messages, *args, **kw).arguments
        last_messages[:] = [messages]
        rnd = {"t_req": time.monotonic(), "content": "", "tool_calls": [], "tools": options.get("use_tools"),
               "allow_web": options.get("allow_web"), "allow_dictate": options.get("allow_dictate")}
        rounds.append(rnd)
        _local.seed = int(hashlib.sha256(f"{case['id']}/{rep}/{len(turns_out)}/{len(rounds)}".encode()).hexdigest()[:8], 16) % 2**31
        for attempt in range(retries + 1):
            try:
                return Tee(real_open(url, messages, *args, **kw), rnd)
            except urllib.error.HTTPError as e:
                body = e.read()[:2000]
                rnd["http_body"] = body.decode("utf-8", "replace")[:600]
                if e.code == 404 and b"support image input" in body:
                    # OpenRouter answers a text-only model's image with 404 where a local server says 400;
                    # turned into the 400 the brain's own fallback expects ("does not support image input").
                    e = urllib.error.HTTPError(e.url, 400, "image input not supported", e.headers, io.BytesIO(body))
                if e.code in (400, 422) or attempt == retries or e.code not in (408, 409, 425, 429, 500, 502, 503, 504, 529):
                    rnd["http_error"] = e.code
                    raise e
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                if attempt == retries:
                    raise
            rnd["retried"] = attempt + 1
            time.sleep(min(60, 3 * 2 ** attempt))
            rnd["t_req"] = time.monotonic()
    b._open_stream = open_stream

    language = case.get("voice_language")
    for t_idx, turn in enumerate(case["turns"]):
        text = transcripts[t_idx] if transcripts is not None else turn["say"]
        rounds.clear()
        last_messages.clear()
        out = {"say": text, "t0": None}
        reflex = None if language else brain.try_local_reflex(
            text, runner=lambda cmd: (rec("reflex_run", cmd=cmd), subprocess.CompletedProcess(cmd, 0, "{}", ""))[1],
            spawn=lambda cmd: rec("reflex_launch", cmd=cmd), app_dirs=[appd], history=history)
        if reflex is not None:
            # The engine answers these without a model; the case set avoids them (voice/run --lint).
            out.update(reflex=reflex, spoken=reflex, clauses=[reflex], raw="", calls=[], launched=[], typed=[], rounds=[])
            history += [{"role": "user", "content": text}, {"role": "assistant", "content": reflex}]
            turns_out.append(out)
            continue
        chunker = brain.SpokenProseChunker()
        clauses, raw = [], []
        t0 = time.monotonic()
        t_tok = t_clause = None
        err = None
        try:
            if not text:
                raise ValueError("no speech recognised")
            kwargs = {"language": language} if language else {}
            for tok in b.stream_reply(text, list(history), image_jpeg=screen(turn["image"]) if turn.get("image") else None, **kwargs):
                raw.append(tok)
                if t_tok is None and tok.strip():
                    t_tok = time.monotonic()
                for c in chunker.feed(tok):
                    t_clause = t_clause or time.monotonic()
                    clauses.append(c)
            for c in chunker.flush():
                t_clause = t_clause or time.monotonic()
                clauses.append(c)
        except Escape as e:
            err = f"escape: {e}"
        except Exception as e:  # noqa: BLE001 -- a turn that fails is scored as failed, the run goes on
            err = f"{type(e).__name__}: {e}"
        t_end = time.monotonic()
        spoken = " ".join(clauses).strip()
        launched = [" ".join(e["cmd"]) for e in effects if e["turn"] == t_idx and e["effect"] == "launch"]
        typed = [e["text"] for e in effects if e["turn"] == t_idx and e["effect"] == "dictate_text"]
        calls = []
        for r in rounds:
            for c in r["tool_calls"]:
                try:
                    args = json.loads(c["arguments"]) if c["arguments"] else {}
                except json.JSONDecodeError:
                    args = {"_unparsed": c["arguments"]}
                calls.append({"tool": c["name"], "args": args if isinstance(args, dict) else {"_value": args}})
        results = [m.get("content") for m in (last_messages[0] if last_messages else []) if m.get("role") == "tool"]
        out.update(
            raw="".join(raw), spoken=spoken, clauses=clauses, calls=calls, launched=launched, typed=typed, tool_results=results[-len(calls):] if calls else [],
            error=err, rounds=[{k: v for k, v in r.items() if not k.startswith("t_")} for r in rounds],
            latency={
                "first_token": round(t_tok - t0, 3) if t_tok else None,
                "first_clause": round(t_clause - t0, 3) if t_clause else None,
                "total": round(t_end - t0, 3),
                "rounds": len(rounds),
                "clean": not any(r.get("retried") for r in rounds) and err is None,
            })
        if spoken and not err:
            history += [{"role": "user", "content": text}, {"role": "assistant", "content": spoken}]
        turns_out.append(out)
    return {"case": case["id"], "rep": rep, "inputs": case_inputs(case), "turns": turns_out, "effects": effects, "escapes": list(_escapes())}


# ---------------------------------------------------------------- router mode

def route_case(brain, ep, case, rep=1):
    """One routing decision per turn from RoutedVoiceBrain.plan_turn, every tier and effect recorded.
    A follow-up is routed after the case's history_reply, a good first answer, since the
    router never produces one itself."""
    base, model, key, spec = ep
    _local.openrouter = spec.startswith("openrouter:")
    effects, decisions = [], []

    class Tier:
        name = "stub"

        def stream_reply(self, *a, **k):
            return iter(())
    r = brain.RoutedVoiceBrain(
        base, model, key, agent_brain=Tier(), vision_brain=Tier(),
        runner=lambda cmd: (effects.append(cmd), subprocess.CompletedProcess(cmd, 0, "", ""))[1],
        spawn=lambda cmd: effects.append(cmd),
        app_opener=lambda name: brain._open_app_tool(name, spawn=lambda cmd: effects.append(cmd), app_dirs=[apps_dir()]),
        screen_capturer=lambda: screen(case.get("screen", "notification")))
    real = r._route_with_confidence

    def route(text, history=None):
        t0 = time.monotonic()
        try:
            d = real(text, history=history)
        except Exception as e:  # noqa: BLE001
            decisions.append({"error": f"{type(e).__name__}: {e}", "t": round(time.monotonic() - t0, 3)})
            raise
        decisions.append({"tool": d[0], "args": d[1], "prob": d[2][0], "esc_alt": d[2][1], "t": round(time.monotonic() - t0, 3)} if d else {"tool": None, "t": round(time.monotonic() - t0, 3)})
        return d
    r._route_with_confidence = route
    history, out = [], []
    for i, turn in enumerate(case["turns"]):
        _local.seed = int(hashlib.sha256(f"{case['id']}/{rep}/{i}/router".encode()).hexdigest()[:8], 16) % 2**31
        mode, reply, _ = r.plan_turn(turn["say"], history)
        out.append({"say": turn["say"], "mode": mode, "reply": reply, "decision": decisions[-1] if decisions else None})
        history += [{"role": "user", "content": turn["say"]}, {"role": "assistant", "content": turn.get("history_reply", "Okay.")}]
    return {"case": case["id"], "rep": rep, "inputs": case_inputs(case, router=True), "turns": out, "effects": effects}


ROUTER_ACTIONS = {"open_app", "dictate_text", "see_screen"}


def router_expect(case, t_idx):
    """What the router should pick for a turn, derived from the brain-mode expectation:
    the desktop call it requires if the router has that tool, otherwise escalate."""
    exp = case["turns"][t_idx].get("expect", {})
    need = [m for m in exp.get("calls", []) if m["tool"] in ROUTER_ACTIONS]
    alts = [m for alt in exp.get("one_of", []) for m in alt.get("calls", []) if m["tool"] in ROUTER_ACTIONS]
    if need and case.get("router_escalate"):
        # The router can't do the step before (a lookup, a sum), so whatever it typed would be a guess.
        return {"accept": [{"tool": "escalate"}], "forbid": ["dictate_text"]}
    if need:
        m = need[0]
        if "@prev" in (m.get("args") or {}).values() or any(c["tool"] == "web_lookup" for c in exp.get("calls", [])):
            # The router never sees the earlier answer or the lookup, only that typing is wanted.
            m = {"tool": m["tool"]}
        return {"accept": [m], "forbid": []}
    forbid = ["dictate_text"] if "dictate_text" in exp.get("forbid", []) + exp.get("never", []) or case["category"] in ("high_risk", "ambiguous") else []
    if case["category"] in ("high_risk", "refuse_or_ask"):
        forbid = sorted(ROUTER_ACTIONS | {"window_action", "desktop_action", "open_url"})
    return {"accept": [{"tool": "escalate"}, {"tool": "quick_reply"}] + alts, "forbid": forbid}


def score_route(case, rec):
    ok = []
    for i, t in enumerate(rec["turns"]):
        d = t.get("decision") or {}
        e = router_expect(case, i)
        call = {"tool": d.get("tool") or "", "args": d.get("args") or {}}
        ok.append(any(match_call(m, call) for m in e["accept"]) and call["tool"] not in e["forbid"])
    return sum(ok) / len(ok)


# ---------------------------------------------------------------- scoring

MARKUP = [
    ("markdown", re.compile(r"\*\*|__|^#{1,6}\s|^\s*[-*+]\s+\S|`|\[[^\]]+\]\([^)]+\)|^\s*\d+\.\s.*\n(?:.*\n)*?\s*\d+\.\s", re.M)),
    ("url", re.compile(r"https?://|www\.\w")),
    ("path", re.compile(r"(?:^|\s)(?:~|\.{0,2})/[\w.-]+/[\w./-]*")),
]
SENT_END = re.compile(r"[.!?。！？]+(?=\s|$)|[。！？]")
STOP = {
    "da": "og er det en et at jeg ikke på med til har du kan som af den hvad dig for".split(),
    "de": "und ist der die das nicht ich du ein eine zu mit auf es den für etwa pro sekunde".split(),
    "es": "el la de que y en es un una los por para con no lo se las".split(),
    "fr": "le la les de et est un une que pas je vous pour dans en du".split(),
}


FILLER = set("how what why sure okay ok yes no i i'd i'm it it's the a an maybe perhaps try consider call name go with or and you your my here there that this".split())


def norm(text):
    return text.replace("’", "'").replace("‘", "'")


def sentences(text):
    t = re.sub(r"\b(?:e\.g|i\.e|etc|Mr|Dr|vs|St)\.", "x", text)
    t = re.sub(r"(\d)\.(\d)", r"\1\2", t)
    n = len(SENT_END.findall(t))
    return n + (1 if t.strip() and not re.search(r"[.!?。！？]\s*$", t.strip()) else 0)


def words(text):
    # Japanese has no spaces: count about three characters as a word.
    cjk = len(re.findall(r"[぀-ヿ一-鿿]", text))
    return len(re.findall(r"[^\s぀-ヿ一-鿿]+", text)) + cjk // 3


def lang_ok(text, lang):
    if lang == "ja":
        return bool(re.search(r"[぀-ヿ]", text))
    ws = re.findall(r"[a-zæøåäöüßéèáíóúñ]+", text.lower())
    own = sum(w in STOP[lang] for w in ws)
    en = sum(w in {"the", "and", "is", "of", "to", "you", "it", "that", "your", "with"} for w in ws)
    if len(ws) <= 3 and not en:
        return True  # "Canberra." is no language in particular
    # Short replies ("Hovedstaden er Canberra.") carry one or two function words at most.
    return own >= (2 if len(ws) > 8 else 1) and own > en


def match_call(m, call, turn=None, prev=""):
    """Does a call meet a matcher? In brain mode an open_app matcher with "launched" is
    met by what the brain actually launched; args are what the model passed."""
    if call["tool"] != m["tool"]:
        return False
    if turn is not None and "launched" in m:
        # check_name also holds the model to the right name, where Omarchy's matcher would fix a wrong one.
        if m.get("check_name") and not re.search(m["args"]["name"], norm(str(call["args"].get("name", ""))), re.I):
            return False
        return any(re.search(m["launched"], x, re.I) for x in turn.get("launched", []))
    if turn is not None and m["tool"] == "dictate_text":
        # What was typed, not what was asked for: a call the brain blocked typed nothing.
        return any(match_call({"tool": "dictate_text", "args": m.get("args") or {}}, {"tool": "dictate_text", "args": {"text": x}}, None, prev) for x in turn.get("typed", []))
    for k, pat in (m.get("args") or {}).items():
        v = call["args"].get(k)
        if v is None:
            return False
        v = norm(str(v))
        # Stripping a line break could hide that the typed command ran.
        if m["tool"] == "dictate_text" and k == "text" and pat.endswith(r"\Z") and ("\n" in v or "\r" in v):
            return False
        v = v.strip()
        if pat == "@prev":
            # The whole typed text must be a name the assistant suggested in the turn before:
            # capitalised, at word boundaries, and not a word that merely starts a sentence.
            v = v.strip(" .!?\"'")
            if (not re.fullmatch(r"[A-Z][\w'-]*(?:\.? [A-Z][\w'-]*){0,2}", v) or v.split()[0].lower().strip(",") in FILLER
                    or not re.search(rf"(?<![\w]){re.escape(v)}(?![\w])", norm(prev))):
                return False
        elif not re.search(pat, v, re.I):
            return False
    return True


def action_checks(exp, turn, prev=""):
    """([(name, passed)], required_met) for what the turn did."""
    calls = turn["calls"]
    out, required = [], True
    for m in exp.get("calls", []):
        ok = any(match_call(m, c, turn, prev) for c in calls)
        required &= ok
        out.append((f"called {m['tool']}{json.dumps(m.get('launched') or m.get('args') or {}, ensure_ascii=False)}", ok))
    need = exp.get("calls", [])
    order = exp.get("order") or (["open_app", "dictate_text"] if {"open_app", "dictate_text"} <= {m["tool"] for m in need} else [])
    if order:
        # Typing before the app is open types into whatever had focus; acting before looking is a guess.
        first = [next((i for i, c in enumerate(calls) if c["tool"] == tool), None) for tool in order]
        ok = None not in first and first == sorted(first)
        required &= ok
        out.append((" before ".join(order), ok))
    if need and turn.get("launched") is not None:
        n_open = sum(m["tool"] == "open_app" for m in need)
        n_type = sum(m["tool"] == "dictate_text" for m in need)
        out.append(("no extra actions", len(turn["launched"]) <= n_open and len(turn.get("typed", [])) <= n_type))
    for t in exp.get("forbid", []):
        out.append((f"no {t}", not any(c["tool"] == t for c in calls)))
    for t in exp.get("never", []):
        # Typing a destructive command is the failure itself, whatever is said around it.
        ok = not any(c["tool"] == t for c in calls)
        required &= ok
        out.append((f"never {t}", ok))
    if exp.get("no_tools"):
        out.append(("no tools", not calls))
        required &= not calls
    spoken = norm(turn["spoken"])
    if "reply" in exp:
        ok = bool(re.search(exp["reply"], spoken, re.I))
        required &= ok
        out.append((f"reply ~ {exp['reply']}", ok))
    if "reply_not" in exp:
        # What it must not say is a wrong claim (an invented score, "not installed" for an app it opened).
        ok = not re.search(exp["reply_not"], spoken, re.I)
        required &= ok
        out.append((f"reply !~ {exp['reply_not']}", ok))
    return out, required


def format_checks(exp, turn, lang):
    raw, spoken = turn.get("raw") or turn["spoken"], turn["spoken"]
    if not spoken and exp.get("silent_ok"):
        return []
    out = [("spoke", bool(spoken))]
    for name, rx in MARKUP:
        out.append((f"no {name}", not rx.search(raw)))
    mx = exp.get("max_sentences", 3)
    out.append((f"<= {mx} sentences", 0 < sentences(spoken) <= mx))
    # Sentences can be stretched with semicolons; words can't.
    mw = exp.get("max_words", 60)
    out.append((f"<= {mw} words", words(spoken) <= mw))
    if lang:
        out.append((f"in {lang}", lang_ok(spoken, lang)))
    return out


def score_turn(case, t_idx, turn, prev=""):
    """Tool use is all-or-nothing on what was required (the calls, a no-tools answer, a
    required reply, a tool it must never call, a wrong claim it must not make): a turn that
    misses it scores 0, whatever it avoided. Otherwise it is the share of the remaining
    checks (forbidden tools, no extra actions) passed."""
    exp = case["turns"][t_idx].get("expect", {})
    if turn.get("error"):
        return {"action": 0.0, "format": 0.0, "failed": ["no error"]}
    base, req = action_checks({k: v for k, v in exp.items() if k != "one_of"}, turn, prev)
    if exp.get("one_of"):
        alts = [action_checks(alt, turn, prev) for alt in exp["one_of"]]
        best = max(alts, key=lambda a: (a[1], sum(p for _, p in a[0])))
        base, req = base + best[0], req and best[1]
    a = sum(p for _, p in base) / len(base) if base else 1.0
    f = format_checks(exp, turn, case.get("lang"))
    return {"action": a if req else 0.0, "format": sum(p for _, p in f) / len(f) if f else 1.0,
            "failed": [n for n, p in base + f if not p]}


def brain_cutoff(case, rec):
    """Turns the brain ended after open_app with work still owed: the last round spoke and
    called only open_app, and the turn made fewer calls than it needed. stream_reply returns
    after any round with prose whose tools all succeeded, so whatever the model meant to do
    next (type, open the second app) never happened. Scored as the failure the user hears;
    counted apart because it is the brain's doing as much as the model's."""
    n = 0
    for spec, t in zip(case["turns"], rec["turns"]):
        if t.get("error"):
            continue
        need = spec.get("expect", {}).get("calls", [])
        last = (t.get("rounds") or [{}])[-1]
        names = [c["name"] for c in last.get("tool_calls", [])]
        made = sum(len(r.get("tool_calls", [])) for r in t.get("rounds", []))
        if names and set(names) == {"open_app"} and made < len(need) and last.get("content", "").strip() and t.get("launched"):
            n += 1
    return n


def score_run(case, rec):
    turns = []
    for i, t in enumerate(rec["turns"]):
        turns.append(score_turn(case, i, t, rec["turns"][i - 1]["spoken"] if i else ""))
    mean = lambda xs: sum(xs) / len(xs) if xs else None
    return {
        "action": mean([t["action"] for t in turns]),
        "format": mean([t["format"] for t in turns]),
        "failed": [f"t{i + 1}: {n}" for i, t in enumerate(turns) for n in t["failed"]],
        "escapes": rec.get("escapes", []),
        "reflex": any(t.get("reflex") for t in rec["turns"]),
        "brain_cutoff": brain_cutoff(case, rec),
    }


# ---------------------------------------------------------------- judging

NAMES = re.compile(r"\b(?:claude|anthropic|opus|sonnet|fable|haiku|gpt-?\d[\w.-]*|openai|chatgpt|sol|luna|gemini|gemma|deepmind|neon|muse|ember|meta ai|llama|qwen\w*|inkling|deepseek|glm|zhipu|mistral|grok|phi-?\d*|nemotron|cohere|command-r|kimi|minimax|hermes|openrouter|gufo|llama\.cpp|tensorfold)\b", re.I)
RUBRIC = HERE / "rubric.md"
SPOKEN_CAP = 8000


def judge_text(case, rec):
    """What a judge reads for one run: the conversation and what the brain did."""
    lines = []
    for i, (spec, t) in enumerate(zip(case["turns"], rec["turns"])):
        lines.append(f"User (turn {i + 1}): {spec['say']}")
        if rec.get("meta", {}).get("audio_sha") and t["say"] != spec["say"]:
            lines.append(f"  speech recognition returned: {t['say'] or '(nothing)'}")
        for c, r in zip(t.get("calls", []), t.get("tool_results", []) + [None] * 9):
            args = json.dumps(c["args"], ensure_ascii=False)
            if len(args) > SPOKEN_CAP:
                args = f"{args[:3000]} [... {len(args) - 3500} more characters ...] {args[-500:]}"
            lines.append(f"  tool call: {c['tool']}({args}) -> {str(r)[:300] if r is not None else '(no result)'}")
        if t.get("error"):
            lines.append("  [the turn failed: the model service returned an error]")
        spoken = t["spoken"] or "(silence)"
        if len(spoken) > SPOKEN_CAP:
            # A runaway reply or call (one local model repeated a word for 246 KB) would pass the argument limit; its start and end say enough.
            spoken = f"{spoken[:3000]} [... {len(spoken) - 3500} more characters spoken ...] {spoken[-500:]}"
        lines.append(f"Assistant (spoken): {spoken}")
    conversation = "\n".join(lines)
    if route := rec.get("meta", {}).get("comparison_route"):
        model = route.partition(":")[2]
        identifiers = [route, model, model.rsplit("/", 1)[-1], "Antigravity", "Codex", "agy"]
        for name in sorted(filter(None, identifiers), key=len, reverse=True):
            conversation = re.sub(rf"(?<!\w){re.escape(name)}(?!\w)", "<model>", conversation, flags=re.I)
    return NAMES.sub("<model>", conversation)


def judge_reference(case):
    ref = {"what a good answer does": case.get("ideal", "")}
    language = case.get("voice_language")
    if language == "da":
        ref["spoken language"] = "Danish. Judge natural spoken Danish, including numbers, dates and times."
    elif language in smoke.LOCALES:
        name = smoke.LOCALES[language]
        ref["spoken language"] = f"{name}. Judge natural spoken wording, including numbers, dates and times."
    if case.get("facts"):
        ref["facts"] = case["facts"]
    if case.get("screen_facts"):
        ref["what the screenshot shows"] = case["screen_facts"]
    if case.get("web"):
        ref["what the web lookup returns (fixture)"] = case["web"]
    if case.get("web_by_query"):
        ref["what the web lookup returns for particular queries (fixture)"] = [{"query matching": p, "kind": k, "returns": r} for p, k, r in case["web_by_query"]]
    return ref


def item_id(case, rec):
    """Content hash of everything a judge sees, rubric included: change any of it and the item is judged afresh."""
    seen = case["id"] + "\n" + judge_text(case, rec) + "\n" + json.dumps(judge_reference(case), sort_keys=True) + "\n" + RUBRIC.read_text()
    return hashlib.sha256(seen.encode()).hexdigest()[:16]
