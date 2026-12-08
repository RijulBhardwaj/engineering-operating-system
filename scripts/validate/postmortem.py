#!/usr/bin/env python3
"""Validate postmortems (policies/incident-policy.md INC-R4..R7).

Usage: postmortem.py [--root DIR] [--docs DIR] [--file F ...] [--json]
Default files: <docs>/postmortems/*.md. No postmortem found = pass (nothing to check).

Format (proposal; field lines may be `**Key:** v`, `- Key: v` or `Key: v`):
  Detected / Mitigated / Resolved   ISO 8601 timestamps, detected <= mitigated <= resolved
  Trigger                           the postmortem trigger criterion met (INC-R4, INC-R5)
  Author, Reviewer                  reviewer must differ from author (INC-R7)
  Release (optional)                version/tag of the failed deployment (read by metrics/dora.py)
  Sections: Summary, Timeline, Root cause, Impact, Action items (table with Action, Owner, Due, Issue)
Errors: missing/unparseable/misordered timestamps, missing trigger, reviewer missing or equal to author, missing
section, action item without owner or valid YYYY-MM-DD due date. Warnings: no Issue column/value, wording that
names blame (heuristic).
Importable: parse_postmortem(text) -> dict.
Exit: 0 pass, 1 findings, 2 usage.
"""
import datetime
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import EXIT_USAGE, Report, main, parser, rel  # noqa: E402

SECTIONS = ("summary", "timeline", "root cause", "impact", "action items")
PLACEHOLDER = re.compile(r"^(|tbd|todo|n/?a|-|<.*>)$", re.I)
BLAME = re.compile(r"\b(human error|careless|negligen|(?:was|is) at fault|blame[sd]? )", re.I)


def parse_ts(s):
    try:
        d = datetime.datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)


def parse_postmortem(text):
    fields, sections, actions = {}, set(), []
    header = None
    for i, ln in enumerate(text.splitlines(), 1):
        h = re.match(r"^#{2,}\s+(.*?)\s*$", ln)
        if h:
            sections.add(h.group(1).lower())
            continue
        m = re.match(r"^\s*(?:[-*]\s+)?(?:\*\*)?([A-Za-z][A-Za-z ]{1,24}?)(?::\*\*|\*\*:|:)\s*(.*?)\s*$", ln)
        if m and not ln.lstrip().startswith("|"):
            fields.setdefault(m.group(1).strip().lower().replace(" at", ""), (m.group(2).strip("* "), i))
        if ln.lstrip().startswith("|"):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if header is None and any(c.lower() == "action" for c in cells):
                header = [c.lower() for c in cells]
            elif header and not all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                actions.append((i, dict(zip(header, cells))))
    return {"fields": fields, "sections": sections, "actions": actions, "header": header}


def check(text, path, r):
    pm = parse_postmortem(text)
    f = pm["fields"]
    ts = {}
    for k in ("detected", "mitigated", "resolved"):
        v = f.get(k)
        if not v or PLACEHOLDER.match(v[0]):
            r.finding("PM-TIME", "error", path, v[1] if v else 0, f"missing {k} timestamp")
        elif parse_ts(v[0]) is None:
            r.finding("PM-TIME", "error", path, v[1], f"{k} timestamp {v[0]!r} is not ISO 8601")
        else:
            ts[k] = parse_ts(v[0])
    order = [k for k in ("detected", "mitigated", "resolved") if k in ts]
    for a, b in zip(order, order[1:]):
        if ts[a] > ts[b]:
            r.finding("PM-ORDER", "error", path, f[b][1], f"{b} is before {a}")
    t = f.get("trigger")
    if not t or PLACEHOLDER.match(t[0]):
        r.finding("PM-TRIGGER", "error", path, 0, "missing trigger criterion (INC-R4/R5)")
    rv, au = f.get("reviewer"), f.get("author")
    if not rv or PLACEHOLDER.match(rv[0]):
        r.finding("PM-REVIEW", "error", path, 0, "missing reviewer (INC-R7)")
    elif au and au[0].lower() == rv[0].lower():
        r.finding("PM-REVIEW", "error", path, rv[1], "reviewer is the author (INC-R7)")
    for s in SECTIONS:
        if not any(h.startswith(s) for h in pm["sections"]):
            r.finding("PM-SECTION", "error", path, 0, f"missing section {s!r}")
    if not pm["actions"]:
        r.finding("PM-ACTIONS", "error", path, 0, "no action items in the Action items table")
    for ln, row in pm["actions"]:
        if PLACEHOLDER.match(row.get("action", "")):
            continue
        if PLACEHOLDER.match(row.get("owner", "")):
            r.finding("PM-OWNER", "error", path, ln, "action item without owner (INC-R6)")
        due = row.get("due", "")
        try:
            datetime.date.fromisoformat(due)
        except ValueError:
            r.finding("PM-DUE", "error", path, ln, f"action item due date {due!r} is not YYYY-MM-DD (INC-R6)")
        if PLACEHOLDER.match(row.get("issue", row.get("tracking issue", ""))):
            r.finding("PM-ISSUE", "warn", path, ln, "action item has no tracking issue (INC-R6)")
    for i, ln in enumerate(text.splitlines(), 1):
        if BLAME.search(ln):
            r.finding("PM-BLAME", "warn", path, i, "wording may assign blame; name a system cause (INC-R5)")
    r.ok()


def run():
    p = parser(__doc__.splitlines()[0], project=True)
    p.add_argument("--file", action="append", help="postmortem file (repeatable)")
    a = p.parse_args()
    root = pathlib.Path(a.root)
    files = [pathlib.Path(x) for x in a.file] if a.file else sorted((pathlib.Path(a.docs) / "postmortems").glob("*.md"))
    r = Report("postmortem")
    for f in files:
        if not f.is_file():
            print(f"postmortem.py: {f} not found", file=sys.stderr)
            return EXIT_USAGE
        check(f.read_text(encoding="utf-8"), rel(f, root), r)
    return r.finish(a.json)


if __name__ == "__main__":
    main(run)
