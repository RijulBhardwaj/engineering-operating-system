#!/usr/bin/env python3
"""Append one schema-valid audit event (schemas/audit-event.schema.json) as a JSON line.

Called by audit-event.sh. No network. Two modes:
  CLI mode   : --type/--actor/--status/... flags build the event.
  hook mode  : --hook reads a Claude Code hook payload on stdin (hook_event_name, tool_name,
               session_id, ...) and never fails the session (always exit 0).
"""
import argparse
import datetime
import json
import os
import pathlib
import subprocess
import sys

STATUSES = ("started", "passed", "failed", "blocked")
HOOK_STATUS = {"PreToolUse": "started", "PostToolUse": "passed", "PostToolUseFailure": "failed",
               "SessionStart": "started", "SessionEnd": "passed", "Stop": "passed"}


def git(*args):
    try:
        return subprocess.run(["git", *args], capture_output=True, text=True, timeout=5).stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def build_parser():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dir", help="audit directory (default: $EOS_AUDIT_DIR, else <project>/observability/audit)")
    p.add_argument("--type", dest="event_type", help="event_type (required in CLI mode)")
    p.add_argument("--status", help="started|passed|failed|blocked (required in CLI mode)")
    p.add_argument("--actor", default=os.environ.get("EOS_ACTOR", "eos"))
    p.add_argument("--resource")
    p.add_argument("--project")
    p.add_argument("--session", default=os.environ.get("CLAUDE_SESSION_ID"))
    p.add_argument("--branch")
    p.add_argument("--commit")
    p.add_argument("--details", help="JSON object")
    p.add_argument("--evidence", help="JSON array")
    p.add_argument("--hook", action="store_true", help="read a hook payload from stdin")
    return p


def main():
    a = build_parser().parse_args()
    project_dir = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    out_dir = pathlib.Path(a.dir or os.environ.get("EOS_AUDIT_DIR") or os.path.join(project_dir, "observability", "audit"))
    ev = {}
    try:
        if a.hook:
            try:
                payload = json.loads(sys.stdin.read() or "{}")
            except json.JSONDecodeError:
                return 0
            name = payload.get("hook_event_name", "unknown")
            ev = {"actor": a.actor, "event_type": f"hook.{name}", "status": HOOK_STATUS.get(name, "passed"),
                  "session_id": payload.get("session_id") or a.session}
            if payload.get("tool_name"):
                ev["resource"] = str(payload["tool_name"])
            ev["details"] = {k: payload[k] for k in ("tool_name", "cwd", "source") if k in payload}
        else:
            if not a.event_type or a.status not in STATUSES:
                print("audit-event: --type and --status (one of %s) are required" % "|".join(STATUSES), file=sys.stderr)
                return 2
            ev = {"actor": a.actor, "event_type": a.event_type, "status": a.status}
            for key, val in (("resource", a.resource), ("project_id", a.project), ("session_id", a.session),
                             ("branch", a.branch), ("commit", a.commit)):
                if val:
                    ev[key] = val
            if a.details:
                ev["details"] = json.loads(a.details)
                if not isinstance(ev["details"], dict):
                    raise ValueError("--details must be a JSON object")
            if a.evidence:
                ev["evidence"] = json.loads(a.evidence)
                if not isinstance(ev["evidence"], list):
                    raise ValueError("--evidence must be a JSON array")
        ev = {k: v for k, v in ev.items() if v is not None}
        ev["timestamp"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        ev.setdefault("branch", git("branch", "--show-current") or "")
        ev.setdefault("commit", git("rev-parse", "--short", "HEAD") or "")
        ev = {k: v for k, v in ev.items() if v != ""}
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / (ev["timestamp"][:10] + ".jsonl")
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(ev, sort_keys=True) + "\n")
        if not a.hook:
            print(path)
    except Exception as e:  # noqa: BLE001
        print(f"audit-event: {e}", file=sys.stderr)
        return 0 if a.hook else 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
