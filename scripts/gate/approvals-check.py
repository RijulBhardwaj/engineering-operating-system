#!/usr/bin/env python3
"""Check that a human approval exists for a scope and commit (G-007, G-069).

  approvals-check.py --scope S --commit SHA [--approvals FILE] [--root DIR] [--docs DIR] [--json]

Passes when docs/eos/security/approvals.jsonl holds a record with that scope whose commit matches SHA (prefix
match either way) and whose artifact still hashes to artifact_sha256 (when the file exists). Scope `ship`
also fails while any escalation in docs/eos/escalations.jsonl is open (the last line per id wins).
Exit 0 pass, 1 fail, 2 usage.

`--commit approved` (used by stages 4 and 10 of scripts/factory/stages.yaml) lets approvals.jsonl be committed
after the approval was written, which moves HEAD. It takes the commit from the newest record for the scope and
passes only when that commit is HEAD or an ancestor of HEAD and nothing other than files the runner or the
approval flow write (approvals.jsonl, run-state.json, escalations.jsonl, gate-report.json, observability/**)
or documents under the docs dir (the approved artifact itself stays hash-checked) differs between that commit and the working tree. The artifact hash check still applies. Fails closed when
--root is not a git repository.
"""
import json
import pathlib
import subprocess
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


def _git(root, *args):
    p = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    return p.returncode, p.stdout


def approved_commit_problem(root, docs, sha):
    """None when `sha` is HEAD or an ancestor of HEAD and only approval-flow files changed since; else a reason."""
    if _git(root, "rev-parse", "--verify", "-q", "HEAD")[0] != 0:
        return "no git commit in --root to compare with"
    if _git(root, "rev-parse", "--verify", "-q", sha + "^{commit}")[0] != 0:
        return f"approved commit {sha[:12]} is not in this repository"
    if _git(root, "merge-base", "--is-ancestor", sha, "HEAD")[0] != 0:
        return f"approved commit {sha[:12]} is not an ancestor of HEAD"
    names = set(_git(root, "diff", "--name-only", "-z", sha)[1].split("\0"))
    names |= set(_git(root, "ls-files", "-z", "-o", "--exclude-standard")[1].split("\0"))
    allowed = {"run-state.json", "escalations.jsonl", "gate-report.json", "approvals.jsonl"}
    try:
        dd = pathlib.Path(docs).resolve().relative_to(pathlib.Path(root).resolve()).as_posix() + "/"
    except ValueError:
        dd = "\0"
    extra = sorted(n for n in names if n and pathlib.PurePosixPath(n).name not in allowed
                   and pathlib.PurePosixPath(n).parts[0] != "observability" and not n.startswith(dd))
    if extra:
        return f"files changed since approved commit {sha[:12]}: {', '.join(extra[:5])}"
    return None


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
        want = a.commit
        problem = None
        if want == "approved":
            want = cands[-1].get("commit") or "?"
            problem = approved_commit_problem(root, docs, want) if want != "?" else "latest approval has no commit"
        ok = [r for r in cands if r.get("commit") and (r["commit"].startswith(want) or want.startswith(r["commit"]))]
        if problem:
            rep.error(str(ap), f"approval for scope {a.scope}: {problem}")
        elif not ok:
            rep.error(str(ap), f"approval for scope {a.scope} is bound to {cands[-1].get('commit', '?')[:12]}, not {want[:12]}")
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
