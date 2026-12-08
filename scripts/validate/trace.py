#!/usr/bin/env python3
"""Trace REQ and NFR ids between PRD, design, test plan and (optionally) tasks.
Rules: policies/requirements-policy.md REQ-R1 (requirement to test trace), policies/nfr-slo-policy.md
NFR-R4 (every NFR reaches a test); R-A stage B gate check 1.

Defined ids: REQ-n definitions under Functional requirements and rows of the NFR table with an
NFR-n id and a target other than N/A. Checks (finding ids):
- TRACE-DESIGN / TRACE-TEST: a defined id absent from design.md / test-plan.md (NFR-R4 for NFR ids).
- TRACE-UNKNOWN: an id mentioned in design, test plan or tasks that the PRD does not define.
- TRACE-TEST-ORPHAN: a test-plan table row (header has ID and Scenario/Expected) citing no REQ or NFR.
- TRACE-TASK: with --tasks (features.json), a REQ with no task, or a task citing an unknown id.
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, parser, rel  # noqa: E402
import _md  # noqa: E402
from prd_lint import parse_requirements  # noqa: E402
from nfr_lint import nfr_rows  # noqa: E402

_ID = re.compile(r"\b(?:REQ|NFR)-\d+\b")


def ids_in(text):
    return set(_ID.findall(text))


def main():
    p = parser("Check REQ/NFR traceability PRD -> design -> test plan -> tasks", project=True)
    p.add_argument("--prd", help="default <docs>/PRD.md")
    p.add_argument("--design", help="default <docs>/design.md")
    p.add_argument("--test-plan", dest="test_plan", help="default <docs>/test-plan.md")
    p.add_argument("--tasks", help="features.json; checked only when given")
    a = p.parse_args()
    root, docs = pathlib.Path(a.root), pathlib.Path(a.docs)
    paths = {"prd": pathlib.Path(a.prd) if a.prd else docs / "PRD.md",
             "design": pathlib.Path(a.design) if a.design else docs / "design.md",
             "test": pathlib.Path(a.test_plan) if a.test_plan else docs / "test-plan.md"}
    if a.tasks:
        paths["tasks"] = pathlib.Path(a.tasks)
    rep = Report("trace")

    def shown(p_):
        return rel(p_.resolve(), root.resolve()) if p_.exists() else str(p_)
    missing = [k for k, v in paths.items() if not v.is_file()]
    for k in missing:
        rep.finding("E", "error", shown(paths[k]), 0, f"{k} file not found")
    if missing:
        sys.exit(rep.finish(a.json))
    prd = paths["prd"].read_text(encoding="utf-8")
    reqs = {r["id"] for r in parse_requirements(prd)}
    nfrs = {r["id"] for r in nfr_rows(prd) if r["id"] and not r["na"]}
    defined = reqs | nfrs
    sp = shown(paths["prd"])
    if not reqs:
        rep.finding("TRACE-PRD", "error", sp, 0, "no REQ definitions found in the PRD")
    texts = {k: paths[k].read_text(encoding="utf-8") for k in ("design", "test")}
    for key, label, fid in (("design", "design", "TRACE-DESIGN"), ("test", "test plan", "TRACE-TEST")):
        found = ids_in(texts[key])
        for i in sorted(defined - found, key=lambda x: (x[:3], int(x[4:]))):
            rule = "NFR-R4" if i.startswith("NFR") else "REQ-R1"
            rep.finding(fid, "error", shown(paths[key]), 0, f"{rule}: {i} is not referenced in the {label}")
        for i in sorted(found - defined, key=lambda x: (x[:3], int(x[4:]))):
            rep.finding("TRACE-UNKNOWN", "error", shown(paths[key]), 0,
                        f"{i} appears in the {label} but is not defined in the PRD")
        rep.ok(len(defined & found))
    for t in _md.tables(texts["test"]):
        hdr = [h.lower() for h in t["header"]]
        if hdr and hdr[0] == "id" and any(("scenario" in h or "expected" in h) for h in hdr):
            for k, row in enumerate(t["rows"]):
                if not ids_in(" ".join(row)):
                    rep.finding("TRACE-TEST-ORPHAN", "error", shown(paths["test"]), t["line"] + 2 + k,
                                f"REQ-R1: test {row[0] if row else '?'} references no REQ or NFR")
    if "tasks" in paths:
        st = shown(paths["tasks"])
        try:
            tasks = json.loads(paths["tasks"].read_text(encoding="utf-8")).get("tasks", [])
        except (ValueError, AttributeError) as e:
            rep.finding("E", "error", st, 0, f"cannot parse tasks file: {e}")
            tasks = []
        cited = set()
        for t in tasks:
            for i in t.get("reqs", []):
                cited.add(i)
                if i not in defined:
                    rep.finding("TRACE-TASK", "error", st, 0,
                                f"task {t.get('id', '?')} cites {i}, which the PRD does not define")
        for i in sorted(reqs - cited, key=lambda x: int(x[4:])):
            rep.finding("TRACE-TASK", "error", st, 0, f"REQ-R1: {i} is covered by no task")
    sys.exit(rep.finish(a.json))


if __name__ == "__main__":
    main()
