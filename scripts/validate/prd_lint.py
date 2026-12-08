#!/usr/bin/env python3
"""Lint a PRD (default docs/eos/PRD.md). Rules: policies/requirements-policy.md REQ-R1..R5 plus
docs/research/R-A-discovery-design.md stage A gate checks 1-7.

Finding ids: REQ-R1..REQ-R5 where a policy rule applies, PRD-HEADING and PRD-PLACEHOLDER otherwise.
Conventions this lint assumes (proposals, see the Deviations list in the build report):
- Functional requirements live under a heading containing "functional requirements" (not
  "non-functional"), as table rows whose first cell is REQ-n or as lines starting with REQ-n.
- Non-goals: a heading, bold label or bullet "Non-goals" followed by at least one entry.
- Assumptions: a table whose header has Assumption, Owner and Status columns.
- Open questions: rows of a table with a Question column (Owner, Blocking columns), or bullets
  starting `OQ-n` or `Qn:`; each carries an owner and a blocking / non-blocking flag.
Other spec lints import the section and requirement helpers from here.
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, parser, rel  # noqa: E402
import _md  # noqa: E402

REQUIRED_HEADINGS = [
    ("problem statement", r"problem"),
    ("target users", r"users"),
    ("goals / non-goals", r"goals"),
    ("functional requirements", r"^(?!non-?)functional requirements"),
    ("non-functional requirements", r"non-?functional"),
    ("constraints", r"constraints"),
    ("success metrics", r"success metrics"),
    ("open questions", r"open questions"),
]
PLACEHOLDER = re.compile(r"\b(?:TBD|TODO)\b|_{3,}|<[A-Za-z][^<>\n]*>")
_INLINE_CODE = re.compile(r"`[^`\n]*`")
_REQ_LINE = re.compile(r"^\s*(?:[-*+]\s+|\d+[.)]\s+)?\**(REQ-\d+)\**\s*[:.\-–—)]*\**\s*(.*)$")
_REQ_CELL = re.compile(r"^\**(REQ-\d+)\**$")
_REFERENCE = re.compile(r"\d|NFR-|ADR-|REQ-|\[[^\]]+\]|https?://|\bsee\b", re.I)
_METRIC = re.compile(r"(?<![\w.-])\d[\d,]*(?:\.\d+)?\s*(?:%|[A-Za-z]+(?:/[A-Za-z]+)?)")
_NONE = {"", "none", "n/a", "na", "-", "—"}


def strip_inline_code(s):
    return _INLINE_CODE.sub("", s)


def section_range(text, pred):
    """(heading, first_body_line, last_body_line) of the first heading whose lowercased title
    satisfies pred, body running to the next heading of the same or higher level; or None."""
    hs = _md.headings(text)
    total = len(text.replace("\r\n", "\n").split("\n"))
    for i, h in enumerate(hs):
        if pred(h.title.lower()):
            stop = total
            for h2 in hs[i + 1:]:
                if h2.level <= h.level:
                    stop = h2.line - 1
                    break
            return h, h.line + 1, stop
    return None


def lines_of(text):
    return text.replace("\r\n", "\n").split("\n")


def table_line_set(tabs):
    s = set()
    for t in tabs:
        s.update(range(t["line"], t["line"] + 2 + len(t["rows"])))
    return s


def parse_requirements(text):
    """[{id, text, line}] for requirement definitions in the functional requirements section."""
    sec = section_range(text, lambda t: re.search(r"^(?!non-?)functional requirements", t)
                        or t.startswith("functional requirements"))
    if not sec:
        return []
    _, a, b = sec
    out = []
    tabs = [t for t in _md.tables(text) if a <= t["line"] <= b]
    for t in tabs:
        for i, row in enumerate(t["rows"]):
            m = _REQ_CELL.match(row[0]) if row else None
            if m:
                cells = row[1:]
                body = next((c for c in cells if re.search(r"\bshall\b", c, re.I)), " ".join(cells))
                out.append({"id": m.group(1), "text": body.strip(), "line": t["line"] + 2 + i})
    skip = table_line_set(tabs)
    for n, line in enumerate(lines_of(text), 1):
        if a <= n <= b and n not in skip:
            m = _REQ_LINE.match(line)
            if m:
                out.append({"id": m.group(1), "text": m.group(2).strip(), "line": n})
    out.sort(key=lambda r: r["line"])
    return out


def _nongoal_entries(lines):
    """Number of non-goal entries found, or None when no non-goals label exists."""
    pat = re.compile(r"(?i)^\s*(?:#{1,6}\s*|[-*]\s+)?\**non-?goals?\**\s*:?\**\s*(.*)$")
    for i, (n, line) in enumerate(lines):
        m = pat.match(line)
        if not m:
            continue
        count = 1 if m.group(1).strip().lower().strip("*. ") not in _NONE else 0
        for _, nxt in lines[i + 1:]:
            if re.match(r"^\s*#{1,6}\s", nxt) or re.match(r"^\s*\**[A-Za-z][\w /-]*\**\s*:\s*$", nxt):
                break
            bm = re.match(r"^\s*(?:[-*+]|\d+[.)])\s+(.*\S)", nxt)
            if bm and bm.group(1).strip().lower().strip("*. ") not in _NONE:
                count += 1
        return count
    return None


def lint_prd(text, path, rep):
    lines = list(enumerate(lines_of(text), 1))
    # Gate check 1: headings present and non-empty; no placeholders.
    for name, pat in REQUIRED_HEADINGS:
        sec = section_range(text, lambda t, p=pat: re.search(p, t))
        if not sec:
            rep.finding("PRD-HEADING", "error", path, 0, f"missing section '{name}'")
            continue
        h, a, b = sec
        if not any(lines[i - 1][1].strip() for i in range(a, b + 1)):
            rep.finding("PRD-HEADING", "error", path, h.line, f"section '{name}' is empty")
        else:
            rep.ok()
    fence = None
    for n, line in lines:
        m = re.match(r"^\s*(```|~~~)", line)
        if m:
            fence = None if fence == m.group(1) else (fence or m.group(1))
            continue
        if fence:
            continue
        mm = PLACEHOLDER.search(strip_inline_code(line))
        if mm:
            rep.finding("PRD-PLACEHOLDER", "error", path, n,
                        f"placeholder '{mm.group(0)}' left in the PRD")

    # REQ-R1: ids, uniqueness, contiguity, one sentence with shall.
    reqs = parse_requirements(text)
    if not reqs:
        rep.finding("REQ-R1", "error", path, 0,
                    "REQ-R1: no requirement lines `REQ-<n>` found under Functional requirements")
    seen = {}
    for r in reqs:
        if r["id"] in seen:
            rep.finding("REQ-R1", "error", path, r["line"],
                        f"REQ-R1: duplicate requirement id {r['id']} (first at line {seen[r['id']]})")
        seen.setdefault(r["id"], r["line"])
    nums = sorted({int(i.split("-")[1]) for i in seen})
    if nums and nums != list(range(1, nums[-1] + 1)):
        missing = sorted(set(range(1, nums[-1] + 1)) - set(nums))
        rep.finding("REQ-R1", "error", path, 0,
                    "REQ-R1: requirement ids are not contiguous from REQ-1, missing "
                    + ", ".join(f"REQ-{m}" for m in missing))
    for r in reqs:
        t = r["text"]
        if not re.search(r"\bshall\b", t, re.I):
            rep.finding("REQ-R1", "error", path, r["line"], f"REQ-R1: {r['id']} does not contain 'shall'")
        if re.search(r"[.!?]\s+[A-Z]", t):
            rep.finding("REQ-R1", "error", path, r["line"], f"REQ-R1: {r['id']} is more than one sentence")
        # REQ-R2: EARS pattern, warning only.
        if re.search(r"\bshall\b", t, re.I):
            ears = re.match(r"(?i)^(while|when|where|if)\b.*\bshall\b", t) or \
                re.match(r"^[A-Za-z][^,;:]*?\bshall\b", t)
            if not ears:
                rep.finding("REQ-R2", "warn", path, r["line"],
                            f"REQ-R2: {r['id']} does not match an EARS pattern (While/When/If-then/Where/plain shall)")
            elif re.match(r"(?i)^if\b", t) and not re.search(r"\bthen\b", t, re.I):
                rep.finding("REQ-R2", "warn", path, r["line"],
                            f"REQ-R2: {r['id']} uses 'If' without 'then'")
        # REQ-R3: vague terms unless a number or reference is present.
        if not _REFERENCE.search(t):
            for term, _ in _md.vague_terms(t):
                rep.finding("REQ-R3", "error", path, r["line"],
                            f"REQ-R3: {r['id']} uses unquantified vague term '{term}'")
        rep.ok()

    # REQ-R4: non-goal, numeric metric, assumptions table.
    gsec = section_range(text, lambda t: "goals" in t)
    scope = [lines[i - 1] for i in range(gsec[1], gsec[2] + 1)] if gsec else lines
    ng = _nongoal_entries(scope)
    if not ng:
        rep.finding("REQ-R4", "error", path, gsec[0].line if gsec else 0,
                    "REQ-R4: no non-goal entry (add a 'Non-goals' list with at least one item)")
    else:
        rep.ok()
    msec = section_range(text, lambda t: "success metrics" in t)
    if msec:
        body = "\n".join(l for i, l in lines if msec[1] <= i <= msec[2])
        body = re.sub(r"\b(?:REQ|NFR)-\d+\b", "", strip_inline_code(body))
        if not _METRIC.search(body):
            rep.finding("REQ-R4", "error", path, msec[0].line,
                        "REQ-R4: success metrics need at least one numeric target with a unit")
        else:
            rep.ok()
    tabs = _md.tables(text)
    atabs = [t for t in tabs if any("assumption" in h.lower() for h in t["header"])]
    if not atabs:
        rep.finding("REQ-R4", "error", path, 0,
                    "REQ-R4: no Assumptions table (columns Assumption, Owner, Status)")
    for t in atabs:
        hdr = [h.lower() for h in t["header"]]
        oi = next((i for i, h in enumerate(hdr) if "owner" in h), None)
        si = next((i for i, h in enumerate(hdr) if "status" in h), None)
        if oi is None or si is None or not t["rows"]:
            rep.finding("REQ-R4", "error", path, t["line"],
                        "REQ-R4: Assumptions table needs Owner and Status columns and at least one row")
            continue
        for k, row in enumerate(t["rows"]):
            if len(row) <= max(oi, si) or not row[oi].strip() or not row[si].strip():
                rep.finding("REQ-R4", "error", path, t["line"] + 2 + k,
                            "REQ-R4: assumption row lacks an owner or status")
            else:
                rep.ok()

    # REQ-R5: open questions with owner and blocking flag; blocking fails.
    qsec = section_range(text, lambda t: "open questions" in t)
    qa, qb = (qsec[1], qsec[2]) if qsec else (0, 0)
    skip = set()
    for t in tabs:
        hdr = [h.lower() for h in t["header"]]
        if not (qa <= t["line"] <= qb) or not any("question" in h for h in hdr):
            continue
        skip |= table_line_set([t])
        oi = next((i for i, h in enumerate(hdr) if "owner" in h), None)
        bi = next((i for i, h in enumerate(hdr) if "block" in h), None)
        for k, row in enumerate(t["rows"]):
            ln = t["line"] + 2 + k
            owner = row[oi].strip() if oi is not None and oi < len(row) else ""
            flag = row[bi].strip().lower() if bi is not None and bi < len(row) else ""
            _check_question(rep, path, ln, owner, flag)
    for n, line in lines:
        if qa <= n <= qb and n not in skip:
            m = re.match(r"^\s*[-*+]\s+((?:OQ-\d+|Q\d*[:.]).*)$", line)
            if m:
                body = m.group(1)
                om = re.search(r"owner\s*[:=]\s*([^;,)\]]+)", body, re.I)
                fm = re.search(r"\b(non-?blocking|blocking)\b", body, re.I)
                _check_question(rep, path, n, om.group(1).strip() if om else "",
                                fm.group(1).lower().replace("-", "") if fm else "")


def _check_question(rep, path, line, owner, flag):
    nonblocking = flag in ("no", "n", "false", "nonblocking", "non-blocking")
    blocking = flag in ("yes", "y", "true", "blocking")
    if not owner:
        rep.finding("REQ-R5", "error", path, line, "REQ-R5: open question has no owner")
    if not (nonblocking or blocking):
        rep.finding("REQ-R5", "error", path, line,
                    "REQ-R5: open question needs a blocking or non-blocking flag")
    elif blocking:
        rep.finding("REQ-R5", "error", path, line,
                    "REQ-R5: blocking open question fails the gate; resolve it or mark non-blocking with a reason")
    else:
        rep.ok()


def main():
    p = parser("Lint a PRD against policies/requirements-policy.md", project=True)
    p.add_argument("--prd", help="PRD file (default <docs>/PRD.md)")
    a = p.parse_args()
    root = pathlib.Path(a.root)
    path = pathlib.Path(a.prd) if a.prd else pathlib.Path(a.docs) / "PRD.md"
    rep = Report("prd_lint")
    shown = rel(path.resolve() if path.is_absolute() else path, root.resolve()) if path.exists() else str(path)
    if not path.is_file():
        rep.finding("E", "error", shown, 0, "PRD file not found")
    else:
        lint_prd(path.read_text(encoding="utf-8"), shown, rep)
    sys.exit(rep.finish(a.json))


if __name__ == "__main__":
    main()
