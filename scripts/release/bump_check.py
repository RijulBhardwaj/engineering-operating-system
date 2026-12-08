#!/usr/bin/env python3
"""Check declared version against Conventional Commits (see bump-check.sh for usage)."""
import json
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "validate"))
from _common import Report, main, parser  # noqa: E402
from changelog import compare_semver, parse_semver  # noqa: E402

CC = re.compile(r"^(\w+)(\([^)]*\))?(!)?:\s")
LEVELS = {"none": 0, "patch": 1, "minor": 2, "major": 3}
VERSION_FILES = (".claude-plugin/plugin.json", "package.json", "VERSION", "pyproject.toml")


def git(root, *args):
    p = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    return p.stdout if p.returncode == 0 else None


def read_version(root, explicit=None):
    cands = [explicit] if explicit else VERSION_FILES
    for c in cands:
        f = pathlib.Path(root) / c
        if not f.is_file():
            continue
        t = f.read_text(encoding="utf-8")
        if f.suffix == ".json":
            v = json.loads(t).get("version")
        elif f.suffix == ".toml":
            m = re.search(r'^version\s*=\s*"([^"]+)"', t, re.M)
            v = m and m.group(1)
        else:
            v = t.strip()
        if v:
            return v, c
    return None, None


def latest_tag(root):
    out = git(root, "tag", "--merged", "HEAD")
    best = None
    for t in (out or "").split():
        sv = parse_semver(t)
        if sv and (best is None or compare_semver(sv, best[0]) > 0):
            best = (sv, t)
    return best[1] if best else None


def required_level(root, base):
    out = git(root, "log", "--no-merges", "--format=%s%x1f%b%x1e", f"{base}..HEAD") or ""
    level, n = "none", 0
    for rec in out.split("\x1e"):
        if not rec.strip():
            continue
        n += 1
        subj, _, body = rec.strip().partition("\x1f")
        m = CC.match(subj)
        lv = "none"
        if m:
            lv = {"feat": "minor", "fix": "patch", "perf": "patch"}.get(m.group(1), "none")
            if m.group(3):
                lv = "major"
        if re.search(r"^BREAKING[ -]CHANGE:", body, re.M):
            lv = "major"
        if LEVELS[lv] > LEVELS[level]:
            level = lv
    return level, n


def declared_level(old, new):
    c = compare_semver(new, old)
    if c < 0:
        return "backwards"
    if c == 0:
        return "none"
    if new[0] > old[0]:
        return "major"
    if new[1] > old[1]:
        return "minor"
    return "patch"


def evaluate(root, base, version_file, changelog, report):
    ver, vf = read_version(root, version_file)
    if ver is None or parse_semver(ver) is None:
        report.error(vf or "version", f"no valid SemVer version found (got {ver!r})")
        return
    base = base or latest_tag(root)
    if base is None:
        report.ok()
        return  # no prior release to compare against
    old = parse_semver(base)
    if old is None:
        report.error(vf, f"base {base} is not a SemVer tag; use a tag")
        return
    new = parse_semver(ver)
    req, n = required_level(root, base)
    got = declared_level(old, new)
    if got == "backwards":
        report.finding("BUMP-BACKWARDS", "error", vf, 0, f"version {ver} is lower than {base}")
        return
    need = req
    if req == "major" and old[0] == 0:
        need = "minor"  # 0.y.z: public API not stable (SemVer item 4)
    if LEVELS[got] < LEVELS[need]:
        report.finding("BUMP-LOW", "error", vf, 0,
                       f"{n} commit(s) since {base} require a {need} bump (found {req}); declared {ver} is {got}")
    elif req == "none" or got != "none":
        report.ok()
    if got != "none":
        cl = pathlib.Path(changelog) if changelog else pathlib.Path(root) / "CHANGELOG.md"
        if cl.is_file() and not re.search(rf"^##\s+\[{re.escape(ver)}\]", cl.read_text(encoding="utf-8"), re.M):
            report.finding("BUMP-CHANGELOG", "error", "CHANGELOG.md", 0, f"no changelog heading for {ver}")


def run():
    p = parser("Check declared version against Conventional Commits", project=True)
    p.add_argument("--base")
    p.add_argument("--version-file")
    p.add_argument("--changelog")
    a = p.parse_args()
    r = Report("bump-check")
    evaluate(a.root, a.base, a.version_file, a.changelog, r)
    return r.finish(a.json)


if __name__ == "__main__":
    main(run)
