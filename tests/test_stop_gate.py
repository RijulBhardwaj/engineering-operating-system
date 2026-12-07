"""REQ-2: stop_gate.py blocks finishing an EOS build on a missing/failing/stale gate, once."""
import json
import subprocess

import pytest
from conftest import PY, run, script, write


def git(cwd, *a):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, check=True, capture_output=True)


@pytest.fixture
def proj(tmp_path):
    p = tmp_path / "proj"
    write(p / "app.py", "print(1)\n")
    write(p / "docs/eos/PRD.md", "REQ-1\n")
    write(p / "docs/eos/tasks.md", "- T1 REQ-1\n")
    git(p, "init", "-q", "-b", "feat")
    git(p, "add", "-A")
    git(p, "commit", "-qm", "init")
    return p


def fp(p):
    return run([PY, script("hooks/stop_gate.py"), "--fingerprint", p]).stdout.strip()


def report(p, overall="passed", fingerprint=None):
    write(p / "docs/eos/gate-report.json", json.dumps({"overall": overall, "source_fingerprint": fingerprint or fp(p)}))


def hook(p, active=False, env=None):
    r = run([PY, script("hooks/stop_gate.py")], input=json.dumps({"stop_hook_active": active, "cwd": str(p)}),
            env={"CLAUDE_PROJECT_DIR": str(p), **(env or {})})
    assert r.returncode == 0, r.out
    return json.loads(r.stdout) if r.stdout.strip() else {}


def test_missing_report_blocks_with_remedy(proj):
    out = hook(proj)
    assert out["decision"] == "block" and "gate/run.sh" in out["reason"]


def test_failing_report_blocks(proj):
    report(proj, "failed")
    assert hook(proj)["decision"] == "block"


def test_fresh_passing_report_allows(proj):
    report(proj)
    assert hook(proj) == {}


def test_source_edit_makes_report_stale(proj):
    report(proj)
    write(proj / "app.py", "print(2)\n")
    assert "stale" in hook(proj)["reason"]


def test_untracked_source_file_makes_report_stale(proj):
    report(proj)
    write(proj / "new_mod.py", "x = 1\n")
    assert hook(proj)["decision"] == "block"


def test_docs_only_change_does_not_block(proj):
    report(proj)
    write(proj / "docs/eos/review-findings.md", "# findings\n")
    write(proj / "NOTES.md", "notes\n")
    assert hook(proj) == {}


def test_stop_hook_active_never_blocks(proj):
    assert hook(proj, active=True) == {}


def test_before_stage5_no_check(proj):
    (proj / "docs/eos/tasks.md").unlink()
    assert hook(proj) == {}


def test_opt_out_warns_every_stop(proj):
    write(proj / "docs/eos/project.yaml", "name: x\nenforce_gate: false  # owner said so\n")
    out = hook(proj)
    assert "decision" not in out and "OFF" in out["systemMessage"]


def test_malformed_report_fails_open(proj):
    write(proj / "docs/eos/gate-report.json", "{not json")
    out = hook(proj)
    assert "decision" not in out and "skipped" in out["systemMessage"]


def test_no_git_only_checks_pass_fail(tmp_path):
    p = tmp_path / "nogit"
    write(p / "docs/eos/tasks.md", "x\n")
    write(p / "docs/eos/gate-report.json", json.dumps({"overall": "passed"}))
    assert hook(p) == {}


def test_gate_run_writes_matching_fingerprint(proj):
    """run.sh and the hook must compute the same fingerprint, or every stop would block."""
    r = run(["bash", script("gate/run.sh"), proj, "--report", proj / "docs/eos/gate-report.json"])
    rep = json.loads((proj / "docs/eos/gate-report.json").read_text())
    assert rep["source_fingerprint"] == fp(proj), r.out
    if rep["overall"] == "passed":
        assert "decision" not in hook(proj)  # may warn when checks were skipped, never blocks


def test_large_untracked_file_hashed_by_size(proj):
    big = proj / "blob.bin"
    big.write_bytes(b"a" * 1_000_001)
    a = fp(proj)
    big.write_bytes(b"b" * 1_000_001)
    assert fp(proj) == a


def test_commit_after_gate_does_not_make_report_stale(proj):
    """Review finding F1: the fingerprint is content-only, so committing keeps the report fresh."""
    write(proj / "app.py", "print(3)\n")
    report(proj)
    git(proj, "add", "-A")
    git(proj, "commit", "-qm", "work")
    assert hook(proj) == {}


def test_generated_output_does_not_make_report_stale(proj):
    """Review finding F2: caches and build output are not source."""
    report(proj)
    write(proj / "__pycache__/app.cpython-313.pyc", "x")
    write(proj / "node_modules/a/index.js", "x")
    write(proj / "dist/out.js", "x")
    assert hook(proj) == {}


def test_deleting_a_tracked_file_makes_report_stale(proj):
    report(proj)
    (proj / "app.py").unlink()
    assert hook(proj)["decision"] == "block"
