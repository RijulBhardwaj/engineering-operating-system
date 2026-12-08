#!/usr/bin/env python3
"""Lint SQL migrations for expand / migrate / contract (policies/migration-safety.md MIG-R1, R2, R4-R6).

Usage: migrations.py [--root DIR] [--dir D ...] [--applied-ref REF] [--today YYYY-MM-DD] [--json]
Scans *.sql in --dir (repeatable; default: whichever of migrations, db/migrations, db/migrate exist under root).
SQL files only; other migration frameworks are not parsed. No directory = pass.

Header comments each file carries (proposal):
  -- phase: expand|migrate|contract
  -- rollback: <note>          (or -- forward-fix: <note>)          MIG-R6
  -- contract-by: YYYY-MM-DD   expand files only: date of the contract phase          MIG-R6
  -- expands: <file name>      contract files only: the expand migration being finished
  -- verify: <query>           migrate files with UPDATE / INSERT ... SELECT          MIG-R4
Errors: destructive statement (DROP TABLE|COLUMN|SCHEMA, TRUNCATE, RENAME, ALTER COLUMN TYPE, SET NOT NULL,
ADD COLUMN NOT NULL without DEFAULT) outside a `contract` file; contract file with expand statements (CREATE
TABLE, ADD COLUMN) or without a resolvable `expands:`; missing/invalid phase on a file with destructive
statements; missing rollback note; expand without contract-by; migrate without verify; contract-by in the past
with no contract file naming the expand (needs --today or defaults to today); an applied migration edited
(MIG-R5). Warning: file without a phase marker.
"Applied" = by git history: a tracked migration with any later modifying commit or uncommitted change is
edited; with --applied-ref REF, applied = existing at REF, edited = content differs from REF or file removed.
Exit: 0 pass, 1 findings, 2 usage.
"""
import datetime
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, main, parser, rel  # noqa: E402

DESTRUCTIVE = [
    (re.compile(r"\bDROP\s+(TABLE|COLUMN|SCHEMA)\b", re.I), "DROP"),
    (re.compile(r"\bTRUNCATE\b", re.I), "TRUNCATE"),
    (re.compile(r"\bRENAME\b", re.I), "RENAME"),
    (re.compile(r"\bALTER\s+COLUMN\s+\S+\s+(SET\s+DATA\s+)?TYPE\b", re.I), "type change"),
    (re.compile(r"\bSET\s+NOT\s+NULL\b", re.I), "SET NOT NULL"),
]
ADD_NOT_NULL = re.compile(r"\bADD\s+COLUMN\b[^;,]*\bNOT\s+NULL\b(?![^;,]*\bDEFAULT\b)", re.I)
EXPAND = re.compile(r"\bCREATE\s+TABLE\b|\bADD\s+COLUMN\b", re.I)
BACKFILL = re.compile(r"\bUPDATE\b|\bINSERT\s+INTO\b[^;]*\bSELECT\b", re.I | re.S)


def _git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)


def meta(text):
    out = {}
    for m in re.finditer(r"^\s*--\s*([a-z-]+):\s*(.*?)\s*$", text, re.M):
        out.setdefault(m.group(1).lower(), m.group(2))
    return out


def code_of(text):
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    return re.sub(r"--[^\n]*", " ", text)


def edited(root, files, dirs, applied_ref, r):
    if _git(root, "rev-parse", "--git-dir").returncode != 0:
        r.finding("MIG-GIT", "warn", ".", 0, "not a git repository; edit-after-applied check skipped (MIG-R5)")
        return
    if applied_ref:
        at_ref = _git(root, "ls-tree", "-r", "--name-only", applied_ref).stdout.split()
        for f in at_ref:
            if not f.endswith(".sql") or not any(str(pathlib.Path(f).parent) == rel(d, root) for d in dirs):
                continue
            p = pathlib.Path(root) / f
            if not p.exists():
                r.finding("MIG-EDIT", "error", f, 0, f"applied migration removed since {applied_ref} (MIG-R5)")
            elif _git(root, "diff", "--quiet", applied_ref, "--", f).returncode != 0:
                r.finding("MIG-EDIT", "error", f, 0, f"applied migration edited since {applied_ref}; add a new migration (MIG-R5)")
        return
    for f in files:
        p = rel(f, root)
        if _git(root, "ls-files", "--error-unmatch", p).returncode != 0:
            continue
        mods = _git(root, "log", "--diff-filter=M", "--format=%h", "--", p).stdout.split()
        dirty = _git(root, "diff", "--quiet", "HEAD", "--", p).returncode != 0
        if mods or dirty:
            r.finding("MIG-EDIT", "error", p, 0, "applied migration edited after it was committed; add a new migration (MIG-R5)")


