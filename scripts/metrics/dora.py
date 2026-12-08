#!/usr/bin/env python3
"""Compute the five DORA metrics from git tags, audit events and postmortems; prints JSON.

Usage: dora.py [--root DIR] [--docs DIR] [--since YYYY-MM-DD] [--until YYYY-MM-DD] [--audit-dir DIR]
Exit: 0 ok, 2 usage (bad date, not a git repo).

Assumptions (proxies, stated because DORA's metrics need production data this repo does not have):
 1. A deployment = a SemVer tag (optionally prefixed v) dated in the window; the date is the tagger date for
    annotated tags, else the commit date. Audit events with event_type "deploy" (timestamp, status passed|failed,
    details.version) are used instead when any exist in the window.
 2. Change lead time = tag time minus author time of each non-merge commit between the previous SemVer tag
    and this tag; reported as median and mean seconds over all such commits.
 3. Deployment frequency = deployments / window days (per_day), also per_week.
 4. Failed deployment = a deployment whose version is named by a postmortem `Release:` field, or an audit
    "deploy" event with status failed. Change fail rate = failed / deployments.
 5. Failed deployment recovery time = resolved minus detected from the postmortem for that release
    (detection to resolution; the deploy-to-detection gap is not measured). Median and mean seconds.
 6. Deployment rework rate (proxy) = share of deployments whose commits include at least one fix/revert and no
    feat commits (Conventional Commits subjects). DORA defines rework as unplanned deployments caused by an
    incident; this is a proxy, not that definition.
Metrics with no data are null. Counts are reported next to each metric. Audit lines that do not parse are counted.
"""
import datetime
import json
import pathlib
import re
import statistics
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "validate"))
from _common import EXIT_USAGE, main, parser  # noqa: E402
from changelog import compare_semver, parse_semver  # noqa: E402
from postmortem import parse_postmortem, parse_ts  # noqa: E402

UTC = datetime.timezone.utc


def git(root, *a):
    p = subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)
    return p.stdout if p.returncode == 0 else None


def read_audit(audit_dir):
    events, bad = [], 0
    d = pathlib.Path(audit_dir)
    for f in sorted(d.glob("*.jsonl")) if d.is_dir() else []:
        for ln in f.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            try:
                ev = json.loads(ln)
                ev["_ts"] = parse_ts(ev["timestamp"])
                if ev["_ts"] is None:
                    raise ValueError
                events.append(ev)
            except (ValueError, KeyError, TypeError):
                bad += 1
    return events, bad


def semver_tags(root):
    tags = []
    for t in (git(root, "tag") or "").split():
        sv = parse_semver(t)
        if sv:
            when = git(root, "for-each-ref", f"refs/tags/{t}", "--format=%(taggerdate:iso-strict)|%(committerdate:iso-strict)")
            tag_d, com_d = (when or "|").strip().split("|")
            tags.append((sv, t, parse_ts(tag_d or com_d)))
    tags.sort(key=lambda x: (x[0][0], x[0][1], x[0][2]))
    import functools
    return sorted(tags, key=functools.cmp_to_key(lambda a, b: compare_semver(a[0], b[0])))


def stats(vals):
    return {"n": len(vals), "median_seconds": statistics.median(vals) if vals else None,
            "mean_seconds": round(statistics.mean(vals), 1) if vals else None}


def compute(root, docs, audit_dir, since, until):
    days = max((until - since).days, 1)
    win = lambda t: t is not None and since <= t.date() <= until  # noqa: E731
    tags = semver_tags(root)
    events, bad = read_audit(audit_dir)
    deploys = []  # dicts: version, time, commits (list of (subject, author_time)), failed
    audit_dep = [e for e in events if e["event_type"] == "deploy" and win(e["_ts"])]
    for i, (sv, name, when) in enumerate(tags):
        prev = tags[i - 1][1] if i else None
        rng = f"{prev}..{name}" if prev else name
        out = git(root, "log", "--no-merges", "--format=%at\x1f%s", rng) or ""
        commits = [(s, datetime.datetime.fromtimestamp(int(t), UTC)) for t, _, s in (l.partition("\x1f") for l in out.splitlines() if l)]
        deploys.append({"version": name, "time": when, "commits": commits, "failed": False, "source": "tag"})
    if audit_dep:
        by = {d["version"].lstrip("v"): d for d in deploys}
        deploys = []
        for e in audit_dep:
            v = str((e.get("details") or {}).get("version", e.get("commit", "?")))
            base = by.get(v.lstrip("v"), {"commits": []})
            deploys.append({"version": v, "time": e["_ts"], "commits": base["commits"], "failed": e["status"] == "failed", "source": "audit"})
    else:
        deploys = [d for d in deploys if win(d["time"])]
    pms = []
    for f in sorted((pathlib.Path(docs) / "postmortems").glob("*.md")):
        pm = parse_postmortem(f.read_text(encoding="utf-8"))["fields"]
        pms.append({k: pm[k][0] for k in ("release", "detected", "resolved") if k in pm})
    released = {p["release"].lstrip("v") for p in pms if p.get("release")}
    for d in deploys:
        if d["version"].lstrip("v") in released:
            d["failed"] = True
    lead = [(d["time"] - t).total_seconds() for d in deploys if d["time"] for _, t in d["commits"]]
    rec = []
    for p in pms:
        if p.get("release", "").lstrip("v") in {d["version"].lstrip("v") for d in deploys if d["failed"]}:
            a, b = parse_ts(p.get("detected", "")), parse_ts(p.get("resolved", ""))
            if a and b and b >= a:
                rec.append((b - a).total_seconds())
    def rework(d):
        types = [re.match(r"^(\w+)(\([^)]*\))?!?:", s) for s, _ in d["commits"]]
        types = [m.group(1) for m in types if m]
        return ("fix" in types or "revert" in types) and "feat" not in types
    n = len(deploys)
    nf = sum(d["failed"] for d in deploys)
    nr = sum(rework(d) for d in deploys)
    return {
        "window": {"since": since.isoformat(), "until": until.isoformat(), "days": days},
        "deployments": n,
        "deployment_frequency": {"per_day": round(n / days, 4), "per_week": round(n * 7 / days, 4)},
        "change_lead_time": stats(lead),
        "change_fail_rate": {"failed": nf, "deployments": n, "rate": round(nf / n, 4) if n else None},
        "failed_deployment_recovery_time": stats(rec),
        "deployment_rework_rate": {"rework": nr, "deployments": n, "rate": round(nr / n, 4) if n else None},
        "sources": {"deployment_source": "audit" if audit_dep else "tags", "postmortems": len(pms), "audit_lines_unparsed": bad},
    }


def run():
    p = parser("Compute the five DORA metrics", project=True)
    p.add_argument("--since")
    p.add_argument("--until")
    p.add_argument("--audit-dir", default=None)
    a = p.parse_args()
    root = pathlib.Path(a.root)
    try:
        until = datetime.date.fromisoformat(a.until) if a.until else datetime.date.today()
        since = datetime.date.fromisoformat(a.since) if a.since else until - datetime.timedelta(days=90)
    except ValueError:
        print("dora.py: dates must be YYYY-MM-DD", file=sys.stderr)
        return EXIT_USAGE
    if git(root, "rev-parse", "--git-dir") is None:
        print(f"dora.py: {root} is not a git repository", file=sys.stderr)
        return EXIT_USAGE
    audit = a.audit_dir or str(root / "observability" / "audit")
    print(json.dumps(compute(root, a.docs, audit, since, until), indent=2))
    return 0


if __name__ == "__main__":
    main(run)
