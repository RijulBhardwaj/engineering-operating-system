import pytest

from conftest import run, script
from spec_helpers import GOOD, lint, fails

T = "nfr_lint"
ROW1 = "| NFR-1 | Performance efficiency | p95 <= 50 ms for a list of 10,000 values | pytest benchmark | TC-3 |"


def test_good_passes_with_slo():
    p = run([script("validate/nfr_lint.py"), "--root", GOOD, "--docs", GOOD])
    assert p.returncode == 0, p.out
    assert "5 item" in p.out or "PASS" in p.out


@pytest.mark.parametrize("old,new,ident,frag", [
    (ROW1, "| NFR-1 | Performance efficiency | responds quickly | pytest benchmark | TC-3 |", "NFR-R1", "number with a unit"),
    (ROW1, "| NFR-1 | Performance efficiency | 50 ms for a list of 10,000 values | pytest benchmark | TC-3 |", "NFR-R3", "percentile"),
    (ROW1, "| NFR-1 | Performance efficiency | average 50 ms for 10,000 values | pytest benchmark | TC-3 |", "NFR-R3", "average"),
    (ROW1, "| NFR-1 | Performance efficiency | p95 <= 50 ms | | TC-3 |", "NFR-R1", "measurement"),
    (ROW1, "| NFR-1 | Performance efficiency | p95 <= 50 ms | pytest benchmark | |", "NFR-R1", "verification"),
    (ROW1, "| NFR-1 | | p95 <= 50 ms | pytest benchmark | TC-3 |", "NFR-R1", "characteristic"),
    ("| NFR-2 |", "| NFR-1 |", "NFR-R1", "duplicate"),
    ("| - | Security | N/A: pure function with no I/O or credentials | n/a | n/a |", "| - | Security | N/A | n/a | n/a |", "NFR-R2", "without a reason"),
    ("| - | Security | N/A: pure function with no I/O or credentials | n/a | n/a |\n", "", "NFR-R2", "security"),
    ("Line coverage >= 90 %", "Line coverage is robust", "NFR-R1", "number with a unit"),
])
def test_prd_rules_fire(tmp_path, old, new, ident, frag):
    fails(lint(T, tmp_path, **{"PRD.md": (old, new)}), ident, frag)


def test_no_nfr_table(tmp_path):
    t = (GOOD / "PRD.md").read_text()
    s = t.index("| ID | Characteristic")
    e = t.index("## Constraints")
    fails(lint(T, tmp_path, **{"PRD.md": (t[s:e], "")}), "NFR-R1", "no NFR table")


def test_accessibility_required_when_ui(tmp_path):
    d = tmp_path / "docs"
    from spec_helpers import project
    project(tmp_path)
    (tmp_path / "project.yaml").write_text("ui: web\n")
    p = run([script("validate/nfr_lint.py"), "--root", tmp_path, "--docs", d])
    fails(p, "NFR-R2", "accessibility")


SLI = "| Correct result | Caller gets the right median | unit and property tests in CI | good runs / total runs | 99.9 % | 28 days rolling | Guess; no history yet |"


@pytest.mark.parametrize("old,new,frag", [
    (SLI, SLI + "\n" + "\n".join([SLI] * 5), "at most 5"),
    ("99.9 %", "100 %", "below 100"),
    ("good runs / total runs", "run count", "ratio"),
    ("| 28 days rolling |", "| |", "window"),
    ("| Guess; no history yet |", "| |", "rationale"),
    ("Owner: maintainer", "Owner:", "Owner"),
    ("Approvers: approver", "", "Approvers"),
    ("Actions: when", "Plan: when", "actions"),
    ("Dependency misses:", "Other:", "dependency"),
])
def test_slo_rules_fire(tmp_path, old, new, frag):
    p = lint(T, tmp_path, **{"slo.md": (old, new)})
    assert p.returncode == 1 and frag.lower() in p.out.lower(), p.out
    assert "NFR-R5" in p.out or "NFR-R6" in p.out
