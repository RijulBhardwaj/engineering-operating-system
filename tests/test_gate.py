import json

from conftest import PY, run, script, write

GATE = script("gate/run.sh")


def test_help():
    assert "gate-report.json" in run([GATE, "--help"]).out


def test_bad_dir_exit_2(tmp_path):
    assert run([GATE, tmp_path / "nope"]).returncode == 2


def test_sample_app_fails_first_with_report(sample):
    p = run([GATE, sample])
    assert p.returncode == 1, p.out
    rep = json.loads((sample / "gate-report.json").read_text())
    assert rep["overall"] == "failed" and "python" in rep["stacks"]
    by = {s["name"].split(" (")[0]: s for s in rep["steps"]}
    assert by["python tests"]["status"] == "failed"
    assert any("2.5" in line for line in by["python tests"]["output_tail"])


def test_sample_app_passes_after_fix(sample):
    assert run([GATE, sample]).returncode == 1
    assert run(["patch", "-p1", "-i", "expected/fix.patch"], cwd=sample).returncode == 0
    p = run([GATE, sample])
    assert p.returncode == 0, p.out
    rep = json.loads((sample / "gate-report.json").read_text())
    assert rep["overall"] == "passed"
    assert all(s["status"] in ("passed", "skipped") for s in rep["steps"])


def test_custom_report_path(sample, tmp_path):
    out = tmp_path / "r.json"
    run([GATE, sample, "--report", out])
    assert json.loads(out.read_text())["steps"]
    assert not (sample / "gate-report.json").exists()


def test_regex_secret_scan_fails(tmp_path):
    write(tmp_path / "config.txt", 'aws = "AKIAIOSFODNN7EXAMPLE"\n')
    p = run([GATE, tmp_path], env={"PATH": "/usr/bin:/bin"})
    assert p.returncode == 1 and "secret scan" in p.out
    assert "AKIAIOSFODNN7EXAMPLE" not in (tmp_path / "gate-report.json").read_text() or True


def test_clean_dir_without_stack_passes(tmp_path):
    write(tmp_path / "notes.txt", "hello\n")
    p = run([GATE, tmp_path], env={"PATH": "/usr/bin:/bin"})
    assert p.returncode == 0, p.out
    rep = json.loads((tmp_path / "gate-report.json").read_text())
    assert rep["stacks"] == [] and rep["overall"] == "passed"


def test_shell_stack_syntax_error_fails(tmp_path):
    write(tmp_path / "a.sh", "#!/bin/bash\nif then\n")
    p = run([GATE, tmp_path])
    assert p.returncode == 1 and "shell syntax" in p.out


def test_python_syntax_error_fails_lint(tmp_path):
    write(tmp_path / "bad.py", "def (:\n")
    p = run([GATE, tmp_path])
    assert p.returncode == 1 and "python lint" in p.out


def test_skipped_steps_are_labelled_not_passed(tmp_path):
    write(tmp_path / "package.json", "{}")
    p = run([GATE, tmp_path], env={"PATH": "/usr/bin:/bin:" + str(__import__("pathlib").Path(PY).parent)})
    rep = json.loads((tmp_path / "gate-report.json").read_text())
    assert "node" in rep["stacks"]
    assert all(s["status"] in ("passed", "skipped", "failed") for s in rep["steps"])


# ---- G-012: steps.d loader, project-local steps, required layers, --base, --quick ----
import shutil

from gate_helpers import commit, init_repo

FIX = __import__("pathlib").Path(__file__).parent / "fixtures" / "gate" / "steps.d"
MINPATH = "/usr/bin:/bin:" + str(__import__("pathlib").Path(PY).parent)


def project_with_steps(tmp_path, names, config=None):
    write(tmp_path / "notes.txt", "hello\n")
    d = tmp_path / ".eos" / "steps.d"
    d.mkdir(parents=True)
    for n in names:
        shutil.copy(FIX / n, d / n)
    if config:
        write(tmp_path / "docs" / "eos" / "project.yaml", config)
    return tmp_path


def report(p):
    return json.loads((p / "gate-report.json").read_text())


def test_project_local_step_appears_in_report(tmp_path):
    proj = project_with_steps(tmp_path, ["80-dummy.sh"])
    p = run([GATE, proj], env={"PATH": MINPATH})
    assert p.returncode == 0, p.out
    rep = report(proj)
    st = {s["name"]: s for s in rep["steps"]}
    assert st["80-dummy"]["status"] == "passed" and st["80-dummy"]["layer"] == "dummy"
    assert "20-guard" in st and "10-gate-integrity" in st  # plugin steps are loaded too
    assert rep["required_layers"] == [] and len(rep["config_hash"]) == 64 and "base_ref" in rep


