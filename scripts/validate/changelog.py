#!/usr/bin/env python3
"""Validate CHANGELOG.md structure (Keep a Changelog) and SemVer headings (policies/progressive-delivery.md PD-R6, PD-R8).

Usage: changelog.py [--root DIR] [--docs DIR] [--file CHANGELOG.md] [--version X.Y.Z] [--json]

Checks (error unless noted): headings are `## [Unreleased]` or `## [X.Y.Z] - YYYY-MM-DD` with a valid SemVer
and a real date; no duplicate versions; newest first (SemVer order); `###` groups limited to Added, Changed,
Deprecated, Removed, Fixed, Security; a MAJOR release (X.0.0, X >= 1; not the oldest listed release) mentions migration notes. Warnings:
file does not start with `# Changelog`, empty release, repeated group, dates out of order, a Removed group with no
earlier Deprecated group. `--version` additionally requires a heading for that version.
Link reference definitions and "entries match the diff" are not checked (not machine-checkable offline).
Also importable: parse_semver, compare_semver, check_changelog.
Exit: 0 pass, 1 findings, 2 usage.
"""
import datetime
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import EXIT_USAGE, Report, main, parser, rel  # noqa: E402

GROUPS = ("Added", "Changed", "Deprecated", "Removed", "Fixed", "Security")
SEMVER_RE = re.compile(
    r"^v?(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*)(?:\.(?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*))*))?"
    r"(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$")
HEAD_RE = re.compile(r"^##\s+(.*?)\s*$")
VERSION_HEAD_RE = re.compile(r"^\[?([^\]\s]+)\]?(?:\s+-\s+(\S+))?(?:\s+\[YANKED\])?\s*$")


def parse_semver(s):
    """Return (major, minor, patch, prerelease_tuple_or_None) or None when `s` is not SemVer."""
    m = SEMVER_RE.match(s.strip())
    if not m:
        return None
    pre = tuple(m.group(4).split(".")) if m.group(4) else None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)), pre)


def _pre_key(pre):
    if pre is None:
        return (1,)  # a release outranks its pre-releases
    return (0, tuple((0, int(i), "") if i.isdigit() else (1, 0, i) for i in pre))


def compare_semver(a, b):
    """-1, 0, 1 for parsed versions a, b (build metadata ignored, as SemVer specifies)."""
    ka = (a[0], a[1], a[2], _pre_key(a[3]))
    kb = (b[0], b[1], b[2], _pre_key(b[3]))
    return (ka > kb) - (ka < kb)


def _date(s):
    try:
        return datetime.date.fromisoformat(s) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s or "") else None
    except ValueError:
        return None


def parse_blocks(text):
    """Split into [{heading, line, version, date, groups:[(name, line, entries)], body}]."""
    lines = text.splitlines()
    blocks, cur = [], None
    for i, ln in enumerate(lines, 1):
        h = HEAD_RE.match(ln) if not ln.startswith("###") else None
        if h:
            cur = {"heading": h.group(1), "line": i, "groups": [], "body": []}
            blocks.append(cur)
            continue
        if cur is None:
            continue
        cur["body"].append(ln)
        g = re.match(r"^###\s+(.*?)\s*$", ln)
        if g:
            cur["groups"].append({"name": g.group(1), "line": i, "entries": 0})
        elif cur["groups"] and re.match(r"^\s*[-*+]\s+\S", ln):
            cur["groups"][-1]["entries"] += 1
    return blocks


