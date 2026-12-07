#!/usr/bin/env python3
"""Stop hook: do not let a session finish an EOS build with a missing, failing or stale QA gate.

Fires only when <project>/docs/eos/tasks.md exists (stage 5+) and docs/eos/project.yaml does not
set `enforce_gate: false`. Blocks at most once per stop chain (never when stop_hook_active is true).
Stale = the report's `source_fingerprint` differs from the current one. The fingerprint hashes
HEAD, `git diff HEAD` and untracked files, excluding docs/, *.md and gate-report.json, so
documentation-only or question-only turns never make the report stale. Without git, only a missing
or failing report blocks. Any read/parse error: allow, with a warning (fail open).

  stop_gate.py                       hook mode: payload on stdin
  stop_gate.py --fingerprint DIR     print DIR's source fingerprint (used by scripts/gate/run.sh)
"""
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys

EXCLUDE = [":(exclude)docs", ":(exclude)*.md", ":(exclude)gate-report.json"]
MAX_UNTRACKED_BYTES = 1_000_000  # bigger untracked files are hashed by size only


def git(args, cwd):
    p = subprocess.run(["git", *args], cwd=cwd, capture_output=True, timeout=20, check=False)
    if p.returncode != 0:
        raise RuntimeError("git failed")
    return p.stdout


def fingerprint(project):
    """sha256 of source state, or None when the dir is not a git work tree."""
    try:
        if git(["rev-parse", "--is-inside-work-tree"], project).strip() != b"true":
            return None
    except Exception:  # noqa: BLE001 -- not a git work tree
        return None
    h = hashlib.sha256()
    try:
        h.update(git(["rev-parse", "HEAD"], project))
    except RuntimeError:
        h.update(b"no-commits")
    try:
        h.update(git(["diff", "HEAD", "--binary", "--", ".", *EXCLUDE], project))
    except RuntimeError:  # no commits yet: staged content stands in for the diff
        h.update(git(["diff", "--cached", "--binary", "--", ".", *EXCLUDE], project))
    names = git(["ls-files", "--others", "--exclude-standard", "-z", "--", ".", *EXCLUDE], project)
    for name in sorted(n for n in names.split(b"\0") if n):
        f = pathlib.Path(project) / os.fsdecode(name)
        h.update(name)
        try:
            size = f.stat().st_size
            h.update(str(size).encode() if size > MAX_UNTRACKED_BYTES else f.read_bytes())
        except OSError:
            pass
    return h.hexdigest()


def enforce_disabled(eos):
    y = eos / "project.yaml"
    if not y.is_file():
        return False
    return bool(re.search(r"(?m)^\s*enforce_gate\s*:\s*(false|no|off)\s*(#.*)?$", y.read_text(errors="replace"), re.IGNORECASE))


REMEDY = 'run: bash "${CLAUDE_PLUGIN_ROOT}/scripts/gate/run.sh" . --report docs/eos/gate-report.json'


def decide(payload):
    """Return (decision, message). decision is 'block', 'warn' or None."""
    if payload.get("stop_hook_active"):
        return None, None
    project = pathlib.Path(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or ".")
    eos = project / "docs" / "eos"
    if not (eos / "tasks.md").is_file():
        return None, None
    if enforce_disabled(eos):
        return "warn", "engineering-os: QA gate enforcement is OFF (enforce_gate: false in docs/eos/project.yaml); list this in the ship report."
    rep = eos / "gate-report.json"
    if not rep.is_file():
        return "block", f"EOS project is past task decomposition but docs/eos/gate-report.json is missing. Before finishing, {REMEDY}, then report the result honestly (failures included). If this project should not be gated, the user can set enforce_gate: false in docs/eos/project.yaml."
    data = json.loads(rep.read_text())
    if not str(data.get("overall", "")).startswith("pass"):
        return "block", f"docs/eos/gate-report.json says overall={data.get('overall')!r}. Do not report the work as done. Fix the failing steps or state plainly that the gate fails; then {REMEDY}."
    current = fingerprint(project)
    if current and data.get("source_fingerprint") and data["source_fingerprint"] != current:
        return "block", f"Source files changed after the last QA gate run, so docs/eos/gate-report.json is stale. Before claiming completion, {REMEDY}."
    if current and not data.get("source_fingerprint"):
        return "warn", "engineering-os: gate-report.json has no source_fingerprint, so freshness was not checked. Re-run the gate with the current plugin."
    return None, None


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--fingerprint":
        print(fingerprint(sys.argv[2]) or "")
        return 0
    try:
        decision, msg = decide(json.load(sys.stdin))
    except Exception as e:  # noqa: BLE001 -- fail open by design
        print(json.dumps({"systemMessage": f"engineering-os stop gate skipped ({type(e).__name__}); QA gate freshness not checked."}))
        return 0
    if decision == "block":
        print(json.dumps({"decision": "block", "reason": msg}))
    elif decision == "warn":
        print(json.dumps({"systemMessage": msg}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
