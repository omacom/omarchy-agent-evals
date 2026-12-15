#!/usr/bin/python3
"""Expose one MCP tool whose commands go over loopback to a worker's existing gate."""
import json
import os
import sys
from urllib.error import URLError
from urllib.request import Request

from subscription_driver import relay_request


TOOL = {"name": "desktop", "description": "Run one Omarchy computer or browser command in the assigned worker. "
        "Quote arguments as in bash. Shell expansions and pipelines are unavailable.",
        "inputSchema": {"type": "object", "properties": {"command": {"type": "string", "maxLength": 4096}},
                        "required": ["command"], "additionalProperties": False}}


def request_result(method, params, port):
    if method == "initialize":
        return {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}},
                "serverInfo": {"name": "omarchy-worker", "version": "1"}}
    if method == "ping":
        return {}
    if method == "tools/list":
        relay_request(Request(f"http://127.0.0.1:{port}/listed",
                              headers={"Authorization": "Bearer " + os.environ["EVAL_GATE_TOKEN"]}), 3)
        return {"tools": [TOOL]}
    if method != "tools/call":
        raise LookupError
    arguments = params.get("arguments", {})
    command = arguments.get("command") if isinstance(arguments, dict) else None
    if (params.get("name") != TOOL["name"] or not isinstance(command, str)
            or not 0 < len(command) <= 4096 or set(arguments) != {"command"}):
        raise ValueError
    try:
        return relay_request(Request(f"http://127.0.0.1:{port}/desktop", data=json.dumps({"command": command}).encode(),
                                     headers={"Content-Type": "application/json",
                                              "Authorization": "Bearer " + os.environ["EVAL_GATE_TOKEN"]}), 35)
    except (OSError, ValueError, URLError):
        return {"content": [{"type": "text", "text": "The worker gate did not answer."}], "isError": True}


def serve(port):
    for line in sys.stdin:
        call = json.loads(line)
        if "id" not in call:
            continue
        response = {"jsonrpc": "2.0", "id": call["id"]}
        try:
            response["result"] = request_result(call.get("method"), call.get("params", {}), port)
        except LookupError:
            response["error"] = {"code": -32601, "message": "Unknown MCP method"}
        except (AttributeError, ValueError):
            response["error"] = {"code": -32602, "message": "Invalid MCP arguments"}
        except OSError:
            response["error"] = {"code": -32603, "message": "Worker gate is not available"}
        print(json.dumps(response, separators=(",", ":")), flush=True)


if __name__ == "__main__":
    port = int(sys.argv[1])
    if not 1 <= port <= 65535:
        raise SystemExit("Invalid worker relay port")
    serve(port)