def check_changelog(text, path, report, require_version=None):
    lines = text.splitlines()
    first = next((ln for ln in lines if ln.strip()), "")
    if not re.match(r"^#\s+Changelog\b", first, re.I):
        report.finding("CL-TITLE", "warn", path, 1, "file should start with a `# Changelog` title")
    blocks = parse_blocks(text)
    if not blocks:
        report.error(path, "no `## ` release headings found")
        return
    seen, prev = {}, None  # prev = (parsed, date, version string)
    removed_blocks = []
    for b in blocks:
        m = VERSION_HEAD_RE.match(b["heading"])
        name = m.group(1) if m else b["heading"]
        if name.lower() == "unreleased":
            b["version"] = None
            if b is not blocks[0]:
                report.finding("CL-ORDER", "error", path, b["line"], "`Unreleased` must be the first release heading")
            continue
        sv = parse_semver(name) if m else None
        if sv is None or name.startswith("v"):
            report.finding("CL-VERSION", "error", path, b["line"],
                           f"heading {b['heading']!r} is not `[X.Y.Z] - YYYY-MM-DD` with a SemVer version")
            continue
        b["version"] = name
        d = _date(m.group(2))
        if d is None:
            report.finding("CL-DATE", "error", path, b["line"], f"version {name} needs a valid ISO date (`## [{name}] - YYYY-MM-DD`)")
        if name in seen:
            report.finding("CL-DUP", "error", path, b["line"], f"duplicate version {name} (first at line {seen[name]})")
            continue
        seen[name] = b["line"]
        if prev is not None:
            c = compare_semver(sv, prev[0])
            if c >= 0:
                report.finding("CL-ORDER", "error", path, b["line"],
                               f"version {name} is not older than {prev[2]} above it (newest first)")
            elif d and prev[1] and d > prev[1]:
                report.finding("CL-DATE-ORDER", "warn", path, b["line"], f"date of {name} is later than that of newer {prev[2]}")
        prev = (sv, d, name)
        _check_groups(b, name, sv, path, report, removed_blocks, first_release=(b is [x for x in blocks if x.get('heading')][-1]))
        report.ok()
    for b in blocks:
        if b.get("version") is None:
            _check_groups(b, "Unreleased", None, path, report, removed_blocks, release=False)
    # Removal must follow an earlier deprecation (PD-R8): a Removed group needs a Deprecated group in an older block.
    ordered = [b for b in blocks if b.get("version")]
    for idx, b in enumerate(ordered):
        if any(g["name"] == "Removed" and g["entries"] for g in b["groups"]):
            if not any(g["name"] == "Deprecated" and g["entries"] for o in ordered[idx + 1:] for g in o["groups"]):
                report.finding("CL-REMOVED", "warn", path, b["line"],
                               f"{b['version']} has Removed entries but no earlier release lists Deprecated")
    if require_version and require_version not in seen:
        report.finding("CL-MISSING", "error", path, 0, f"no changelog heading for version {require_version}")


def _check_groups(b, name, sv, path, report, removed_blocks, release=True, first_release=False):
    names = [g["name"] for g in b["groups"]]
    for g in b["groups"]:
        if g["name"] not in GROUPS:
            report.finding("CL-GROUP", "error", path, g["line"], f"group {g['name']!r} is not one of {', '.join(GROUPS)}")
    for n in sorted({n for n in names if names.count(n) > 1}):
        report.finding("CL-GROUP-DUP", "warn", path, b["line"], f"group {n!r} appears more than once under {name}")
    if release and not any(g["entries"] for g in b["groups"]):
        report.finding("CL-EMPTY", "warn", path, b["line"], f"release {name} has no entries")
    if release and not first_release and sv and sv[0] >= 1 and sv[1] == 0 and sv[2] == 0 and sv[3] is None:
        if not re.search(r"migrat", "\n".join(b["body"]), re.I):
            report.finding("CL-MIGRATION", "error", path, b["line"], f"MAJOR release {name} needs migration notes (PD-R8)")


def run():
    p = parser(__doc__.splitlines()[0], project=True)
    p.add_argument("--file", help="changelog path (default <root>/CHANGELOG.md)")
    p.add_argument("--version", help="require a heading for this version")
    a = p.parse_args()
    root = pathlib.Path(a.root)
    f = pathlib.Path(a.file) if a.file else root / "CHANGELOG.md"
    r = Report("changelog")
    if not f.is_file():
        print(f"changelog.py: {f} not found", file=sys.stderr)
        return EXIT_USAGE
    check_changelog(f.read_text(encoding="utf-8"), rel(f, root), r, a.version)
    return r.finish(a.json)


if __name__ == "__main__":
    main(run)
