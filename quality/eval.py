#!/usr/bin/env python3
"""The cheap first gate: is a model served correctly, and is it any good, before the expensive make runs.

usage: eval.py <label> <base-url> <model-id> <suite> [n]
  suites: gsm8k (first 250), humaneval (164), needle64k, needle200k, same
  env: EVAL_KEY (the API key; default: ~/.config/omarchy/agent-local/key), EVAL_EFFORT (reasoning_effort, default
  "low"; empty to send none), EVAL_WORKERS (parallel requests, default 4).
Any OpenAI-compatible endpoint: <base-url> is the part before /chat/completions, e.g. http://127.0.0.1:11435/v1.
Greedy (temperature 0), the same requests for every model. Answers go to $EVAL_DATA/quality/<label>/<suite>.jsonl;
HumanEval's code is executed later by run in a container with no network, never here.
"""
import concurrent.futures as cf, json, os, random, re, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request

LABEL, BASE, MODEL, SUITE = sys.argv[1:5]
ENDPOINT_ID = os.environ.get("EVAL_ENDPOINT_ID", BASE)
N = int(sys.argv[5]) if len(sys.argv) > 5 else 0
HERE = os.path.dirname(os.path.abspath(__file__))
NATIVE = BASE.removeprefix("agent:") if BASE.startswith("agent:") else None
KEY = None if NATIVE else (os.environ.get("EVAL_KEY") or open(os.path.expanduser("~/.config/omarchy/agent-local/key")).read().strip())
EFFORT = os.environ.get("EVAL_EFFORT", "low")
OUTDIR = f"{os.environ.get('EVAL_DATA', os.path.join(HERE, '..', 'data'))}/quality/{LABEL}"
os.makedirs(OUTDIR, exist_ok=True)
OUT = f"{OUTDIR}/{SUITE}.jsonl"
LIMIT = re.compile(r"usage limit|quota|rate.limit|too many requests|\b429\b", re.I)


class ServiceLimit(RuntimeError):
  pass


def native_chat(messages, timeout):
  prompt = "\n\n".join(message["content"] for message in messages)
  with tempfile.TemporaryDirectory(prefix="quality-native-") as work:
    if NATIVE == "claude":
      command = ["claude", "-p", "--model", MODEL, "--tools", "", "--strict-mcp-config",
                 "--no-session-persistence", "--setting-sources", "", "--output-format", "json"]
    elif NATIVE == "codex":
      command = ["codex", "exec", "--ignore-user-config", "--ephemeral", "--skip-git-repo-check",
                 "--sandbox", "read-only", "--disable", "shell_tool", "-m", MODEL, "-o", "answer", "-"]
    elif NATIVE == "agy":
      settings = {"permissions": {"deny": ["command(*)", "read_file(*)", "write_file(*)", "execute_url(*)", "mcp(*)"]}}
      command = ["agy", "--sandbox", "--mode", "plan", "--disable-slash-commands", "--model", MODEL,
                 "--settings", json.dumps(settings), "--input-format", "stream-json", "--output-format", "stream-json"]
      prompt = json.dumps({"event": "user", "message": {"content": prompt}}) + "\n"
    else:
      raise ValueError("Unknown subscription CLI")
    started = time.monotonic()
    call = subprocess.run(command, input=prompt, cwd=work, text=True, capture_output=True, timeout=timeout)
    if call.returncode:
      if LIMIT.search(call.stderr + call.stdout):
        raise ServiceLimit("Subscription service limit")
      raise RuntimeError(f"{NATIVE} exited {call.returncode}")
    if NATIVE == "claude":
      text = json.loads(call.stdout)["result"]
    elif NATIVE == "codex":
      with open(os.path.join(work, "answer")) as reply:
        text = reply.read()
    else:
      events = list(map(json.loads, call.stdout.splitlines()))
      deltas = [event.get("step_update", {}).get("text_delta", "") for event in events
                if event.get("step_update", {}).get("step_type") == "agent_response"]
      text = "".join(deltas) or next((event["result"].get("response", "") for event in reversed(events)
                                     if event.get("event") == "result"), "")
    if not text:
      raise RuntimeError("The subscription CLI returned no answer")
  return {"content": text, "reasoning": "", "finish": None, "usage": None, "seconds": round(time.monotonic() - started, 2)}


