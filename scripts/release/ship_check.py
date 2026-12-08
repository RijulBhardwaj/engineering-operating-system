#!/usr/bin/env python3
"""Run the eos-ship readiness lines (see ship-check.sh for usage)."""
import datetime
import json
import os
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
PLUGIN = HERE.parents[1]
sys.path.insert(0, str(PLUGIN / "scripts" / "validate"))
from _common import Report, main, parser  # noqa: E402

PY = sys.executable


def sh(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env={**os.environ, "EOS_PYTHON": PY})
    out = (p.stdout + p.stderr).strip().splitlines()
    msg = next((ln for ln in out if "FAIL" in ln or "ERROR" in ln or "STALE" in ln or "MISSING" in ln), out[-1] if out else "")
    return p.returncode, msg[:300]


def open_escalations(docs):
    f = docs / "escalations.jsonl"
    last = {}
    if f.is_file():
        for ln in f.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                rec = json.loads(ln)
                last[rec["id"]] = rec.get("status")
    return sorted(i for i, s in last.items() if s == "open")


def run():
    p = parser("Run the eos-ship readiness lines", project=True)
    p.add_argument("--commit")
    p.add_argument("--today", default=datetime.date.today().isoformat())
    a = p.parse_args()
    root, docs = pathlib.Path(a.root).resolve(), pathlib.Path(a.docs)
    gate = pathlib.Path(os.environ.get("EOS_GATE_DIR", PLUGIN / "scripts" / "gate"))
    commit = a.commit
    if commit == "approved":
        pass  # approvals-check.py resolves it from the newest ship approval
    elif not commit or commit == "HEAD":
        h = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True)
        commit = h.stdout.strip() or "HEAD"
    r = Report("ship-check")

    def line(cid, rc, msg, path="."):
        if rc == 0:
            r.ok()
        elif rc == 3:
            r.finding(cid, "error", path, 0, f"{msg or 'skipped'} (a skipped required check is a failure)")
        else:
            r.finding(cid, "error", path, 0, msg or "failed")

    def tool(cid, script, *args):
        s = gate / script
        if not s.is_file():
            line(cid, 1, f"{script} not found in {gate}")
        else:
            line(cid, *sh([PY, str(s), *args], root))

    tool("approval", "approvals-check.py", "--scope", "ship", "--commit", commit)
    for art, req in (("design.md", "goldfish,elephant"), ("review-findings.md", "goldfish")):
        ap = docs / art
        if not ap.is_file():
            line(f"verdict:{art}", 1, f"{art} missing", art)
        else:
            tool(f"verdict:{art}", "verdict.py", "check", "--artifact", os.path.relpath(ap, root), "--require", req)
    tool("waivers", "waiver-check.py", "--today", a.today)
    esc = open_escalations(docs)
    line("escalations", 1 if esc else 0, f"open escalation(s): {', '.join(esc)}")
    line("bump", *sh([PY, str(HERE / "bump_check.py"), "--root", str(root)], root))
    line("changelog", *sh([PY, str(PLUGIN / "scripts/validate/changelog.py"), "--root", str(root)], root))
    line("flags", *sh([PY, str(HERE / "flag_audit.py"), "--root", str(root), "--today", a.today], root))
    # gate report and SBOM
    gr = docs / "gate-report.json"
    rep = None
    if not gr.is_file():
        line("gate-report", 1, "docs/eos/gate-report.json missing")
    else:
        rep = json.loads(gr.read_text(encoding="utf-8"))
        line("gate-report", 0 if rep.get("overall") == "passed" else 1, f"gate report overall is {rep.get('overall')!r}")
    sbom_ok = any("sbom" in s.get("name", "").lower() and s.get("status") == "passed" for s in (rep or {}).get("steps", []))
    for cand in (docs / "security" / "sbom.cdx.json", docs / "security" / "sbom.json"):
        if cand.is_file():
            try:
                sbom_ok = sbom_ok or json.loads(cand.read_text())["bomFormat"] == "CycloneDX"  # format unverified
            except (ValueError, KeyError):
                pass
    line("sbom", 0 if sbom_ok else 1, "no passed SBOM gate step and no CycloneDX file under docs/eos/security")
    # rollback plan
    sr = docs / "ship-report.md"
    if not sr.is_file():
        r.finding("rollback", "warn", "docs/eos/ship-report.md", 0, "ship-report.md not present; rollback plan not checked (PD-R1)")
    else:
        txt = sr.read_text(encoding="utf-8")
        import re
        m = re.search(r"^#{2,}\s+Rollback[^\n]*\n(.*?)(?=^#{1,6}\s|\Z)", txt, re.M | re.S | re.I)
        body = (m.group(1) if m else "").lower()
        miss = [k for k, alts in (("command", ("command",)), ("trigger", ("trigger", "threshold")), ("owner", ("owner",)))
                if not any(x in body for x in alts)]
        line("rollback", 0 if m and not miss else 1,
             "ship-report has no Rollback section" if not m else f"rollback section lacks: {', '.join(miss)}",
             "docs/eos/ship-report.md")
    return r.finish(a.json)


if __name__ == "__main__":
    main(run)
