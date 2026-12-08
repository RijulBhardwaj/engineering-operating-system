"""Wave 2 integration: scripts from different builders called with each other's real CLIs."""
import importlib.util
import json
import re
import shutil
import subprocess

import pytest
import yaml

from conftest import PY, REPO, run, script, write
from test_release import project as _release_project  # noqa: F401  (fixture: green project, stub gate dir)
from test_verdict import ENVOFF, FIX

SHIP = script("release/ship-check.sh")
GOOD = REPO / "tests" / "fixtures" / "spec" / "good"


def _git(r, *a):
    return subprocess.run(["git", "-C", str(r), "-c", "user.name=t", "-c", "user.email=t@e.invalid",
                           "-c", "commit.gpgsign=false", *a], capture_output=True, text=True, check=True).stdout.strip()


@pytest.fixture
def real(_release_project):
    """The green release project, with real approvals/verdict/waiver tools instead of stubs."""
    r = _release_project
    shutil.rmtree(r.parent / "gate")
    shutil.copy(FIX / "rubric.md", r / "rubric.md")
    (r / "docs/eos/security/approvals.jsonl").unlink()
    _git(r, "add", "-A")
    _git(r, "commit", "-qm", "docs")
    ids = {"EOS_REVIEWER_ID": "rev-1", "EOS_SESSION_ID": "author-1"}
    for art, roles in (("docs/eos/design.md", (("goldfish", "design-goldfish"), ("elephant", "design-elephant"))),
                       ("docs/eos/review-findings.md", (("goldfish", "code-goldfish"),))):
        for role, agent in roles:
            p = run([PY, script("gate/verdict.py"), "--root", r, "write", "--artifact", art, "--role", role,
                     "--rubric", "rubric.md"], input=(FIX / "approved.json").read_text(),
                    env={**ENVOFF, **ids, "EOS_REVIEWER_AGENT": agent})
            assert p.returncode == 0, p.out
    _git(r, "add", "-A")
    _git(r, "commit", "-qm", "verdicts")
    return r


def ship(r, *extra):
    return run([SHIP, "--root", r, "--commit", "HEAD", "--today", "2026-06-01", *extra])


def approve(r):
    head = _git(r, "rev-parse", "HEAD")
    p = run([PY, script("gate/approve.py"), "--root", r, "write", "--who", "alice", "--what",
             "docs/eos/ship-report.md", "--scope", "ship", "--commit", head])
    assert p.returncode == 0, p.out


def test_ship_check_with_real_gate_tools_green_and_red(real):
    p = ship(real)
    assert "[approval]" in p.out and p.returncode == 1, p.out  # real approvals-check: no approval yet
    approve(real)
    p = ship(real)
    assert p.returncode == 0, p.out


def test_ship_check_real_tools_reject_not_misuse(real):
    p = ship(real, "--json")
    msgs = " ".join(f["message"] for f in json.loads(p.stdout)["findings"])
    assert "unrecognized arguments" not in msgs and "usage:" not in msgs, msgs
    write(real / "docs/eos/security/waivers.jsonl", json.dumps(
        {"id": "W-1", "rule": "x", "reason": "r", "owner": "bob", "expires": "2026-05-01", "scope": "s"}) + "\n")
    approve(real)
    p = ship(real)
    assert p.returncode == 1 and "[waivers]" in p.out, p.out


def test_ship_check_stale_design_verdict_with_real_verdict_tool(real):
    approve(real)
    with (real / "docs/eos/design.md").open("a") as f:
        f.write("changed after review\n")
    _git(real, "commit", "-qam", "edit")
    approve(real)
    p = ship(real)
    assert p.returncode == 1 and "verdict:design.md" in p.out and "STALE" in p.out, p.out


