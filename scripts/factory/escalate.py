#!/usr/bin/env python3
"""Open or resolve a factory escalation (docs/factory/INTERFACES.md section 6).

  escalate.py --stage N --reason R --detail T [--run-id ID]     append an open record, print its id
  escalate.py resolve --id ESC-n [--approvals FILE]             append a resolved record

Records go to <docs>/escalations.jsonl (append-only, schemas/escalation.schema.json). A resolution
needs a human approval record with scope `escalation:<id>` in <docs>/security/approvals.jsonl
(written by the eos-approve skill); this script never writes approvals. It does not touch
run-state.json (only run.py writes it). Exit: 0 ok, 1 refusal, 2 usage.
"""
import argparse
import datetime
import json
import os
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0] / "validate"))

REASONS = ("loop_cap", "repeat_failure", "no_progress", "wall_clock", "cost", "oscillation",
           "review_rounds", "manual")


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log_path(docs):
    return pathlib.Path(docs) / "escalations.jsonl"


def read_all(docs):
    p = log_path(docs)
    if not p.is_file():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            out.append(json.loads(line))
    return out


def latest(docs):
    """id -> last record, in first-seen order."""
    cur = {}
    for rec in read_all(docs):
        cur[rec["id"]] = rec
    return cur


def open_ids(docs):
    return [i for i, r in latest(docs).items() if r.get("status") == "open"]


def _append(docs, rec):
    p = log_path(docs)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")


def audit(root, event_type, status, details):
    """Best effort through the documented audit_event.py CLI; never fails the caller."""
    script = HERE.parent / "hooks" / "audit_event.py"
    if not script.is_file():
        return
    try:
        subprocess.run([sys.executable, str(script), "--type", event_type, "--status", status,
                        "--actor", "factory-runner", "--details", json.dumps(details),
                        "--dir", os.environ.get("EOS_AUDIT_DIR") or str(pathlib.Path(root) / "observability" / "audit")],
                       capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        pass


def open_escalation(root, docs, run_id, stage, reason, detail):
    if reason not in REASONS:
        raise ValueError(f"unknown reason {reason}")
    nums = [int(i.split("-")[1]) for i in latest(docs)]
    eid = f"ESC-{max(nums, default=0) + 1}"
    _append(docs, {"id": eid, "run_id": run_id, "stage": stage, "reason": reason, "detail": detail,
                   "opened_at": now(), "status": "open"})
    audit(root, "escalation_open", "blocked", {"run_id": run_id, "stage": stage, "escalation_id": eid, "reason": reason})
    return eid


def find_approval(root, docs, eid, approvals=None, opened_at=None):
    """Return (ref, record) of the newest valid human approval for escalation:<id>, else None."""
    p = pathlib.Path(approvals) if approvals else pathlib.Path(docs) / "security" / "approvals.jsonl"
    if not p.is_file():
        return None
    found = None
    for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(rec, dict) or rec.get("scope") != f"escalation:{eid}":
            continue
        if not all(isinstance(rec.get(k), str) and rec.get(k) for k in ("who", "what", "artifact_sha256", "commit", "at")):
            continue
        if opened_at and rec["at"] < opened_at:
            continue
        try:
            rel = p.resolve().relative_to(pathlib.Path(root).resolve())
        except ValueError:
            rel = p
        found = (f"{rel}#L{n}", rec)
    return found


def resolve_escalation(root, docs, eid, approvals=None):
    cur = latest(docs).get(eid)
    if cur is None:
        return 1, f"{eid}: no such escalation"
    if cur["status"] != "open":
        return 1, f"{eid}: already resolved"
    ap = find_approval(root, docs, eid, approvals, cur["opened_at"])
    if ap is None:
        return 1, f"{eid}: no human approval record with scope escalation:{eid} (use eos-approve)"
    rec = dict(cur)
    rec.update(status="resolved", resolved_at=now(), approval_ref=ap[0])
    _append(docs, rec)
    audit(root, "escalation_resolved", "passed", {"run_id": cur["run_id"], "stage": cur["stage"],
                                                  "escalation_id": eid, "approval_ref": ap[0]})
    return 0, f"{eid}: resolved ({ap[0]})"


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    resolving = bool(argv) and argv[0] == "resolve"
    if resolving:
        argv = argv[1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", default=".")
    p.add_argument("--docs")
    p.add_argument("--json", action="store_true")
    if resolving:
        p.add_argument("--id", required=True)
        p.add_argument("--approvals")
    else:
        p.add_argument("--stage", type=int, required=True)
        p.add_argument("--reason", required=True, choices=REASONS)
        p.add_argument("--detail", required=True)
        p.add_argument("--run-id")
    try:
        a = p.parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    root = pathlib.Path(a.root)
    docs = pathlib.Path(a.docs) if a.docs else root / "docs" / "eos"
    if resolving:
        code, msg = resolve_escalation(root, docs, a.id, a.approvals)
        print(json.dumps({"id": a.id, "ok": code == 0, "message": msg}) if a.json else msg)
        return code
    if not 1 <= a.stage <= 12:
        print("--stage must be 1..12", file=sys.stderr)
        return 2
    run_id = a.run_id or os.environ.get("EOS_RUN_ID")
    if not run_id:
        try:
            run_id = json.loads((docs / "run-state.json").read_text())["run_id"]
        except (OSError, ValueError, KeyError):
            run_id = "unscoped"
    eid = open_escalation(root, docs, run_id, a.stage, a.reason, a.detail)
    print(json.dumps({"id": eid}) if a.json else eid)
    return 0


if __name__ == "__main__":
    sys.exit(main())
