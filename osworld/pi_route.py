#!/usr/bin/env python3
"""Run Pi on a worker against a keyless loopback model relay."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from actor import Actor
from control_inputs import private_root, verified_path
from track import MAX_SECONDS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("relay_port", type=int)
    parser.add_argument("model_id")
    parser.add_argument("context", type=int)
    parser.add_argument("max_tokens", type=int)
    parser.add_argument("attempt", type=Path)
    parser.add_argument("--seconds", type=int, default=MAX_SECONDS)
    parser.add_argument("--thinking", choices=("low", "high", "xhigh"), default="high")
    parser.add_argument("--browser-hosts", type=Path)
    parser.add_argument("--started", type=Path)
    args = parser.parse_args()
    if (not 1024 <= args.relay_port <= 65535 or not 0 < args.seconds <= MAX_SECONDS
            or not 0 < args.max_tokens < args.context or not re.fullmatch(r"[a-z0-9][a-z0-9.-]*", args.model_id)):
        parser.error("Invalid loopback port, limit or pinned model identity")
    actor = Actor()
    prompt = sys.stdin.read().strip()
    if not prompt:
        parser.error("Read the trial prompt on standard input")

    root = private_root()
    attempt = verified_path(root, args.attempt)
    attempt.mkdir(mode=0o700)
    listeners = subprocess.check_output(["/usr/bin/ss", "-H", "-ltn", f"sport = :{args.relay_port}"],
                                        text=True, timeout=5)
    if {line.split()[3] for line in listeners.splitlines()} != {f"127.0.0.1:{args.relay_port}"}:
        raise ValueError("The inference relay must listen only on worker IPv4 loopback")
    rules = (
        f"table inet osworld_inference_{args.relay_port} {{\n"
        "  chain output {\n"
        "    type filter hook output priority 0;\n"
        f"    meta skuid {actor.uid} tcp dport {args.relay_port} reject\n"
        "  }\n"
        "}\n"
    )
    subprocess.run(["/usr/bin/sudo", "-n", "/usr/bin/nft", "-f", "-"],
                   input=rules, text=True, check=True, timeout=5)
    probe = actor.run(["/usr/bin/python3", "-I", "-c",
                       "import socket, sys\n"
                       "try:\n"
                       "    socket.create_connection(('127.0.0.1', int(sys.argv[1])), 2).close()\n"
                       "except ConnectionRefusedError:\n"
                       "    sys.exit(42)\n",
                       str(args.relay_port)], check=False, timeout=5)
    if probe.returncode != 42:
        raise RuntimeError("The desktop UID was not refused by the worker's relay firewall")
    agent_dir = attempt / "pi"
    agent_dir.mkdir(mode=0o700)
    model = {"id": args.model_id, "name": args.model_id, "input": ["text", "image"], "reasoning": True,
             "contextWindow": args.context, "maxTokens": args.max_tokens,
             "thinkingLevelMap": {"minimal": "low", "medium": "high", "xhigh": "xhigh"},
             "samplingParams": {"temperature": 1.0, "top_p": 0.95, "top_k": 20}}
    provider = {"baseUrl": f"http://127.0.0.1:{args.relay_port}/v1", "apiKey": "none",
                "api": "openai-completions", "models": [model]}
    gate = str(Path(__file__).with_name("native_desktop.py").resolve())
    server = {"command": "/usr/bin/python3", "args": ["-E", "-s", gate, str(attempt / "tools.jsonl"),
                                                     "--seconds", str(args.seconds)], "exposure": "direct"}
    if args.browser_hosts is not None:
        server["args"] += ["--browser-hosts", str(verified_path(root, args.browser_hosts))]
    if args.started is not None:
        server["args"] += ["--started", str(verified_path(root, args.started))]
    (agent_dir / "models.json").write_text(json.dumps({"providers": {"osworld-loopback": provider}}))
    (agent_dir / "mcp.json").write_text(json.dumps({"mcpServers": {"omarchy": server}}))
    env = {"HOME": str(attempt), "PATH": "/usr/bin", "LANG": "C.UTF-8"}
    command = ["/usr/bin/pi", "--agent-dir", str(agent_dir), "--offline", "--no-approve", "--no-extensions",
               "--extension", "builtin:mcp",
               "--no-builtin-tools", "--tools", "mcp__omarchy__desktop", "--no-context-files", "--no-session",
               "--no-skills", "--no-prompt-templates", "--no-themes", "--model", f"osworld-loopback/{args.model_id}",
               "--thinking", args.thinking, "--mode", "json", "-p", "--", prompt]
    os.execve("/usr/bin/timeout", ["/usr/bin/timeout", "-k", "5", str(args.seconds), *command], env)


if __name__ == "__main__":
    main()