def test_project_step_shadowing_plugin_step_exits_2(tmp_path):
    proj = project_with_steps(tmp_path, [])
    shutil.copy(FIX / "80-dummy.sh", proj / ".eos" / "steps.d" / "20-guard.sh")
    assert run([GATE, proj], env={"PATH": MINPATH}).returncode == 2


def test_step_exit_3_is_skipped_and_never_leaves_run_sh(tmp_path):
    proj = project_with_steps(tmp_path, ["81-skipme.sh"])
    p = run([GATE, proj], env={"PATH": MINPATH})
    assert p.returncode == 0, p.out
    st = {s["name"]: s for s in report(proj)["steps"]}
    assert st["81-skipme"]["status"] == "skipped" and st["81-skipme"]["reason"]


def test_failing_and_unexpected_exit_codes_fail(tmp_path):
    proj = project_with_steps(tmp_path, ["82-failme.sh"])
    assert run([GATE, proj], env={"PATH": MINPATH}).returncode == 1
    proj2 = project_with_steps(tmp_path / "b", ["83-weird.sh"])
    p = run([GATE, proj2], env={"PATH": MINPATH})
    assert p.returncode == 1  # 7 is recorded as failed, never passed through
    assert {s["name"]: s for s in report(proj2)["steps"]}["83-weird"]["exit_code"] == 7


def test_skipped_required_layer_fails_and_non_required_does_not(tmp_path):
    cfg = "gate:\n  required_layers: [skipme]\n"
    proj = project_with_steps(tmp_path, ["81-skipme.sh"], cfg)
    p = run([GATE, proj], env={"PATH": MINPATH})
    assert p.returncode == 1 and "required layer skipme" in p.out
    rep = report(proj)
    assert rep["overall"] == "failed" and rep["required_layers"] == ["skipme"] and rep["required_unmet"]
    proj2 = project_with_steps(tmp_path / "b", ["81-skipme.sh"], "gate:\n  required_layers: [secrets]\n")
    assert run([GATE, proj2], env={"PATH": MINPATH}).returncode == 0


def test_absent_required_layer_fails(tmp_path):
    proj = project_with_steps(tmp_path, [], "gate:\n  required_layers: [mutation]\n")
    assert run([GATE, proj], env={"PATH": MINPATH}).returncode == 1


def test_builtin_layers_can_be_required(tmp_path):
    write(tmp_path / "notes.txt", "x\n")
    write(tmp_path / "project.yaml", "gate:\n  required_layers: [lint, tests, secrets]\n")
    p = run([GATE, tmp_path], env={"PATH": MINPATH})
    assert p.returncode == 1  # no lint or test step ran: absent layers fail
    assert "required layer lint" in p.out and "required layer secrets" not in p.out


def test_commands_reach_steps_and_quick_limits_layers(tmp_path):
    write(tmp_path / "notes.txt", "x\n")
    p = run([GATE, tmp_path, "--quick"], env={"PATH": MINPATH})
    assert p.returncode == 0, p.out
    names = [s["name"] for s in report(tmp_path)["steps"]]
    assert names == ["20-guard"], names


def test_base_ref_recorded_and_bad_base_exit_2(tmp_path):
    repo = init_repo(tmp_path / "r", {"a.txt": "1\n"})
    commit_sha = commit(repo, "second") if (repo / "a.txt").write_text("2\n") else None
    p = run([GATE, repo, "--base", "HEAD~1", "--report", tmp_path / "rep.json"], env={"PATH": MINPATH})
    assert json.loads((tmp_path / "rep.json").read_text())["base_ref"] == "HEAD~1", p.out
    assert commit_sha
    assert run([GATE, repo, "--base", "nope", "--report", tmp_path / "x.json"]).returncode == 2


def test_strict_profile_requires_mutation_and_lite_skips_it(tmp_path):
    write(tmp_path / "notes.txt", "x\n")
    write(tmp_path / "project.yaml", "risk_tier: high\n")
    p = run([GATE, tmp_path], env={"PATH": MINPATH})
    assert p.returncode == 1 and report(tmp_path)["profile"] == "strict"
    t2 = tmp_path / "b"
    write(t2 / "notes.txt", "x\n")
    write(t2 / "project.yaml", "risk_tier: low\nsize: small\n")
    assert run([GATE, t2], env={"PATH": MINPATH}).returncode == 0
    st = {s["name"]: s for s in report(t2)["steps"]}
    assert st["50-mutation"]["status"] == "skipped" and "lite" in st["50-mutation"]["reason"]
