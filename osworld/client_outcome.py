"""Classify a subscription or Pi session from its CLI events and exit status."""

from hashlib import file_digest
import json
import re


LIMIT = re.compile(r"usage.limit|rate.limit|session.limit|hit your limit|quota exceeded|too many requests|"
                   r"insufficient (credit|balance)|overloaded|\b429\b", re.IGNORECASE)


def client_outcome(path, client, status):
    completed = False
    failure = None
    with path.open() as stream:
        for line in stream:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                if status == 124 and not line.endswith("\n"):
                    break
                raise ValueError("The CLI trace contains a malformed event") from None
            kind = event.get("type")
            if client == "sol":
                if kind in {"error", "turn.failed"}:
                    error = event.get("error")
                    failure = str(event.get("message") or (error.get("message", "") if isinstance(error, dict) else error))
                    if LIMIT.search(failure):
                        break
                completed |= kind == "turn.completed"
            elif client == "fable" and kind == "result":
                if event.get("is_error"):
                    failure = str(event.get("result") or event.get("errors", ""))
                    if LIMIT.search(failure):
                        break
                completed = event.get("subtype") == "success" and event.get("is_error") is False
            elif client == "qwen" and kind == "message_end":
                message = event.get("message", {})
                if message.get("role") == "assistant":
                    completed = message.get("stopReason") in {"stop", "length"}
                    if message.get("stopReason") == "error":
                        failure = str(message.get("errorMessage", ""))
                        if LIMIT.search(failure):
                            break

    with path.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    if failure is not None and LIMIT.search(failure):
        reason = "provider-limit"
    elif status == 124:
        reason = "timeout"
    elif status == 0 and completed:
        reason = "completed"
    else:
        reason = "infrastructure"
    return {"client": client, "exit_status": status, "outcome": reason, "client_log_sha256": digest}
