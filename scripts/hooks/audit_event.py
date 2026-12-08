#!/usr/bin/env python3
"""Append one schema-valid audit event (schemas/audit-event.schema.json) as a JSON line.

Called by audit-event.sh. No network. Two modes:
  CLI mode   : --type/--actor/--status/... flags build the event.
  hook mode  : --hook reads a Claude Code hook payload on stdin (hook_event_name, tool_name,
               session_id, ...) and never fails the session (always exit 0).
  verify mode: --verify FILE checks the hash chain; exit 0 ok, 1 broken (names the line).

Hash chain (INTERFACES section 7): every event carries prev_hash = sha256 of the previous
line's raw bytes without the trailing newline (first line: 64 zeros). Appends take an
exclusive flock. Deleting or editing a line, other than the last, breaks the chain at the
next line; truncating the tail is not detectable by the chain alone. Lines without
prev_hash are accepted only before the first chained line.
"""
import argparse
import datetime
import hashlib
import json
import os
import pathlib
import subprocess
import sys

STATUSES = ("started", "passed", "failed", "blocked")
HOOK_STATUS = {"PreToolUse": "started", "PostToolUse": "passed", "PostToolUseFailure": "failed",
               "SessionStart": "started", "SessionEnd": "passed", "Stop": "passed"}


ZERO = "0" * 64


def line_hash(raw):
    """sha256 of one line's raw bytes (no trailing newline): the next line's prev_hash."""
    return hashlib.sha256(raw.rstrip(b"\n")).hexdigest()


def _last_line(fh):
    fh.seek(0)
    last = b""
    for raw in fh:
        if raw.strip():
            last = raw
    return last


def append_event(path, ev):
    """Append ev as one chained line under flock. Returns the line hash of the new line."""
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a+b") as fh:
        try:
            import fcntl
            fcntl.flock(fh, fcntl.LOCK_EX)
        except ImportError:  # platforms without fcntl: no lock
            pass
        last = _last_line(fh)
        ev = dict(ev)
        ev["prev_hash"] = line_hash(last) if last else ZERO
        raw = json.dumps(ev, sort_keys=True).encode("utf-8")
        fh.seek(0, 2)
        fh.write(raw + b"\n")
        fh.flush()
    return line_hash(raw)


def verify_file(path):
    """Returns (ok, line_number, message, hashes). hashes lists the line hash of each line."""
    try:
        data = pathlib.Path(path).read_bytes()
    except OSError as e:
        return False, 0, f"cannot read {path}: {e}", []
    lines = data.split(b"\n")
    if lines and lines[-1] == b"":
        lines.pop()
    prev, chained, hashes = None, False, []
    for n, raw in enumerate(lines, 1):
        try:
            ev = json.loads(raw)
            if not isinstance(ev, dict):
                raise ValueError("not an object")
        except ValueError:
            return False, n, f"line {n}: not a JSON object", hashes
        ph = ev.get("prev_hash")
        if ph is None:
            if chained:
                return False, n, f"line {n}: missing prev_hash after chained lines", hashes
        else:
            chained = True
            want = line_hash(prev) if prev is not None else ZERO
            if ph != want:
                return False, n, f"line {n}: prev_hash does not match the previous line (line removed or edited)", hashes
        hashes.append(line_hash(raw))
        prev = raw
    return True, 0, f"{len(lines)} line(s) verified", hashes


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
    p.add_argument("--verify", metavar="FILE", help="verify the hash chain of FILE")
    p.add_argument("--tool")
    p.add_argument("--permission-decision", choices=["allow", "ask", "deny", "defer"])
    p.add_argument("--approver")
    p.add_argument("--approval-ref")
    p.add_argument("--artifact-path")
    p.add_argument("--artifact-sha256")
    p.add_argument("--reply-sha256")
    p.add_argument("--model")
    p.add_argument("--tokens", help='JSON object {"input":int,"output":int}')
    p.add_argument("--cost-usd", type=float)
    p.add_argument("--redacted", action="store_true")
    p.add_argument("--run-id", default=os.environ.get("EOS_RUN_ID"))
    p.add_argument("--stage", type=int)
    p.add_argument("--agent-id")
    p.add_argument("--agent-type")
    p.add_argument("--parent-session-id")
    p.add_argument("--escalation-id")
    return p


def main():
    a = build_parser().parse_args()
    if a.verify:
        ok, n, msg, _ = verify_file(a.verify)
        print(("OK " if ok else "BROKEN ") + (f"{a.verify}: {msg}"))
        return 0 if ok else 1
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
            for key, val in (("tool", a.tool), ("permission_decision", a.permission_decision),
                             ("approver", a.approver), ("approval_ref", a.approval_ref),
                             ("artifact_path", a.artifact_path), ("artifact_sha256", a.artifact_sha256),
                             ("reply_sha256", a.reply_sha256), ("model", a.model), ("cost_usd", a.cost_usd),
                             ("stage", a.stage), ("agent_id", a.agent_id), ("agent_type", a.agent_type),
                             ("parent_session_id", a.parent_session_id), ("escalation_id", a.escalation_id)):
                if val is not None:
                    ev[key] = val
            if a.redacted:
                ev["redacted"] = True
            if a.tokens:
                ev["tokens"] = json.loads(a.tokens)
                if not isinstance(ev["tokens"], dict):
                    raise ValueError("--tokens must be a JSON object")
            if a.evidence:
                ev["evidence"] = json.loads(a.evidence)
                if not isinstance(ev["evidence"], list):
                    raise ValueError("--evidence must be a JSON array")
        if a.run_id:
            ev.setdefault("run_id", a.run_id)
        ev = {k: v for k, v in ev.items() if v is not None}
        ev["timestamp"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        ev.setdefault("branch", git("branch", "--show-current") or "")
        ev.setdefault("commit", git("rev-parse", "--short", "HEAD") or "")
        ev = {k: v for k, v in ev.items() if v != ""}
        path = out_dir / (ev["timestamp"][:10] + ".jsonl")
        append_event(path, ev)
        if not a.hook:
            print(path)
    except Exception as e:  # noqa: BLE001
        print(f"audit-event: {e}", file=sys.stderr)
        return 0 if a.hook else 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
