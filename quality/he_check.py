#!/usr/bin/env python3
# Runs inside the sandbox container: each HumanEval answer with its tests, 10 s each. usage: he_check.py <answers.jsonl>
import json, subprocess, sys, tempfile, os
results = [json.loads(l) for l in open(sys.argv[1])]
passed = 0
for r in results:
  if "test" not in r:  # the request failed: no code to run
    print(json.dumps({"task_id": r.get("task_id"), "ok": False}))
    continue
  prog = r["code"] + "\n\n" + r["test"] + f"\n\ncheck({r['entry_point']})\n"
  if f"def {r['entry_point']}" not in r["code"]:
    prog = r["prompt"] + r["code"] + "\n\n" + r["test"] + f"\n\ncheck({r['entry_point']})\n"
  with tempfile.NamedTemporaryFile("w", suffix=".py", dir="/tmp", delete=False) as f:
    f.write(prog)
  try:
    ok = subprocess.run([sys.executable, f.name], capture_output=True, timeout=10).returncode == 0
  except subprocess.TimeoutExpired:
    ok = False
  os.unlink(f.name)
  passed += ok
  print(json.dumps({"task_id": r["task_id"], "ok": ok}))
print(f"PASSED {passed}/{len(results)}", file=sys.stderr)
