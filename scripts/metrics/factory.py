#!/usr/bin/env python3
"""Factory metrics from escalations and audit events; prints JSON.

Usage: factory.py [--root DIR] [--docs DIR] [--since YYYY-MM-DD] [--audit-dir DIR]
Exit: 0 ok, 2 usage.

Definitions (proposals, R-D "Factory metrics to track"):
 runs                  distinct run_id over audit events (since the date) and escalations.jsonl records
 loop_cap_hit_rate     runs with an escalation of reason loop_cap / runs (null when no runs)
 escalations_by_reason first record per ESC id in <docs>/escalations.jsonl, opened since the date
 cost_usd_total        sum of cost_usd over audit events; cost_per_run = total / runs
 shipped_changes       distinct run_id with an audit event stage 10, status passed
 cost_per_shipped_change  total cost of those runs / shipped_changes (null when none)
Defect escape, gate catch rate and goldfish/elephant overlap need data that no artifact records yet; not computed.
"""
import collections
import datetime
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "validate"))
from _common import EXIT_USAGE, main, parser  # noqa: E402
from dora import read_audit  # noqa: E402


def compute(docs, audit_dir, since):
    events, bad = read_audit(audit_dir)
    events = [e for e in events if e["_ts"].date() >= since]
    runs = {e["run_id"] for e in events if e.get("run_id")}
    esc = {}
    f = pathlib.Path(docs) / "escalations.jsonl"
    if f.is_file():
        for ln in f.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                rec = json.loads(ln)
                if rec["id"] not in esc and rec.get("opened_at", "9999")[:10] >= since.isoformat():
                    esc[rec["id"]] = rec
    runs |= {r["run_id"] for r in esc.values() if r.get("run_id")}
    by = collections.Counter(r["reason"] for r in esc.values())
    cap_runs = {r["run_id"] for r in esc.values() if r["reason"] == "loop_cap"}
    cost = collections.defaultdict(float)
    for e in events:
        cost[e.get("run_id")] += float(e.get("cost_usd") or 0)
    total = sum(cost.values())
    shipped = {e["run_id"] for e in events if e.get("stage") == 10 and e["status"] == "passed" and e.get("run_id")}
    ship_cost = sum(cost[r] for r in shipped)
    n = len(runs)
    return {
        "since": since.isoformat(), "runs": n,
        "loop_cap_hit_rate": round(len(cap_runs) / n, 4) if n else None,
        "escalations_by_reason": dict(by),
        "cost_usd_total": round(total, 6), "cost_per_run": round(total / n, 6) if n else None,
        "shipped_changes": len(shipped),
        "cost_per_shipped_change": round(ship_cost / len(shipped), 6) if shipped else None,
        "audit_lines_unparsed": bad,
    }


def run():
    p = parser("Factory metrics", project=True)
    p.add_argument("--since")
    p.add_argument("--audit-dir")
    a = p.parse_args()
    try:
        since = datetime.date.fromisoformat(a.since) if a.since else datetime.date(1970, 1, 1)
    except ValueError:
        print("factory.py: --since must be YYYY-MM-DD", file=sys.stderr)
        return EXIT_USAGE
    audit = a.audit_dir or str(pathlib.Path(a.root) / "observability" / "audit")
    print(json.dumps(compute(a.docs, audit, since), indent=2))
    return 0


if __name__ == "__main__":
    main(run)
