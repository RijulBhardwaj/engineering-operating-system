#!/usr/bin/env python3
"""Implementation of guard-tests.sh (see that file for usage)."""
import fnmatch
import json
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "validate"))
from _common import EXIT_USAGE, Report, parser

TEST_RE = re.compile(r"(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]*\.py$|_test\.(py|go)$|\.(test|spec)\.[jt]sx?$")
TESTDEF_RE = re.compile(r"^\s*(?:async\s+)?def\s+(test\w*)\s*\(|^\s*(?:it|test)\s*\(\s*['\"`]([^'\"`]+)|^\s*func\s+(Test\w+)\s*\(")
SKIP_RE = re.compile(r"@pytest\.mark\.(skip|xfail|skipif)|pytest\.(skip|xfail)\(|@unittest\.(skip|expectedFailure)"
                     r"|\b(it|test|describe)\.(skip|todo|fails)\b|\bx(it|describe)\s*\(|\bt\.Skip(Now)?\(")
ASSERT_RE = re.compile(r"\bassert\b|\bself\.assert\w+|\bexpect\s*\(|\bt\.(Error|Fatal)f?\(|\bpytest\.raises\b")
SUPPRESS_RE = re.compile(r"#\s*noqa|#\s*type:\s*ignore|#\s*pylint:\s*disable|eslint-disable|#\s*nosec|#\s*shellcheck\s+disable"
                         r"|#\s*pragma:\s*no cover|@ts-ignore|@ts-expect-error")
LINT_CFG = re.compile(r"(^|/)(ruff\.toml|\.ruff\.toml|\.flake8|mypy\.ini|\.pylintrc|\.eslintrc[^/]*|eslint\.config\.[a-z]+"
                      r"|\.shellcheckrc|\.pre-commit-config\.yaml|\.gitleaks\.toml)$")


def git(root, *a):
    p = subprocess.run(["git", "-C", str(root), *a], capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode("utf-8", "replace").strip())
    return p.stdout.decode("utf-8", "replace")


def collect(root, base):
    """{path: {'added': [...], 'removed': [...], 'deleted': bool}} for tracked diff plus untracked files."""
    files = {}
    cur = None
    for line in git(root, "diff", "-U0", "--no-color", "--no-ext-diff", "--no-renames", base, "--").splitlines():
        if line.startswith("diff --git "):
            cur = None
        elif line.startswith("+++ ") or line.startswith("--- "):
            p = line[4:]
            if p != "/dev/null":
                cur = files.setdefault(p[2:], {"added": [], "removed": [], "deleted": False})
        elif line.startswith("+") and cur is not None:
            cur["added"].append(line[1:])
        elif line.startswith("-") and cur is not None:
            cur["removed"].append(line[1:])
    for name, info in files.items():
        if not (pathlib.Path(root) / name).exists():
            info["deleted"] = True
    for f in git(root, "ls-files", "--others", "--exclude-standard", "-z").split("\0"):
        if f:
            try:
                txt = (pathlib.Path(root) / f).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            files[f] = {"added": txt.splitlines(), "removed": [], "deleted": False}
    return files


def glob_re(g):
    out, i = "", 0
    while i < len(g):
        if g.startswith("**/", i):
            out += "(?:.*/)?"; i += 3
        elif g.startswith("**", i):
            out += ".*"; i += 2
        elif g[i] == "*":
            out += "[^/]*"; i += 1
        elif g[i] == "?":
            out += "[^/]"; i += 1
        else:
            out += re.escape(g[i]); i += 1
    return re.compile("^" + out + "$")


def allowed(path, globs):
    for g in globs:
        g = g.rstrip("/")
        if glob_re(g).match(path) or fnmatch.fnmatch(path, g) or path.startswith(g + "/"):
            return True
    return False


def names(lines):
    out = []
    for ln in lines:
        m = TESTDEF_RE.match(ln)
        if m:
            out.append(next(x for x in m.groups() if x))
    return out


def main():
    p = parser("Guard against test weakening, suppression growth and scope creep.", project=True)
    p.add_argument("--base")
    p.add_argument("--features")
    p.add_argument("--task")
    p.add_argument("--task-files", action="append", default=[])
    a = p.parse_args()
    rep = Report("guard-tests")
    base = a.base
    if not base:
        rep.skip("no base ref (pass --base REF)")
        return rep.finish(a.json)
    root = pathlib.Path(a.root)
    try:
        files = collect(root, base)
    except RuntimeError as e:
        rep.skip(f"git diff against {base} failed: {e}")
        return rep.finish(a.json)

    globs = [g for x in a.task_files for g in x.split(",") if g]
    touches_tests = False
    if a.task:
        fp = pathlib.Path(a.features) if a.features else root / "docs" / "eos" / "features.json"
        try:
            tasks = json.loads(fp.read_text())["tasks"]
        except (OSError, ValueError, KeyError) as e:
            print(f"cannot read tasks from {fp}: {e}", file=sys.stderr)
            return EXIT_USAGE
        task = next((t for t in tasks if t.get("id") == a.task), None)
        if task is None:
            print(f"task {a.task} not in {fp}", file=sys.stderr)
            return EXIT_USAGE
        globs = globs or list(task.get("files", []))
        touches_tests = bool(task.get("touches_tests"))
    scoped = bool(globs) or bool(a.task)

    sup_add = sup_rem = 0
    for path, info in sorted(files.items()):
        rep.ok()
        is_test = bool(TEST_RE.search(path))
        if scoped and not allowed(path, globs) and not (touches_tests and is_test):
            rep.finding("SCOPE", "error", path, 0, "file changed outside the task's allowed files")
        if LINT_CFG.search(path) or (path.endswith("pyproject.toml") and any(
                re.search(r"ruff|mypy|pytest|pylint|flake8|coverage", ln) for ln in info["added"] + info["removed"])):
            rep.finding("LINT-CONFIG", "error", path, 0, "linter or test configuration edited")
        sup_add += sum(bool(SUPPRESS_RE.search(ln)) for ln in info["added"])
        sup_rem += sum(bool(SUPPRESS_RE.search(ln)) for ln in info["removed"])
        if is_test and not touches_tests:
            if info["deleted"]:
                rep.finding("TEST-DELETED", "error", path, 0, "test file deleted")
            gone = sorted(set(names(info["removed"])) - set(names(info["added"])))
            for n in gone:
                if not info["deleted"]:
                    rep.finding("TEST-REMOVED", "error", path, 0, f"test removed: {n}")
            for ln in info["added"]:
                if SKIP_RE.search(ln):
                    rep.finding("SKIP-ADDED", "error", path, 0, f"skip/xfail marker added: {ln.strip()[:80]}")
            na = sum(bool(ASSERT_RE.search(ln)) for ln in info["added"])
            nr = sum(bool(ASSERT_RE.search(ln)) for ln in info["removed"])
            if nr > na and not info["deleted"]:
                rep.finding("ASSERT-DROP", "error", path, 0, f"assert count dropped by {nr - na}")
    if sup_add > sup_rem:
        rep.finding("SUPPRESSION-GROWTH", "error", "(diff)", 0,
                    f"lint/type suppression comments grew by {sup_add - sup_rem}")
    return rep.finish(a.json)


if __name__ == "__main__":
    sys.exit(main())
