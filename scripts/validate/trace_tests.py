#!/usr/bin/env python3
"""Code traceability for an EOS project: PRD -> tasks -> test code (complements trace.py, which traces documents).

Every requirement id defined in docs/eos/PRD.md (pattern REQ-<n>, word-bounded, so REQ-1 never
matches inside REQ-10) must appear in docs/eos/tasks.md AND in docs/eos/test-plan.md or a test file
(any file under tests/ or test/, or named test_*, *_test.*, *.test.*, *.spec.*). An id used in
tasks or tests but absent from the PRD is an orphan (error). Run with --root <project-dir>.
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, parser

REQ = re.compile(r"\bREQ-[0-9]+\b")
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build"}
TEST_NAME = re.compile(r"^(test_.*|.*_test\..*|.*\.test\..*|.*\.spec\..*)$")


def ids(path):
    return set(REQ.findall(path.read_text(errors="replace"))) if path.is_file() else set()


def test_files(root):
    for p in root.rglob("*"):
        if not p.is_file() or SKIP_DIRS & set(p.relative_to(root).parts):
            continue
        parts = p.relative_to(root).parts
        if TEST_NAME.match(p.name) or (parts and parts[0] in {"tests", "test"}):
            yield p


def main():
    a = parser(__doc__).parse_args()
    root = pathlib.Path(a.root)
    eos = root / "docs" / "eos"
    r = Report("trace")
    prd = eos / "PRD.md"
    if not prd.is_file():
        r.error("docs/eos/PRD.md", "missing")
        return r.finish()
    reqs = ids(prd)
    if not reqs:
        r.error("docs/eos/PRD.md", "defines no REQ-<n> requirement ids")
        return r.finish()
    tasks = ids(eos / "tasks.md")
    if not (eos / "tasks.md").is_file():
        r.error("docs/eos/tasks.md", "missing")
    tested = ids(eos / "test-plan.md")
    for f in test_files(root):
        tested |= ids(f)
    for q in sorted(reqs, key=lambda s: int(s[4:])):
        missing = [w for w, s in (("tasks.md", tasks), ("tests/test-plan", tested)) if q not in s]
        if missing:
            r.error(q, "not referenced in " + " or ".join(missing))
        else:
            r.ok()
    for q in sorted((tasks | tested) - reqs, key=lambda s: int(s[4:])):
        r.error(q, "referenced in tasks/tests but not defined in PRD.md (orphan)")
    return r.finish()


if __name__ == "__main__":
    sys.exit(main())