def chat(messages, max_tokens=8192, effort=None, timeout=1800):
  if NATIVE:
    return native_chat(messages, timeout)
  body = {"model": MODEL, "messages": messages, "max_tokens": max_tokens, "temperature": 0}
  effort = EFFORT if effort is None else effort
  if effort:
    body["reasoning_effort"] = effort
  req = urllib.request.Request(f"{BASE.rstrip('/')}/chat/completions", json.dumps(body).encode(),
                               {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
  t = time.time()
  d = json.load(urllib.request.urlopen(req, timeout=timeout))
  m = d["choices"][0]["message"]
  return {"content": m.get("content") or "", "reasoning": m.get("reasoning_content") or m.get("reasoning") or "",
          "finish": d["choices"][0].get("finish_reason"), "usage": d.get("usage"), "seconds": round(time.time() - t, 2)}


def rows(name, n):
  data = json.load(open(f"{HERE}/data/{name}.json"))
  return data[:n] if n else data


def gsm8k(i, row):
  q = row["question"] + "\n\nSolve this, then end your reply with a final line of the form 'Answer: <number>'."
  r = chat([{"role": "user", "content": q}])
  want = row["answer"].split("####")[-1].strip().replace(",", "")
  got = re.findall(r"Answer:\s*\$?\s*(-?[\d,]*\.?\d+)", r["content"])
  got = got[-1].replace(",", "") if got else None
  ok = got is not None and float(got) == float(want)
  return {"i": i, "want": want, "got": got, "ok": ok, **r}


def humaneval(i, row):
  q = ("Complete this Python function. Reply with the whole function, and any imports it needs, in one ```python block.\n\n"
       "```python\n" + row["prompt"] + "```")
  r = chat([{"role": "user", "content": q}])
  blocks = re.findall(r"```(?:python)?\n(.*?)```", r["content"], re.S)
  code = max(blocks, key=len) if blocks else r["content"]
  return {"i": i, "task_id": row["task_id"], "entry_point": row["entry_point"], "test": row["test"],
          "prompt": row["prompt"], "code": code, **r}


def needle(i, total_tokens):
  """Five facts hidden at set depths in ~total_tokens of the Omarchy manual; ask for one."""
  filler = open(f"{HERE}/data/filler.txt").read()
  rng = random.Random(1000 + i)
  chars = int(total_tokens * 3.3)
  text = (filler * (chars // len(filler) + 1))[:chars]
  facts = {}
  for depth in (0.1, 0.3, 0.5, 0.7, 0.9):
    city = rng.choice(["Aarhus", "Lisbon", "Kyoto", "Quito", "Tromsø", "Nairobi", "Hobart", "Tbilisi", "Oaxaca", "Bergen"])
    facts[depth] = (city, str(rng.randint(100000, 999999)))
  pieces, last = [], 0
  for depth, (city, code) in sorted(facts.items()):
    cut = text.rfind("\n", 0, int(len(text) * depth)) + 1 or int(len(text) * depth)
    pieces += [text[last:cut], f"\nThe locker code for the {city} office is {code}.\n"]
    last = cut
  pieces.append(text[last:])
  depth = (0.1, 0.3, 0.5, 0.7, 0.9)[i % 5]
  city, code = facts[depth]
  # Asking by city alone would be ambiguous if two depths drew the same one; ask for the code nearest that depth.
  dupes = [d for d, (c, _) in facts.items() if c == city]
  q = "".join(pieces) + (f"\n\nWhat is the locker code for the {city} office? Reply with the six digits only." if len(dupes) == 1
                         else f"\n\nThe locker code for the {city} office appears more than once; give the one at about {int(depth*100)}% of the text. Reply with the six digits only.")
  r = chat([{"role": "user", "content": q}], max_tokens=4096, timeout=3600)
  got = re.findall(r"\b\d{6}\b", r["content"])
  return {"i": i, "depth": depth, "want": code, "got": got[-1] if got else None, "ok": bool(got) and got[-1] == code, **r}


# Not scored: twenty everyday prompts answered greedily with no reasoning, so two engines serving the same weights can
# be compared answer for answer (run's --same-as). A difference means one of them serves the model wrong.
SAME = [
  "Write a Python function that merges overlapping intervals, with a short docstring.",
  "Explain in three sentences why the sky is blue.",
  "Write a bash one-liner that lists the ten largest files under the current directory.",
  "Translate to German: The meeting moved to Thursday because the projector broke.",
  "Write a haiku about a lighthouse in winter.",
  "Give a JSON object describing a book with title, author, year and three tags.",
  "What is 17 * 23? Show the working briefly.",
  "Write a Ruby class for a stack with push, pop and peek.",
  "List five differences between TCP and UDP as bullet points.",
  "Write a SQL query that finds the second highest salary in an employees table.",
  "Summarize the plot of Hamlet in four sentences.",
  "Write a regular expression that matches ISO 8601 dates and explain it.",
  "Write a Go function that reverses a string with Unicode characters correctly.",
  "Give three tips for writing clear commit messages.",
  "Write a JavaScript debounce function.",
  "Explain what a hash map is to a twelve-year-old.",
  "Write a short product description for a mechanical keyboard.",
  "Write a Python generator that yields Fibonacci numbers.",
  "Describe the CAP theorem in two paragraphs.",
  "Write a limerick about a cat who learns to code.",
]


def same(i, prompt):
  r = chat([{"role": "user", "content": prompt}], max_tokens=512, effort="none")
  return {"i": i, "prompt": prompt, **r}


def main():
  workers = int(os.environ.get("EVAL_WORKERS", "4"))
  if SUITE == "gsm8k":
    work, fn = list(enumerate(rows("gsm8k-test-250", N or 250))), gsm8k
  elif SUITE == "humaneval":
    work, fn = list(enumerate(rows("humaneval-test", N))), humaneval
  elif SUITE in ("needle64k", "needle200k"):
    total = {"needle64k": 60000, "needle200k": 190000}[SUITE]
    work, fn, workers = [(i, total) for i in range(N or 10)], needle, 1
  elif SUITE == "same":
    work, fn, workers = list(enumerate(SAME[:N] if N else SAME)), same, 1
  else:
    sys.exit(f"unknown suite {SUITE}")
  # Answers are kept per label; a label holds one model's answers only, and a
  # failed request is asked again rather than kept as a wrong answer.
  old = [json.loads(l) for l in open(OUT) if l.strip().endswith("}")] if os.path.exists(OUT) else []
  if any((r.get("model"), r.get("base"), r.get("effort", "low")) != (MODEL, ENDPOINT_ID, EFFORT) for r in old):
    sys.exit(f"{OUT} holds answers from another model, endpoint or effort: use another label")
  old = [r for r in old if "error" not in r]
  with open(OUT, "w") as f:
    f.writelines(json.dumps(r) + "\n" for r in old)
  done = {r["i"] for r in old}
  work = [w for w in work if w[0] not in done]

  limited = threading.Event()

  def safe(w):
    try:
      if limited.is_set():
        return None
      return fn(*w)
    except (ServiceLimit, urllib.error.HTTPError) as e:
      if isinstance(e, ServiceLimit) or e.code == 429:
        limited.set()
        return None
      return {"i": w[0], "ok": False, "error": f"HTTP {e.code}", "content": ""}
    except Exception as e:  # A failed request is a wrong answer, recorded, not a crashed gate.
      return {"i": w[0], "ok": False, "error": str(e)[:300], "content": ""}

  with open(OUT, "a") as out, cf.ThreadPoolExecutor(workers) as pool:
    for res in pool.map(safe, work):
      if res is not None:
        out.write(json.dumps({"model": MODEL, "base": ENDPOINT_ID, "effort": EFFORT, **res}) + "\n")
        out.flush()
  if limited.is_set():
    print(f"{LABEL} {SUITE}: service limit", file=sys.stderr)
    sys.exit(3)
  results = [json.loads(l) for l in open(OUT)]
  if results and all("error" in r for r in results):
    sys.exit(f"{LABEL} {SUITE}: every request failed ({results[0]['error'][:200]})")
  if SUITE == "same" or SUITE == "humaneval":
    print(f"{LABEL} {SUITE}: {len(results)} answers")
  else:
    print(f"{LABEL} {SUITE}: {sum(bool(r.get('ok')) for r in results)}/{len(results)}")


main()
