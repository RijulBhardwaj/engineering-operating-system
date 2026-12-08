#!/usr/bin/env python3
"""Check that a human approval exists for a scope and commit (G-007, G-069).

  approvals-check.py --scope S --commit SHA [--approvals FILE] [--root DIR] [--docs DIR] [--json]

Passes when docs/eos/security/approvals.jsonl holds a record with that scope whose commit matches SHA (prefix
match either way) and whose artifact still hashes to artifact_sha256 (when the file exists). Scope `ship`
also fails while any escalation in docs/eos/escalations.jsonl is open (the last line per id wins).
Exit 0 pass, 1 fail, 2 usage.
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "validate"))
from _artifact import sha256_file
from _common import Report, parser


def jsonl(path):
    out = []
    if path.is_file():
        for n, ln in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if ln.strip():
                try:
                    out.append((n, json.loads(ln)))
                except ValueError:
                    out.append((n, None))
    return out


def open_escalations(docs):
    last = {}
    for _n, r in jsonl(docs / "escalations.jsonl"):
        if isinstance(r, dict) and "id" in r:
            last[r["id"]] = r.get("status")
    return sorted(i for i, s in last.items() if s != "resolved")


def main():
    p = parser("Check an approval record.", project=True)
    p.add_argument("--scope", required=True)
    p.add_argument("--commit", required=True)
    p.add_argument("--approvals")
    a = p.parse_args()
    root, docs = pathlib.Path(a.root), pathlib.Path(a.docs)
    rep = Report("approvals-check")
    ap = pathlib.Path(a.approvals) if a.approvals else docs / "security" / "approvals.jsonl"
    if not ap.is_file():
        rep.error(str(ap), "approvals file is missing")
        return rep.finish(a.json)
    cands = [r for _n, r in jsonl(ap) if isinstance(r, dict) and r.get("scope") == a.scope]
    if not cands:
        rep.error(str(ap), f"no approval record for scope {a.scope}")
    else:
        ok = [r for r in cands if r.get("commit") and (r["commit"].startswith(a.commit) or a.commit.startswith(r["commit"]))]
        if not ok:
            rep.error(str(ap), f"approval for scope {a.scope} is bound to {cands[-1].get('commit', '?')[:12]}, not {a.commit[:12]}")
        else:
            r = ok[-1]
            f = root / r.get("what", "")
            if f.is_file() and sha256_file(f) != r.get("artifact_sha256"):
                rep.error(r.get("what", "?"), "STALE: artifact changed after it was approved")
            else:
                rep.ok()
    if a.scope == "ship":
        for i in open_escalations(docs):
            rep.error("escalations.jsonl", f"escalation {i} is open")
    return rep.finish(a.json)


if __name__ == "__main__":
    sys.exit(main())
