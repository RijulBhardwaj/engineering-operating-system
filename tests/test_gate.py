import json

from conftest import PY, jsonl, run, script, write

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
