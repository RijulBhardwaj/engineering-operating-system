"""Shared helpers for the enforcement hooks. Exit 2 blocks (Claude Code hook convention).

Payload fields are parsed defensively: the exact Claude Code hook JSON is documented
upstream but was not verifiable offline when this was written (Live-unverified).
"""
import datetime
import json
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from audit_event import append_event  # noqa: E402


def read_payload():
    try:
        data = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def project_dir(payload):
    return pathlib.Path(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd())


def audit_dir(payload):
    return pathlib.Path(os.environ.get("EOS_AUDIT_DIR") or project_dir(payload) / "observability" / "audit")


def emit(payload, event_type, status, actor, **fields):
    """Best-effort chained audit event; never raises."""
    try:
        ev = {"actor": actor, "event_type": event_type, "status": status,
              "timestamp": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        if payload.get("session_id"):
            ev["session_id"] = str(payload["session_id"])
        if os.environ.get("EOS_RUN_ID"):
            ev["run_id"] = os.environ["EOS_RUN_ID"]
        ev.update({k: v for k, v in fields.items() if v is not None})
        append_event(audit_dir(payload) / (ev["timestamp"][:10] + ".jsonl"), ev)
    except Exception:  # noqa: BLE001
        pass


def block(reason):
    print(f"eos-hook: blocked: {reason}", file=sys.stderr)
    return 2


def guarded(fn):
    """Run fn; an unexpected error exits 1 (non-blocking in Claude Code) with a message."""
    try:
        return fn()
    except Exception as e:  # noqa: BLE001
        print(f"eos-hook: internal error: {e}", file=sys.stderr)
        return 1
