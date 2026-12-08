import json

import pytest

from conftest import run, script
from spec_helpers import GOOD, lint, fails, project

T = "trace"


def args(d, tasks=True):
    a = [script("validate/trace.py"), "--root", d.parent, "--docs", d]
    return a + (["--tasks", d / "features.json"] if tasks else [])


def test_good_passes_with_tasks():
    p = run([script("validate/trace.py"), "--root", GOOD, "--docs", GOOD, "--tasks", GOOD / "features.json"])
    assert p.returncode == 0, p.out


def test_req_missing_from_design(tmp_path):
    p = lint(T, tmp_path, **{"design.md": [
        ("Rejects empty lists (REQ-2, NFR-2).", "Rejects empty lists (NFR-2)."),
        ("PRD: REQ-1, REQ-2, NFR-1", "PRD: REQ-1, NFR-1")]})
    fails(p, "TRACE-DESIGN", "REQ-2")


def test_req_missing_from_test_plan(tmp_path):
    p = lint(T, tmp_path, **{"test-plan.md": ("| TC-2 | REQ-2 |", "| TC-2 | REQ-1 |")})
    fails(p, "TRACE-TEST", "REQ-2")


def test_nfr_missing_from_test_plan(tmp_path):
    p = lint(T, tmp_path, **{"test-plan.md": ("| TC-3 | NFR-1 |", "| TC-3 | REQ-1 |")})
    fails(p, "TRACE-TEST", "NFR-1")
    assert "NFR-R4" in p.out


def test_orphan_in_design_reverse_direction(tmp_path):
    p = lint(T, tmp_path, **{"design.md": ("REQ-1, REQ-2, NFR-1", "REQ-1, REQ-2, REQ-9, NFR-1")})
    fails(p, "TRACE-UNKNOWN", "REQ-9")


def test_test_row_without_req(tmp_path):
    p = lint(T, tmp_path, **{"test-plan.md": ("| TC-1 | REQ-1 | unit | median of [1, 3, 2] |", "| TC-1 | | unit | median of [1, 3, 2] |")})
    fails(p, "TRACE-TEST-ORPHAN", "TC-1")


def test_req_deleted_from_prd(tmp_path):
    p = lint(T, tmp_path, **{"PRD.md": ("- REQ-2: If the list is empty, then the stats module shall raise a ValueError.\n", "")})
    fails(p, "TRACE-UNKNOWN", "REQ-2")


def test_task_coverage(tmp_path):
    d = project(tmp_path)
    f = d / "features.json"
    data = json.loads(f.read_text())
    data["tasks"][1]["reqs"] = ["NFR-2", "REQ-7"]
    f.write_text(json.dumps(data))
    p = run(args(d))
    fails(p, "TRACE-TASK", "REQ-2")
    assert "REQ-7" in p.out


def test_tasks_not_checked_without_flag(tmp_path):
    d = project(tmp_path)
    (d / "features.json").write_text("{}")
    assert run(args(d, tasks=False)).returncode == 0


def test_missing_input(tmp_path):
    p = run([script("validate/trace.py"), "--root", tmp_path])
    assert p.returncode == 1 and "not found" in p.out
