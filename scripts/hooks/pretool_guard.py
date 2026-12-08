#!/usr/bin/env python3
"""PreToolUse guard (G-042). stdin: Claude Code hook JSON; exit 2 blocks, 0 allows.

Blocks (reason on stderr, event `pretool_guard` in the audit log):
  1. Write/Edit/MultiEdit/NotebookEdit to a protected path (PROTECTED below).
  2. Bash commands that look like they write to a protected path (redirect, tee, sed -i,
     cp, mv, rm, chmod, dd, truncate naming one). Heuristic; not a sandbox.
  3. Written content (content/new_string/edits[].new_string/new_source) that matches a
     secret pattern (SECRET_PATTERNS). Heuristic; false positives are possible.
Paths outside the project directory are never protected. Fields read: tool_name,
tool_input.{file_path,path,notebook_path,content,new_string,edits,new_source,command}, cwd.
Field names are Live-unverified.
"""
import fnmatch
import os
import pathlib
import posixpath
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _hooklib import block, emit, guarded, project_dir, read_payload  # noqa: E402

PROTECTED = [
    ".claude/settings.json", ".claude/settings.local.json", "hooks/hooks.json",
    ".github/workflows/*", ".eos/*", "scripts/gate/*",
    "docs/eos/security/approvals.jsonl", "docs/eos/security/waivers.jsonl",
    "docs/eos/verdicts/*", "docs/eos/run-state.json", "docs/eos/escalations.jsonl",
    "observability/audit/*", ".claude/agent-memory/*",
]
WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
SECRET_PATTERNS = [
    ("AWS access key id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private key block", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("API secret key", re.compile(r"\bsk-[A-Za-z0-9_-]{24,}")),
    ("hard-coded credential", re.compile(r"(?i)\b(?:api[_-]?key|secret|passw(?:or)?d|token)\b\s*[=:]\s*['\"][A-Za-z0-9/+_=.-]{16,}['\"]")),
]
BASH_WRITE = re.compile(r"(>|\btee\b|\bsed\s+(-[a-zA-Z]*i|--in-place)|\bcp\b|\bmv\b|\brm\b|\bchmod\b|\bdd\b|\btruncate\b|\binstall\b)")


def rel_path(p, proj, cwd):
    p = str(p)
    base = pathlib.Path(cwd) if cwd else proj
    full = pathlib.Path(p) if os.path.isabs(p) else base / p
    full = pathlib.Path(posixpath.normpath(full.as_posix()))
    try:
        return full.relative_to(pathlib.Path(posixpath.normpath(proj.as_posix()))).as_posix()
    except ValueError:
        return None


def protected(rel):
    return rel is not None and any(fnmatch.fnmatch(rel, pat) for pat in PROTECTED)


def contents(ti):
    out = [ti.get(k) for k in ("content", "new_string", "new_source")]
    for e in ti.get("edits") or []:
        if isinstance(e, dict):
            out.append(e.get("new_string"))
    return [c for c in out if isinstance(c, str)]


def main():
    p = read_payload()
    tool = str(p.get("tool_name") or "")
    ti = p.get("tool_input") if isinstance(p.get("tool_input"), dict) else {}
    proj = project_dir(p)
    cwd = p.get("cwd")
    reason = None
    if tool in WRITE_TOOLS:
        target = ti.get("file_path") or ti.get("path") or ti.get("notebook_path")
        if target and protected(rel_path(target, proj, cwd)):
            reason = f"{target} is a protected path; changes need a human (see hooks/README.md)"
        if not reason:
            for c in contents(ti):
                for name, rx in SECRET_PATTERNS:
                    if rx.search(c):
                        reason = f"content looks like a secret ({name}); do not write secrets to files"
                        break
                if reason:
                    break
    elif tool == "Bash":
        cmd = str(ti.get("command") or "")
        if BASH_WRITE.search(cmd):
            for pat in PROTECTED:
                lit = pat.rstrip("*")
                if lit and lit in cmd:
                    reason = f"command appears to modify protected path {pat}"
                    break
    if reason:
        emit(p, "pretool_guard", "blocked", "pretool-guard", tool=tool or None,
             permission_decision="deny", details={"reason": reason})
        return block(reason)
    return 0


if __name__ == "__main__":
    sys.exit(guarded(main))
