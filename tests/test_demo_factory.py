"""Static checks on the committed worked example examples/factory-demo (G-071): recorded inputs are consistent
with the repo, labelled as stand-ins, and the post-ship `project/` tree passes the lints. The replay itself is
tests/test_e2e_factory.py."""
import hashlib
import json
import re
import shutil

from conftest import PY, REPO, SAMPLE, run, script

DEMO = REPO / "examples" / "factory-demo"
REC = DEMO / "recorded"
PROJ = DEMO / "project"


def test_expected_files_exist_and_cover_twelve_stages():
    exp = json.loads((DEMO / "expected" / "walk-result.expected.json").read_text())
    assert [s["stage"] for s in exp["stages"]] == list(range(1, 13)) and exp["passed"] is True
    assert (DEMO / "expected" / "README.md").is_file() and (DEMO / "request.md").is_file()


def test_readme_labels_stand_ins_and_says_no_model_ran():
    t = (DEMO / "README.md").read_text()
    assert "NO MODEL WAS RUN" in t and "Hand-authored stand-ins" in t and "recorded/replies" in t
    assert "!" not in t


def test_every_walk_source_file_exists():
    walk = json.loads((DEMO / "walk.json").read_text())
    for step in walk["steps"]:
        for src, _dst in step.get("copy", []):
            assert (DEMO / src).exists(), src
        for f in (step.get("reply") or {}).values():
            assert (DEMO / f).is_file(), f
    assert {s["stage"] for s in walk["steps"]} == set(range(1, 13))


def test_recorded_fix_is_the_sample_app_patch_applied(tmp_path):
    work = tmp_path / "app"
    shutil.copytree(SAMPLE, work, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    assert run(["patch", "-p1", "-d", work, "-i", REC / "patches" / "fix.patch"]).returncode == 0
    assert (work / "sample_app" / "stats.py").read_text() == (REC / "patched" / "sample_app" / "stats.py").read_text()
    assert (REC / "patches" / "fix.patch").read_text() == (SAMPLE / "expected" / "fix.patch").read_text()
    # the recorded tests keep every original test and add new ones
    old = (SAMPLE / "tests" / "test_stats.py").read_text()
    assert (REC / "patched" / "tests" / "test_stats.py").read_text().startswith(old)


def test_recorded_rubrics_equal_their_repo_sources():
    for name, src in (("requirements-policy.md", "policies/requirements-policy.md"),
                      ("design-review-policy.md", "policies/design-review-policy.md"),
                      ("goldfish-code-rubric.md", "templates/governance/goldfish-code-rubric.md")):
        assert (REC / "rubrics" / name).read_text() == (REPO / src).read_text(), name


def test_every_reply_has_a_matching_chained_audit_event():
    lines = [json.loads(ln) for ln in (REC / "audit" / "subagent-stops.jsonl").read_text().splitlines()]
    hashes = {ev["reply_sha256"] for ev in lines}
    for f in (REC / "replies").glob("*.txt"):
        assert hashlib.sha256(f.read_bytes()).hexdigest() in hashes, f.name
    assert len(lines) == len(list((REC / "replies").glob("*.txt"))) == 4
    ok = run([PY, script("hooks/audit_event.py"), "--verify", REC / "audit" / "subagent-stops.jsonl"])
    assert ok.returncode == 0, ok.out


def test_replies_parse_as_verdict_json():
    for f in (REC / "replies").glob("*.txt"):
        t = f.read_text()
        obj = json.loads(t[t.index("{"):])
        assert obj["verdict"] == "APPROVED" and obj["findings"]
        assert "no model was run" in t


def test_recorded_outputs_come_from_a_passing_walk():
    out = REC / "outputs"
    res = json.loads((out / "walk-result.json").read_text())
    assert res["passed"] is True and len(res["stages"]) == 12
    st = json.loads((out / "run-state.json").read_text())
    assert st["stage"] == 12 and st["stage_status"] == "passed"
    assert json.loads((out / "gate-report.json").read_text())["overall"] == "passed"
    assert [json.loads(ln)["scope"] for ln in (out / "approvals.jsonl").read_text().splitlines()] == ["adr:1", "ship"]
    assert len(list((out / "verdicts").glob("*.json"))) == 4
    tr = (out / "walk-transcript.txt").read_text()
    assert "walk passed at stage 12" in tr and "PASS ship-check" in tr and "<workdir>" in tr
    assert (DEMO / "expected" / "ship-check.expected.txt").read_text().strip() in (out / "ship-check.txt").read_text()


def test_project_tree_lints_pass():
    for lint, extra in (("validate/prd_lint.py", []), ("validate/design_lint.py", []), ("validate/nfr_lint.py", []),
                        ("validate/threat_lint.py", []), ("validate/adr_lint.py", []),
                        ("validate/tasks_lint.py", []),
                        ("validate/trace.py", ["--tasks", PROJ / "docs/eos/features.json"])):
        p = run([PY, script(lint), "--root", PROJ, *extra])
        assert p.returncode == 0, f"{lint}: {p.out}"
    for art, req in (("PRD.md", "goldfish"), ("design.md", "goldfish,elephant"), ("review-findings.md", "goldfish")):
        p = run([PY, script("gate/verdict.py"), "check", "--root", PROJ, "--artifact", f"docs/eos/{art}", "--require", req])
        assert p.returncode == 0, f"verdict {art}: {p.out}"


def test_project_tests_pass_and_state_is_shipped(tmp_path):
    work = tmp_path / "p"
    shutil.copytree(PROJ, work)
    assert run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=work).returncode == 0
    st = json.loads((PROJ / "docs/eos/run-state.json").read_text())
    assert st["stage_status"] == "passed" and st["stage"] == 12
    assert re.search(r"no incident", (PROJ / "docs/eos/ship-report.md").read_text())
    assert (PROJ / "observability" / "audit").is_dir()
