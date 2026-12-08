#!/usr/bin/env python3
"""SubagentStop hook: write a hash-chained `subagent_stop` audit event (G-076).

stdin: Claude Code hook JSON. Fields used, all parsed defensively (Live-unverified):
  agent_id, agent_type, session_id (the parent session), last_assistant_message,
  agent_transcript_path (fallback: last assistant text in that JSONL transcript).
The event carries reply_sha256 = sha256 of the reply text as UTF-8 bytes, which
`verdict.py write` matches against the reply piped to it. Never blocks: exit 0.
"""
import hashlib
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _hooklib import emit, guarded, read_payload  # noqa: E402


def _text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def reply_text(payload):
    for key in ("last_assistant_message", "reply", "result"):
        if isinstance(payload.get(key), str) and payload[key]:
            return payload[key]
    path = payload.get("agent_transcript_path")
    if path:
        try:
            last = ""
            for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue
                msg = rec.get("message") if isinstance(rec, dict) else None
                if isinstance(msg, dict) and msg.get("role") == "assistant":
                    t = _text(msg.get("content"))
                    if t:
                        last = t
            return last
        except OSError:
            return ""
    return ""


def main():
    p = read_payload()
    text = reply_text(p)
    fields = {"agent_id": p.get("agent_id"), "agent_type": p.get("agent_type"),
              "parent_session_id": p.get("session_id"), "resource": p.get("agent_type")}
    if text:
        fields["reply_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    else:
        fields["details"] = {"reply_missing": True}
    emit(p, "subagent_stop", "passed", "subagent-stop-hook", **{k: (str(v) if v is not None and k != "details" else v) for k, v in fields.items()})
    return 0


if __name__ == "__main__":
    sys.exit(guarded(main))
