#!/usr/bin/env python3
"""Lint the NFR table of a PRD and, when present, an SLO document.
Rules: policies/nfr-slo-policy.md NFR-R1, R2, R3, R5, R6; R-A stage D gate checks.

PRD (`--file`, default <docs>/PRD.md): a table whose rows start with NFR-n or whose header has a
Characteristic column. Columns found by keyword: characteristic, target, method/measurement,
verification/test/alert. A row whose Target starts with "N/A" needs a reason and skips numeric checks.
SLO (`--slo`, default <docs>/slo.md when that file exists): a table whose header has an SLI column
(target, window, rationale and a good / total column) and an "Error budget" section with Owner,
Authors, Reviewers, Approvers lines, actions, and a dependency note.
Accessibility or usability coverage is required only when project.yaml has `ui:` other than none.
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, parser, rel  # noqa: E402
import _md  # noqa: E402
from prd_lint import section_range, lines_of, strip_inline_code  # noqa: E402

_NFR_ID = re.compile(r"^\**(NFR-\d+)\**$")
_UNIT = re.compile(r"\d[\d,]*(?:\.\d+)?\s*(?:%|[A-Za-z]+)")
_TIME = re.compile(r"(?<![/\w])\d[\d,]*(?:\.\d+)?\s*(?:ms|s|sec|secs|seconds?|milliseconds?)\b", re.I)
_PCT = re.compile(r"\bp\d{2}(?:\.\d+)?\b|percentile|\b\d{2}(?:\.\d+)?th\b", re.I)
_AVG = re.compile(r"\b(average|avg|mean)\b", re.I)
CATEGORIES = [
    ("performance", r"performance|latency|throughput"),
    ("reliability or availability", r"reliab|availab"),
    ("security", r"secur"),
    ("maintainability", r"maintain"),
]


def _col(hdr, *keys):
    for i, h in enumerate(hdr):
        if any(k in h for k in keys):
            return i
    return None


def nfr_rows(text):
    """[{id, cells, hdr, line, na}] for rows of the NFR table(s); id may be '' for N/A rows."""
    out = []
    for t in _md.tables(text):
        hdr = [h.lower() for h in t["header"]]
        is_nfr = any("characteristic" in h for h in hdr) or \
            any(r and _NFR_ID.match(r[0]) for r in t["rows"])
        if not is_nfr:
            continue
        ti = _col(hdr, "target")
        for k, row in enumerate(t["rows"]):
            m = _NFR_ID.match(row[0]) if row else None
            target = row[ti].strip() if ti is not None and ti < len(row) else ""
            out.append({"id": m.group(1) if m else "", "cells": row, "hdr": hdr,
                        "line": t["line"] + 2 + k, "na": bool(re.match(r"(?i)^n/?a\b", target))})
    return out


def lint_prd_nfr(text, path, rep, root):
    rows = nfr_rows(text)
    if not rows:
        rep.finding("NFR-R1", "error", path, 0, "NFR-R1: no NFR table (columns ID, Characteristic, Target, "
                                                  "Measurement method, Verification)")
        return
    seen = {}
    covered = " ".join(" ".join(r["cells"]).lower() for r in rows)
    for r in rows:
        hdr, c, ln = r["hdr"], r["cells"], r["line"]

        def get(*keys):
            i = _col(hdr, *keys)
            return c[i].strip() if i is not None and i < len(c) else ""
        label = r["id"] or "row"
        if r["id"]:
            if r["id"] in seen:
                rep.finding("NFR-R1", "error", path, ln, f"NFR-R1: duplicate {r['id']}")
            seen[r["id"]] = ln
        target = get("target")
        if r["na"]:
            if len(re.sub(r"(?i)^n/?a\b[\s:.\-–—]*", "", target)) < 3:
                rep.finding("NFR-R2", "error", path, ln, f"NFR-R2: {label} is N/A without a reason")
            else:
                rep.ok()
            continue
        if not r["id"]:
            rep.finding("NFR-R1", "error", path, ln, "NFR-R1: row has no NFR-<n> id")
        if not get("characteristic"):
            rep.finding("NFR-R1", "error", path, ln, f"NFR-R1: {label} has no ISO/IEC 25010 characteristic")
        if not _UNIT.search(target):
            rep.finding("NFR-R1", "error", path, ln, f"NFR-R1: {label} target has no number with a unit")
        if _TIME.search(target) and not _PCT.search(target):
            rep.finding("NFR-R3", "error", path, ln,
                        f"NFR-R3: {label} latency target needs a percentile (for example p95)")
        if _AVG.search(target):
            rep.finding("NFR-R3", "error", path, ln,
                        f"NFR-R3: {label} uses an average; use a percentile")
        if not get("method", "measurement"):
            rep.finding("NFR-R1", "error", path, ln, f"NFR-R1: {label} has no measurement method")
        if not get("verification", "test", "alert", "owner"):
            rep.finding("NFR-R1", "error", path, ln, f"NFR-R1: {label} has no verification test or alert")
        for term, _ in _md.vague_terms(strip_inline_code(" ".join(c))):
            if not re.search(r"\d", target):
                rep.finding("NFR-R3", "error", path, ln,
                            f"NFR-R3: {label} uses unquantified term '{term}'")
        rep.ok()
    need = list(CATEGORIES)
    if _ui(root):
        need.append(("accessibility or usability", r"accessib|usab"))
    for name, pat in need:
        if not re.search(pat, covered):
            rep.finding("NFR-R2", "error", path, 0,
                        f"NFR-R2: category '{name}' is neither addressed nor marked N/A with a reason")


def _ui(root):
    import yaml
    for cand in (pathlib.Path(root) / "docs" / "eos" / "project.yaml", pathlib.Path(root) / "project.yaml"):
        if cand.is_file():
            try:
                d = yaml.safe_load(cand.read_text(encoding="utf-8")) or {}
            except yaml.YAMLError:
                return False
            return str(d.get("ui", "none")).lower() not in ("none", "false", "")
    return False


def lint_slo(text, path, rep):
    tabs = [t for t in _md.tables(text) if any(h.lower().startswith("sli") for h in t["header"])]
    if not tabs:
        rep.finding("NFR-R5", "error", path, 0, "NFR-R5: no SLI table (header column 'SLI')")
    for t in tabs:
        hdr = [h.lower() for h in t["header"]]
        if len(t["rows"]) > 5:
            rep.finding("NFR-R5", "error", path, t["line"],
                        f"NFR-R5: {len(t['rows'])} SLIs, at most 5 allowed")
        gi, ti = _col(hdr, "good"), _col(hdr, "target")
        wi, ri = _col(hdr, "window"), _col(hdr, "rationale")
        for k, row in enumerate(t["rows"]):
            ln = t["line"] + 2 + k

            def cell(i):
                return row[i].strip() if i is not None and i < len(row) else ""
            if not (re.search(r"good", cell(gi), re.I) and "/" in cell(gi) and re.search(r"total", cell(gi), re.I)):
                rep.finding("NFR-R5", "error", path, ln, "NFR-R5: SLI is not in good / total ratio form")
            m = re.search(r"(\d+(?:\.\d+)?)\s*%", cell(ti))
            if not m:
                rep.finding("NFR-R5", "error", path, ln, "NFR-R5: SLI target is missing or not a percentage")
            elif float(m.group(1)) >= 100:
                rep.finding("NFR-R5", "error", path, ln, "NFR-R5: SLI target must be below 100 percent")
            if not cell(wi):
                rep.finding("NFR-R5", "error", path, ln, "NFR-R5: SLI has no window")
            if not cell(ri):
                rep.finding("NFR-R5", "error", path, ln, "NFR-R5: SLI has no written rationale")
            rep.ok()
    sec = section_range(text, lambda t: "error budget" in t)
    if not sec:
        rep.finding("NFR-R6", "error", path, 0, "NFR-R6: no error budget policy section")
        return
    body = "\n".join(lines_of(text)[sec[1] - 1:sec[2]])
    for label in ("Owner", "Authors", "Reviewers", "Approvers"):
        if not re.search(rf"(?im)^\W*{label}\W*:\**[ \t]*[^\s_<]", body):
            rep.finding("NFR-R6", "error", path, sec[0].line, f"NFR-R6: error budget policy has no '{label}:' value")
    if not re.search(r"(?i)\bactions?\b", body):
        rep.finding("NFR-R6", "error", path, sec[0].line, "NFR-R6: error budget policy lists no actions")
    if not re.search(r"(?i)dependenc", body):
        rep.finding("NFR-R6", "error", path, sec[0].line,
                    "NFR-R6: error budget policy does not say how dependency-caused misses are handled")


def main():
    p = parser("Lint NFR table and SLO document (policies/nfr-slo-policy.md)", project=True)
    p.add_argument("--file", help="PRD with the NFR table (default <docs>/PRD.md)")
    p.add_argument("--slo", help="SLO document (default <docs>/slo.md when it exists)")
    a = p.parse_args()
    root = pathlib.Path(a.root)
    docs = pathlib.Path(a.docs)
    rep = Report("nfr_lint")
    prd = pathlib.Path(a.file) if a.file else docs / "PRD.md"
    slo = pathlib.Path(a.slo) if a.slo else docs / "slo.md"

    def shown(p_):
        return rel(p_.resolve(), root.resolve()) if p_.exists() else str(p_)
    if not prd.is_file():
        rep.finding("E", "error", shown(prd), 0, "PRD file not found")
    else:
        lint_prd_nfr(prd.read_text(encoding="utf-8"), shown(prd), rep, root)
    if slo.is_file():
        lint_slo(slo.read_text(encoding="utf-8"), shown(slo), rep)
    elif a.slo:
        rep.finding("E", "error", shown(slo), 0, "SLO file not found")
    sys.exit(rep.finish(a.json))


if __name__ == "__main__":
    main()