def run():
    p = parser(__doc__.splitlines()[0], project=True)
    p.add_argument("--dir", action="append", help="migration directory (repeatable)")
    p.add_argument("--applied-ref")
    p.add_argument("--today", default=datetime.date.today().isoformat())
    a = p.parse_args()
    root = pathlib.Path(a.root)
    dirs = [pathlib.Path(d) if pathlib.Path(d).is_absolute() else root / d for d in a.dir] if a.dir else \
        [root / d for d in ("migrations", "db/migrations", "db/migrate")]
    files = sorted(f for d in dirs for f in d.glob("*.sql"))
    r = Report("migrations")
    infos = {f: (f.read_text(encoding="utf-8"), ) for f in files}
    contracts = {}  # expand file name -> contract file
    for f in files:
        m = meta(infos[f][0])
        if m.get("phase", "").lower() == "contract" and m.get("expands"):
            contracts[m["expands"]] = f
    for f in files:
        text = infos[f][0]
        m, code, pth = meta(text), code_of(text), rel(f, root)
        phase = m.get("phase", "").lower()
        destructive = sorted({label for rx, label in DESTRUCTIVE if rx.search(code)} | ({"ADD COLUMN NOT NULL without DEFAULT"} if ADD_NOT_NULL.search(code) else set()))
        if phase not in ("expand", "migrate", "contract"):
            if phase:
                r.finding("MIG-PHASE", "error", pth, 0, f"unknown phase {phase!r}")
            elif destructive:
                r.finding("MIG-R2", "error", pth, 0, f"destructive statement ({', '.join(destructive)}) without a declared contract phase (MIG-R2)")
            else:
                r.finding("MIG-PHASE", "warn", pth, 0, "no `-- phase:` marker")
        if destructive and phase in ("expand", "migrate"):
            r.finding("MIG-R2", "error", pth, 0, f"destructive statement ({', '.join(destructive)}) in a {phase} phase (MIG-R2)")
        if phase == "contract":
            if EXPAND.search(code):
                r.finding("MIG-R1", "error", pth, 0, "contract file also contains expand statements (MIG-R1)")
            exp = m.get("expands")
            if not exp or not any(g.name == exp for g in files):
                r.finding("MIG-R1", "error", pth, 0, "contract phase must name an existing expand migration (`-- expands: <file>`)")
        if phase == "expand":
            by = m.get("contract-by", "")
            try:
                d = datetime.date.fromisoformat(by)
            except ValueError:
                r.finding("MIG-R6", "error", pth, 0, "expand phase needs `-- contract-by: YYYY-MM-DD` (MIG-R6)")
            else:
                if d.isoformat() < a.today and f.name not in contracts:
                    r.finding("MIG-R6", "error", pth, 0, f"contract-by {by} has passed and no contract migration names this file")
        if phase == "migrate" and BACKFILL.search(code) and not m.get("verify"):
            r.finding("MIG-R4", "error", pth, 0, "backfill without `-- verify:` query (MIG-R4)")
        if not (m.get("rollback") or m.get("forward-fix")):
            r.finding("MIG-R6", "error", pth, 0, "missing `-- rollback:` or `-- forward-fix:` note (MIG-R6)")
        r.ok()
    edited(root, files, dirs, a.applied_ref, r)
    return r.finish(a.json)


if __name__ == "__main__":
    main(run)
