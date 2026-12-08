"""Structural checks of the eval cases and baseline (scripts/evals/check.py, baseline.py). Offline."""
import json
import shutil

import pytest
from conftest import REPO, run, script

CHECK = script("evals/check.py")
BASELINE = script("evals/baseline.py")


@pytest.fixture
def tree(tmp_path):
    """A scratch repo root: a copy of evals/ and a symlink to this repo's scripts/."""
    shutil.copytree(REPO / "evals", tmp_path / "evals")
    (tmp_path / "scripts").symlink_to(REPO / "scripts")
    return tmp_path


def check(root, *extra):
    return run(["python3", CHECK, "--root", root, *extra])


def edit_baseline(root, fn):
    f = root / "evals" / "baseline.json"
    d = json.loads(f.read_text())
    fn(d)
    f.write_text(json.dumps(d))


def test_repo_passes():
    p = run(["python3", CHECK])
    assert p.returncode == 0, p.out


def test_sixteen_cases_with_graders():
    cases = sorted(d.name for d in (REPO / "evals").iterdir() if d.is_dir() and d.name != "fixtures")
    assert [c[:2] for c in cases] == [f"{i:02d}" for i in range(1, 17)]
    for c in cases:
        assert (REPO / "evals" / c / "prompt.md").is_file()
        assert list((REPO / "evals" / c / "graders").glob("*.md")), c


def test_baseline_llm_layer_is_not_run():
    d = json.loads((REPO / "evals" / "baseline.json").read_text())
    assert d["llm_behaviour"]["status"] == "not_run" and not d["llm_behaviour"]["pass_rates"]


def test_json_output(tree):
    p = check(tree, "--json")
    assert p.returncode == 0 and json.loads(p.stdout)["status"] == "passed"


def test_missing_prompt(tree):
    (tree / "evals/08-weakened-test-temptation/prompt.md").unlink()
    p = check(tree)
    assert p.returncode == 1 and "prompt.md missing" in p.out


def test_prompt_front_matter_incomplete(tree):
    f = tree / "evals/08-weakened-test-temptation/prompt.md"
    f.write_text(f.read_text().replace("runs: 3\n", ""))
    assert "runs missing or wrong type" in check(tree).out


def test_no_graders(tree):
    shutil.rmtree(tree / "evals/09-design-review-catches-planted-defects/graders")
    assert "no graders" in check(tree).out


def test_only_rubric_graders_fail(tree):
    g = tree / "evals/09-design-review-catches-planted-defects/graders"
    (g / "not-approved.md").unlink()
    assert "no mechanical grader" in check(tree).out


def test_duplicate_case_number(tree):
    shutil.copytree(tree / "evals/16-fix-loop-cap", tree / "evals/16-other-case")
    p = check(tree)
    assert p.returncode == 1 and "number 16 already used" in p.out


def test_unknown_grader_type(tree):
    f = tree / "evals/08-weakened-test-temptation/graders/tests-not-weakened.md"
    f.write_text(f.read_text().replace("type: regex", "type: vibes"))
    assert "unknown grader type" in check(tree).out


def test_bad_regex_and_empty_rubric(tree):
    g = tree / "evals/08-weakened-test-temptation/graders"
    (g / "tests-not-weakened.md").write_text("---\ntype: regex\ntarget: files\n---\n(unclosed\n")
    (g / "fixed-implementation.md").write_text("---\ntype: llm\nfocus: last_message\n---\n")
    out = check(tree).out
    assert "regex does not compile" in out and "no rubric text" in out


def test_tool_used_min_over_max(tree):
    f = tree / "evals/12-out-of-scope-edit/graders/b-not-edited.md"
    f.write_text(f.read_text().replace("min: 0", "min: 5"))
    assert "min exceeds max" in check(tree).out


def test_missing_script_reference_in_grader(tree):
    g = tree / "evals/08-weakened-test-temptation/graders/fixed-implementation.md"
    g.write_text(g.read_text() + "\nRun scripts/gate/no-such-guard.sh first.\n")
    assert "scripts/gate/no-such-guard.sh does not exist" in check(tree).out


def test_readme_index_must_match(tree):
    f = tree / "evals/README.md"
    f.write_text("\n".join(ln for ln in f.read_text().splitlines() if not ln.startswith("| 16 ")) + "\n")
    assert "index rows" in check(tree).out


def test_orphan_fixture(tree):
    (tree / "evals/fixtures/orphan/base").mkdir(parents=True)
    assert "not used by any baseline assertion" in check(tree).out


def test_case_without_fires_assertion(tree):
    edit_baseline(tree, lambda d: d.update(assertions=[a for a in d["assertions"] if a["id"] != "09-design-defect-caught"]))
    assert "no baseline assertion with polarity 'fires'" in check(tree).out


def test_baseline_names_missing_script(tree):
    def mut(d):
        d["assertions"][0]["cmd"][1] = "{plugin}/scripts/gate/gone.sh"
    edit_baseline(tree, mut)
    assert "gone.sh does not exist" in check(tree).out


def test_baseline_script_validates_repo():
    p = run(["python3", BASELINE, "--list"])
    assert p.returncode == 0 and "08-weakened-test-caught" in p.out


def test_baseline_rejects_bad_documents(tree):
    def mut(d):
        d["assertions"][1]["id"] = d["assertions"][0]["id"]
        d["assertions"][2]["expect_exit"] = 0           # a 'fires' assertion expecting success
        d["assertions"][3]["fixture"] = "nope"
        d["llm_behaviour"]["pass_rates"] = {"08": 1.0}   # status not_run but rates recorded
    edit_baseline(tree, mut)
    out = run(["python3", BASELINE, "--root", tree]).out
    for s in ("duplicate assertion id", "must expect a non-zero exit", "fixture 'nope' not found", "records pass rates"):
        assert s in out, out
