import json

from conftest import REPO, run, script, write

ALL = script("validate/all.sh")


def layers(p):
    return {x["layer"]: x["status"] for x in json.loads(p.stdout)["layers"]}


def test_real_repo_has_new_layers():
    p = run([ALL, "--json"])
    assert p.returncode == 0, p.out
    st = layers(p)
    for l in ("agents-lint", "policies-lint", "permissions-lint", "rulesets"):
        assert st[l] == "PASS", l
    assert "project-docs" in st


def test_skip_flag(root):
    p = run([ALL, "--json", "--skip", "counts,links", "--skip", "shell"])
    st = layers(p)
    assert not {"counts", "links", "shell"} & set(st) and "schemas" in st


def test_skip_unknown_layer_exits_2():
    p = run([ALL, "--skip", "bogus"])
    assert p.returncode == 2 and "bogus" in p.out


def test_absent_inputs_skip_not_fail(root):
    run([script("validate/counts.py"), "--root", root])
    p = run([ALL, "--root", root, "--json"])
    st = layers(p)
    assert st["agents-lint"] == st["policies-lint"] == st["rulesets"] == st["project-docs"] == "SKIP"
    assert p.returncode == 0, p.out


def test_new_layer_failure_fails_all(root):
    write(root / "policies" / "x.md", "# P\n\n## Scope\nx\n\n## Rules\n\nnone\n")
    run([script("validate/counts.py"), "--root", root])
    p = run([ALL, "--root", root, "--json"])
    assert p.returncode == 1 and layers(p)["policies-lint"] == "FAIL"


def test_project_docs_runs_tasks_lint(root):
    d = root / "docs" / "eos"
    write(d / "features.json", json.dumps({"schema_version": 1, "tasks": [
        {"id": "T1", "reqs": ["REQ-1"], "files": ["a"], "acceptance_cmd": "x", "depends_on": ["T1"],
         "max_iterations": 1, "passes": False}]}))
    run([script("validate/counts.py"), "--root", root])
    p = run([ALL, "--root", root, "--json"])
    assert layers(p)["project-docs"] == "FAIL" and p.returncode == 1


def _spec_root(root):
    import shutil
    shutil.copytree(REPO / "tests" / "fixtures" / "spec" / "good", root / "docs" / "eos")
    run([script("validate/counts.py"), "--root", root])


def test_project_docs_passes_on_good_spec(root):
    _spec_root(root)
    p = run([ALL, "--root", root, "--json"])
    assert layers(p)["project-docs"] == "PASS", p.out
    out = next(x for x in json.loads(p.stdout)["layers"] if x["layer"] == "project-docs")["output"]
    for n in ("prd_lint", "tasks_lint", "design_lint", "nfr_lint", "threat_lint", "adr_lint", "trace"):
        assert f"-- {n}.py" in out, n


def test_project_docs_fails_when_spec_mutated(root):
    _spec_root(root)
    prd = root / "docs" / "eos" / "PRD.md"
    import re
    # drop every requirement ID so the PRD and the trace both break
    prd.write_text(re.sub(r"REQ-\d+", "REQ-X", prd.read_text()))
    p = run([ALL, "--root", root, "--json"])
    assert layers(p)["project-docs"] == "FAIL" and p.returncode == 1, p.out


def test_project_docs_fails_on_bad_threat_model(root):
    _spec_root(root)
    (root / "docs" / "eos" / "threat-model.md").write_text("# Threat model\n\nnothing\n")
    p = run([ALL, "--root", root, "--json"])
    assert layers(p)["project-docs"] == "FAIL", p.out
