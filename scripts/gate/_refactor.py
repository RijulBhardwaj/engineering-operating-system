#!/usr/bin/env python3
"""Implementation of refactor-check.sh (see that file for usage)."""
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "validate"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, parser
from _guard import TEST_RE


def git(root, *a):
    p = subprocess.run(["git", "-C", str(root), *a], capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode("utf-8", "replace").strip())
    return p.stdout.decode("utf-8", "replace")


def main():
    p = parser("Refactor safety check.", project=True)
    p.add_argument("--base")
    a = p.parse_args()
    rep = Report("refactor-check")
    if not a.base:
        rep.skip("no base ref (pass --base REF)")
        return rep.finish(a.json)
    try:
        commits = git(a.root, "rev-list", "--reverse", f"{a.base}..HEAD").split()
        for c in commits:
            for ln in git(a.root, "diff-tree", "--no-commit-id", "-r", "-M", "--name-status", c).splitlines():
                parts = ln.split("\t")
                m = re.match(r"R(\d+)$", parts[0])
                if m and int(m.group(1)) < 100:
                    rep.finding("RENAME-AND-EDIT", "error", parts[-1], 0,
                                f"commit {c[:8]} renames {parts[1]} and edits it (similarity {m.group(1)}%)")
        names = set(git(a.root, "diff", "--name-only", "--no-renames", a.base, "--").split("\n"))
        names |= set(git(a.root, "ls-files", "--others", "--exclude-standard").split("\n"))
    except RuntimeError as e:
        rep.skip(f"git unavailable: {e}")
        return rep.finish(a.json)
    for f in sorted(n for n in names if n and TEST_RE.search(n)):
        rep.finding("TESTS-EDITED", "error", f, 0, "a refactor must not change test files")
    rep.ok(len(commits))
    return rep.finish(a.json)


if __name__ == "__main__":
    sys.exit(main())
