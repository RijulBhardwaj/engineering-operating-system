#!/usr/bin/env python3
"""ConfigChange hook (G-042): permission or settings changes need a human approval.

stdin: Claude Code hook JSON; fields used (Live-unverified): source, file_path. Exit 2 blocks.
A change is allowed only when `<docs>/security/approvals.jsonl` has a record with scope
`permission-change` whose artifact_sha256 equals sha256 (CRLF normalised) of the changed
file as it is now. Record it with the `eos-approve` skill after reviewing the file.
When the payload names no readable file, the change is blocked: a human must approve it.
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "validate"))
from _artifact import sha256_file  # noqa: E402
from _hooklib import block, emit, guarded, project_dir, read_payload  # noqa: E402


def approved(proj, digest):
    f = proj / "docs" / "eos" / "security" / "approvals.jsonl"
    if not f.is_file() or not digest:
        return False
    for line in f.read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and r.get("scope") == "permission-change" and r.get("artifact_sha256") == digest:
            return True
    return False


def main():
    p = read_payload()
    proj = project_dir(p)
    fp = p.get("file_path")
    digest = None
    if fp:
        path = pathlib.Path(fp)
        path = path if path.is_absolute() else proj / path
        try:
            digest = sha256_file(path)
        except OSError:
            digest = None
    if approved(proj, digest):
        emit(p, "config_change", "passed", "config-change-hook", permission_decision="allow",
             artifact_path=fp, artifact_sha256=digest)
        return 0
    emit(p, "config_change", "blocked", "config-change-hook", permission_decision="deny",
         artifact_path=fp, artifact_sha256=digest, details={"source": p.get("source")})
    return block(f"configuration change ({p.get('source') or 'unknown source'}, {fp or 'no file named'}) has no "
                 "approvals.jsonl record with scope permission-change for the current file hash")


if __name__ == "__main__":
    sys.exit(guarded(main))
