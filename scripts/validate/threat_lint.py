#!/usr/bin/env python3
"""Lint a threat model (default <docs>/threat-model.md or --file F).
Rules: R-A stage C gate check 5, policies/design-review-policy.md DREV-R7 (review is mandatory for
risky designs; this lint is its mechanical part).

Finding ids: THREAT-STRIDE (a STRIDE category missing, empty, left as ___, or N/A without a reason),
THREAT-TABLE (no threats table or an unfilled row), THREAT-STATUS (row without a valid status or a
mitigation), THREAT-ACCEPTED (accepted risk without a reason).
Format: STRIDE lines `- Spoofing: text` (or table rows Category | text); a threats table with
Threat, Mitigation, Status columns and an optional Reason column. A reason is the Reason cell or a
`Reason:` phrase in the Mitigation cell. Status values: Done, Planned, Open, Mitigated, Accepted,
Accepted risk.
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, parser, rel  # noqa: E402
import _md  # noqa: E402

STRIDE = ["Spoofing", "Tampering", "Repudiation", "Information disclosure", "Denial of service",
          "Elevation of privilege"]
STATUSES = {"done", "planned", "open", "mitigated", "accepted", "accepted risk"}


def _empty(s):
    return not s.strip() or re.fullmatch(r"[_\s.\-]*|(?i:tbd|todo)", s.strip()) is not None


def lint_threat(text, path, rep):
    found = {}
    lines = text.replace("\r\n", "\n").split("\n")
    tabs = _md.tables(text)
    tline = set()
    for t in tabs:
        tline.update(range(t["line"], t["line"] + 2 + len(t["rows"])))
    for n, line in enumerate(lines, 1):
        if n in tline:
            continue
        for cat in STRIDE:
            m = re.match(rf"(?i)^\s*(?:[-*+]\s+)?\**{cat}\**\s*[:\-]\s*(.*)$", line)
            if m:
                found.setdefault(cat, (n, m.group(1)))
    for t in tabs:
        for k, row in enumerate(t["rows"]):
            for cat in STRIDE:
                if row and row[0].strip("* ").lower() == cat.lower() and len(row) > 1:
                    found.setdefault(cat, (t["line"] + 2 + k, " ".join(row[1:])))
    for cat in STRIDE:
        if cat not in found:
            rep.finding("THREAT-STRIDE", "error", path, 0, f"STRIDE line '{cat}' is missing")
            continue
        n, txt = found[cat]
        if _empty(txt):
            rep.finding("THREAT-STRIDE", "error", path, n, f"'{cat}' is empty; describe the threat or write N/A with a reason")
        elif re.match(r"(?i)^n/?a\b", txt.strip()) and \
                len(re.sub(r"(?i)^n/?a\b[\s:.\-–—,]*", "", txt.strip())) < 3:
            rep.finding("THREAT-STRIDE", "error", path, n, f"'{cat}' is N/A without a reason")
        else:
            rep.ok()
    ttabs = [t for t in tabs if any("threat" in h.lower() for h in t["header"])
             and any("mitigation" in h.lower() for h in t["header"])
             and any("status" in h.lower() for h in t["header"])]
    if not ttabs or not any(t["rows"] for t in ttabs):
        rep.finding("THREAT-TABLE", "error", path, 0, "no threats table with Threat, Mitigation, Status and at least one row")
    for t in ttabs:
        hdr = [h.lower() for h in t["header"]]
        ti = next(i for i, h in enumerate(hdr) if "threat" in h)
        mi = next(i for i, h in enumerate(hdr) if "mitigation" in h)
        si = next(i for i, h in enumerate(hdr) if "status" in h)
        ri = next((i for i, h in enumerate(hdr) if re.search(r"reason|rationale|justification", h)), None)
        for k, row in enumerate(t["rows"]):
            ln = t["line"] + 2 + k

            def c(i):
                return row[i].strip() if i is not None and i < len(row) else ""
            if _empty(c(ti)) or re.search(r"_{3,}", " ".join(row)):
                rep.finding("THREAT-TABLE", "error", path, ln, "threat row is empty or unfilled")
                continue
            status = c(si).lower()
            if status not in STATUSES:
                rep.finding("THREAT-STATUS", "error", path, ln,
                            f"status '{c(si)}' is not one of Done, Planned, Open, Mitigated, Accepted risk")
                continue
            accepted = status.startswith("accepted")
            if accepted:
                reason = c(ri) or (re.search(r"(?i)reason\s*:\s*(\S.*)", c(mi)) or [None, ""])[1]
                if not reason.strip():
                    rep.finding("THREAT-ACCEPTED", "error", path, ln, "accepted risk has no reason")
                    continue
            elif _empty(c(mi)) or c(mi).lower() in ("none", "n/a"):
                rep.finding("THREAT-STATUS", "error", path, ln, "threat has no mitigation")
                continue
            rep.ok()


def main():
    p = parser("Lint a STRIDE threat model", project=True)
    p.add_argument("--file", help="default <docs>/threat-model.md")
    a = p.parse_args()
    root = pathlib.Path(a.root)
    f = pathlib.Path(a.file) if a.file else pathlib.Path(a.docs) / "threat-model.md"
    rep = Report("threat_lint")
    if not f.is_file():
        rep.finding("E", "error", str(f), 0, "threat model file not found")
    else:
        lint_threat(f.read_text(encoding="utf-8"), rel(f.resolve(), root.resolve()), rep)
    sys.exit(rep.finish(a.json))


if __name__ == "__main__":
    main()