def test_ship_check_reads_old_format_gate_report(real):
    """The pre-Wave-2 report shape (no layer, base_ref, profile) is still accepted."""
    old = {"schema_version": 1, "project_dir": "demo2", "stacks": ["python"], "started_at": "2026-12-07T16:41:30Z",
           "overall": "passed", "steps": [{"name": "secret scan (regex fallback)", "status": "passed",
                                           "exit_code": 0, "reason": None, "output_tail": []},
                                          {"name": "sbom (syft)", "status": "passed", "exit_code": 0,
                                           "reason": None, "output_tail": []}]}
    write(real / "docs/eos/gate-report.json", json.dumps(old))
    approve(real)
    p = ship(real)
    assert "[gate-report]" not in p.out and "[sbom]" not in p.out, p.out


def test_stage_commands_use_flags_the_real_scripts_accept():
    st = yaml.safe_load((REPO / "scripts/factory/stages.yaml").read_text())
    cmds = []

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                cmds.append(v) if k in ("cmd", "for_each_adr") and isinstance(v, str) else walk(v)
        elif isinstance(o, list):
            for i in o:
                walk(i)
    walk(st["stages"])
    assert len(cmds) >= 15
    for c in cmds:
        t = c.split()
        s = REPO / "scripts" / t[0]
        assert s.is_file(), t[0]
        h = run(["bash" if s.suffix == ".sh" else PY, s, "--help"])
        for flag in (x for x in t[1:] if x.startswith("--")):
            assert flag in h.out, f"{t[0]} does not document {flag}"


def test_stage6_guard_command_gets_a_base_ref(tmp_path):
    spec = importlib.util.spec_from_file_location("factory_run", REPO / "scripts/factory/run.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    r = tmp_path / "r"
    r.mkdir()
    _git(r, "init", "-q")
    ctx = type("C", (), {"root": r})()
    assert m.base_ref(ctx) == "NONE"
    write(r / "a", "1")
    _git(r, "add", "-A"); _git(r, "commit", "-qm", "a")
    write(r / "a", "2")
    _git(r, "commit", "-qam", "b")
    assert m.base_ref(ctx) == "HEAD~1"
    stage6 = next(s for s in yaml.safe_load((REPO / "scripts/factory/stages.yaml").read_text())["stages"] if s["id"] == 6)
    assert any("guard-tests.sh --base {base}" in e.get("cmd", "") for e in stage6["exit"])
    p = run(["bash", script("gate/guard-tests.sh"), "--root", r, "--base", "HEAD~1"])
    assert p.returncode == 0, p.out


def test_design_gate_with_real_lints_on_good_spec(tmp_path):
    shutil.copytree(GOOD, tmp_path / "docs" / "eos")
    for prof in ("lite", "standard", "strict"):
        p = run(["bash", script("gate/design-gate.sh"), "--root", tmp_path, "--profile", prof, "--no-verdict"])
        assert p.returncode == 0 and "PASS design-gate" in p.out, p.out
    prd = tmp_path / "docs/eos/PRD.md"
    prd.write_text(re.sub(r"REQ-\d+", "REQ-X", prd.read_text()))
    p = run(["bash", script("gate/design-gate.sh"), "--root", tmp_path, "--no-verdict"])
    assert p.returncode == 1 and "[FAIL]" in p.out


def test_gate_run_quick_on_sample_app(sample, tmp_path):
    bad = run(["bash", script("gate/run.sh"), sample, "--quick", "--report", tmp_path / "bad.json"])
    assert bad.returncode == 1
    assert json.loads((tmp_path / "bad.json").read_text())["overall"] == "failed"
    run(["patch", "-p1", "-d", sample, "-i", sample / "expected" / "fix.patch"])
    good = run(["bash", script("gate/run.sh"), sample, "--quick", "--report", tmp_path / "good.json"])
    assert good.returncode == 0, good.out
    d = json.loads((tmp_path / "good.json").read_text())
    assert d["overall"] == "passed" and {s["layer"] for s in d["steps"]} <= {"lint", "tests", "guard"}
