import json
import subprocess

import pytest

from conftest import run, script, write

L = script("validate/findings_lint.py")


def git(r, *a):
    subprocess.run(["git", "-C", r, *a], check=True, capture_output=True)


@pytest.fixture
def repo(git_repo):
    write(git_repo / "a.py", "\n".join(f"l{i}" for i in range(1, 41)) + "\n")
    write(git_repo / "b.py", "x\n")
    git(git_repo, "add", ".")
    git(git_repo, "commit", "-qm", "base")
    write(git_repo / "a.py", "\n".join(f"l{i}" for i in range(1, 41)).replace("l20", "CHANGED") + "\n")
    write(git_repo / "b.py", "y\n")
    return git_repo


def finding(**kw):
    f = {"id": "F1", "persona": "sec", "severity": "medium", "file": "a.py", "line": 20,
         "description": "d", "status": "open"}
    f.update(kw)
    return f


def lint(repo, findings, **top):
    doc = {"artifact": "review", "findings": findings, "files_reviewed": ["b.py"],
           "residual_risk": "none known", **top}
    p = write(repo / "f.json", json.dumps(doc))
    return run([L, "--root", repo, "--findings", p, "--base", "HEAD"])


def test_good(repo):
    p = lint(repo, [finding()])
    assert p.returncode == 0, p.out


def test_line_not_in_diff(repo):
    p = lint(repo, [finding(line=40)])
    assert p.returncode == 1 and "FIND-LINE-NOT-IN-DIFF" in p.out


def test_file_not_in_diff(repo):
    write(repo / "c.py", "z\n")
    p = lint(repo, [finding(file="c.py")])
    assert p.returncode == 1 and "FIND-NOT-IN-DIFF" in p.out


def test_changed_file_not_mentioned(repo):
    p = lint(repo, [finding()], files_reviewed=[])
    assert p.returncode == 1 and "FIND-UNCOVERED" in p.out and "b.py" in p.out


def test_critical_needs_verifier_and_not_open(repo):
    p = lint(repo, [finding(severity="critical")])
    assert p.returncode == 1 and "FIND-NO-VERIFIER" in p.out and "FIND-OPEN-SEVERE" in p.out
    p = lint(repo, [finding(severity="critical", verifier="adversary", status="fixed", fix_commit="abc")])
    assert p.returncode == 0, p.out


def test_accepted_needs_waiver_and_residual_risk(repo):
    p = lint(repo, [finding(status="accepted")], residual_risk="")
    assert p.returncode == 1 and "FIND-NO-WAIVER" in p.out and "FIND-NO-RESIDUAL" in p.out


def test_schema_and_missing_base(repo):
    p = lint(repo, [{"id": "F1"}])
    assert p.returncode == 1 and "FIND-SCHEMA" in p.out
    write(repo / "g.json", json.dumps({"artifact": "r", "findings": []}))
    assert run([L, "--root", repo, "--findings", repo / "g.json"]).returncode == 2
