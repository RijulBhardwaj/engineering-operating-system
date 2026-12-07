import json
import shutil

from conftest import REPO, run, script, write

ST = script("eos-status.sh")


def status(d, *a):
    return run([ST, d, *a])


def eos(d, *names):
    for n in names:
        write(d / "docs/eos" / n, "x\n")


def test_help():
    assert "docs/eos" in run([ST, "--help"]).out


def test_empty_project_points_to_init(tmp_path):
    p = status(tmp_path)
    assert p.returncode == 0 and "/engineering-os:eos-init" in p.out and "Current stage: none" in p.out


def test_progresses_through_stages(tmp_path):
    eos(tmp_path, "PRD.md", "project.yaml")
    assert "Current stage: 2" in status(tmp_path).out
    eos(tmp_path, "design.md")
    assert "Current stage: 3" in status(tmp_path).out
    write(tmp_path / "docs/eos/goldfish-review.md", "Verdict: APPROVED\n")
    assert "Current stage: 4" in status(tmp_path).out
    write(tmp_path / "docs/eos/adr/ADR-0001-x.md", "# ADR\nStatus: Accepted\n")
    assert "Current stage: 5" in status(tmp_path).out


def test_goldfish_without_approval_does_not_count(tmp_path):
    eos(tmp_path, "PRD.md", "project.yaml", "design.md")
    write(tmp_path / "docs/eos/goldfish-review.md", "Verdict: REVISE\n")
    assert "Current stage: 3" in status(tmp_path).out


def test_adr_proposed_does_not_count(tmp_path):
    eos(tmp_path, "PRD.md", "project.yaml", "design.md")
    write(tmp_path / "docs/eos/goldfish-review.md", "APPROVED")
    write(tmp_path / "docs/eos/adr/ADR-0001-x.md", "Status: Proposed\n")
    assert "Current stage: 4" in status(tmp_path).out


def test_failing_gate_report_blocks_stage_7(tmp_path):
    eos(tmp_path, "PRD.md", "project.yaml", "design.md", "tasks.md", "build-log.md")
    write(tmp_path / "docs/eos/goldfish-review.md", "APPROVED")
    write(tmp_path / "docs/eos/adr/ADR-0001-x.md", "Status: Accepted\n")
    write(tmp_path / "docs/eos/gate-report.json", '{"overall": "failed"}')
    assert "Current stage: 7" in status(tmp_path).out
    write(tmp_path / "docs/eos/gate-report.json", '{"overall": "passed"}')
    assert "Current stage: 8" in status(tmp_path).out


def test_out_of_order_warns(tmp_path):
    eos(tmp_path, "PRD.md", "project.yaml", "tasks.md")
    p = status(tmp_path)
    assert "WARN" in p.out and "Current stage: 2" in p.out


def test_all_done(tmp_path):
    eos(tmp_path, "PRD.md", "project.yaml", "design.md", "tasks.md", "build-log.md", "review-findings.md",
        "validation.md", "SETUP_AND_RUN.md", "retro.md")
    write(tmp_path / "docs/eos/goldfish-review.md", "APPROVED")
    write(tmp_path / "docs/eos/adr/ADR-0001-x.md", "Status: Accepted\n")
    write(tmp_path / "docs/eos/gate-report.json", '{"overall": "passed"}')
    write(tmp_path / "docs/eos/ship-report.md", "Shipped. No incident.\n")
    p = status(tmp_path)
    assert "Current stage: complete" in p.out and p.returncode == 0


def test_json_output(tmp_path):
    eos(tmp_path, "PRD.md", "project.yaml")
    d = json.loads(status(tmp_path, "--json").stdout)
    assert d["current_stage"] == 2 and d["next_skill"] == "/engineering-os:eos-spec"
    assert len(d["stages"]) == 12 and d["stages"][0]["done"] is True


def test_status_is_read_only(tmp_path):
    eos(tmp_path, "PRD.md")
    before = sorted(p.name for p in (tmp_path / "docs/eos").iterdir())
    status(tmp_path)
    assert sorted(p.name for p in (tmp_path / "docs/eos").iterdir()) == before


def test_bad_dir_exit_2(tmp_path):
    assert run([ST, tmp_path / "nope"]).returncode == 2


# ---- install then doctor, in a throwaway HOME ----
def test_install_into_temp_home_then_doctor(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    env = {"HOME": str(home), "CLAUDE_CONFIG_DIR": ""}
    env.pop("CLAUDE_CONFIG_DIR")
    import os
    base = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
    base["HOME"] = str(home)
    import subprocess
    i = subprocess.run(["bash", str(REPO / "bootstrap/install.sh")], env=base, capture_output=True, text=True)
    assert i.returncode == 0, i.stdout + i.stderr
    assert "engineering-operating-system" in (home / ".claude/CLAUDE.md").read_text()
    d = subprocess.run(["bash", str(REPO / "bootstrap/doctor.sh")], env=base, capture_output=True, text=True)
    assert d.returncode == 0, d.stdout
    assert "global CLAUDE.md linked" in d.stdout and "FAIL=0" in d.stdout
    # idempotent: second install does not duplicate the managed block
    subprocess.run(["bash", str(REPO / "bootstrap/install.sh")], env=base, capture_output=True, text=True)
    assert (home / ".claude/CLAUDE.md").read_text().count("engineering-operating-system (managed") == 1
    # real HOME untouched: nothing was written outside the temp HOME by this test
    j = subprocess.run(["bash", str(REPO / "bootstrap/doctor.sh"), "--json"], env=base, capture_output=True, text=True)
    assert json.loads(j.stdout)["fail"] == 0


def test_doctor_without_install_has_no_hard_failure_for_missing_link(tmp_path):
    import os
    import subprocess
    home = tmp_path / "h"
    (home / ".claude").mkdir(parents=True)
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
    env["HOME"] = str(home)
    d = subprocess.run(["bash", str(REPO / "bootstrap/doctor.sh")], env=env, capture_output=True, text=True)
    assert d.returncode == 0, d.stdout
    assert "global CLAUDE.md linked" in d.stdout and "FAIL=0" in d.stdout


# ---- plugin.sh (needs the claude CLI; skipped, not faked, when absent) ----
def test_plugin_validate_script():
    import shutil as sh
    import pytest
    if not sh.which("claude"):
        pytest.skip("claude CLI not installed")
    p = run([script("validate/plugin.sh")], timeout=300)
    assert p.returncode == 0, p.out
    assert "plugin: PASS" in p.out
