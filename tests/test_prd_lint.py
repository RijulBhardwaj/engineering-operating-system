import pytest

from conftest import run, script, REPO
from spec_helpers import GOOD, lint, fails, json_result

T = "prd_lint"
REQ1 = "- REQ-1: When a caller passes a non-empty list of numbers, the stats module shall return the median value."


def test_good_passes():
    p = run([script("validate/prd_lint.py"), "--root", GOOD, "--prd", GOOD / "PRD.md"])
    assert p.returncode == 0, p.out


def test_json_output_schema_shape(tmp_path):
    p = lint(T, tmp_path, "--json")
    r = json_result(p)
    assert r["tool"] == "prd_lint" and r["status"] == "passed" and p.returncode == 0


def test_missing_file_fails(tmp_path):
    p = run([script("validate/prd_lint.py"), "--root", tmp_path])
    assert p.returncode == 1 and "not found" in p.out


@pytest.mark.parametrize("old,new,ident,frag", [
    ("## Target users", "## Audience", "PRD-HEADING", "target users"),
    ("Python standard library only.", "TBD", "PRD-PLACEHOLDER", "TBD"),
    (REQ1, REQ1 + "\n- REQ-1: The stats module shall do more.", "REQ-R1", "duplicate"),
    ("- REQ-2:", "- REQ-4:", "REQ-R1", "not contiguous"),
    ("the stats module shall return", "the stats module returns", "REQ-R1", "'shall'"),
    ("shall return the median value.", "shall return the median value. It also shall log.", "REQ-R1", "one sentence"),
    ("shall return the median value", "shall return a fast median", "REQ-R3", "'fast'"),
    ("### Non-goals\n- Weighted medians.", "### Non-goals\nNone", "REQ-R4", "non-goal"),
    ("- 100 % of analyst scripts in the sample set use median() instead of a spreadsheet within 30 days.",
     "- Analysts are happier.", "REQ-R4", "numeric target"),
    ("| Inputs fit in memory | maintainer | confirmed |", "| Inputs fit in memory | | confirmed |", "REQ-R4", "owner"),
    ("| Should median() accept generators? | maintainer | no |",
     "| Should median() accept generators? | maintainer | yes |", "REQ-R5", "blocking"),
    ("| Should median() accept generators? | maintainer | no |",
     "| Should median() accept generators? | | no |", "REQ-R5", "no owner"),
])
def test_each_rule_fires(tmp_path, old, new, ident, frag):
    p = lint(T, tmp_path, **{"PRD.md": (old, new)})
    fails(p, ident, frag)


def test_ears_deviation_is_warning_only(tmp_path):
    p = lint(T, tmp_path, **{"PRD.md": (
        "When a caller passes a non-empty list of numbers, the stats module shall return the median value.",
        "Return the median value, the module shall.")})
    assert p.returncode == 0 and "WARN" in p.out and "REQ-R2" in p.out


def test_vague_term_with_number_is_allowed(tmp_path):
    p = lint(T, tmp_path, **{"PRD.md": ("shall return the median value", "shall return a fast median within 50 ms")})
    assert p.returncode == 0, p.out


def test_table_form_requirements(tmp_path):
    new = "| ID | Requirement |\n|---|---|\n| REQ-1 | The module shall return the median. |\n| REQ-2 | The module shall raise a ValueError on empty input. |"
    old = "\n".join(l for l in (GOOD / "PRD.md").read_text().split("\n") if l.startswith("- REQ-"))
    p = lint(T, tmp_path, **{"PRD.md": (old, new)})
    assert p.returncode == 0, p.out


def test_unfilled_template_fails():
    p = run([script("validate/prd_lint.py"), "--root", REPO, "--prd", REPO / "templates" / "PRD" / "prd-template.md"])
    assert p.returncode == 1
