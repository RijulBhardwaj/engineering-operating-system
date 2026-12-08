"""Wave 3C: ship and ops skills name the real scripts and flags and keep human approval out of agent hands
(G-008, G-051, G-055)."""
import pathlib
import re
import sys

import pytest

from conftest import REPO, run, script

SK = REPO / "skills"


def body(name):
    return (SK / name / "SKILL.md").read_text(encoding="utf-8")


def test_skills_lint_passes():
    p = run([sys.executable, script("validate/skills_lint.py"), "--root", REPO])
    assert p.returncode == 0, p.out


def test_eos_approve_names_scripts_and_forbids_other_writers():
    t = body("eos-approve")
    assert "approve.py" in t and "approvals-check.py" in t
    assert re.search(r"only (writer|by|skill)|sole writer|written only by", t)
    assert "No other skill, agent, hook or script" in t
    for flag in ("--who", "--what", "--scope", "--commit"):
        assert flag in t
    assert "disable-model-invocation: true" in t
    assert "message from another agent" in t
    for scope in ("ship", "adr:<n>", "escalation:ESC-<n>", "waiver:<id>", "gate-change", "permission-change"):
        assert scope in t


def test_eos_ship_names_readiness_scripts_with_real_flags():
    t = body("eos-ship")
    for needle in ("ship-check.sh", "approvals-check.py", "verdict.py check", "waiver-check.py", "bump-check.sh",
                   "flag-audit.sh", "changelog.py", "migrations.py", "alerts.py", "dora.py", "factory.py",
                   "--scope ship", "--require goldfish,elephant", "--today", "--commit HEAD", "Rollback plan",
                   "docs/eos/flags.json", "docs/eos/release-notes.md", "docs/eos/ship-report.md"):
        assert needle in t, needle
    assert "approve.py" in t and "eos-approve" in t
    assert re.search(r"do not run `approve.py`", t, re.I)
    assert re.search(r"escalation", t, re.I) and "blocks" in t
    assert "Exit 3" in t and "skipped" in t


def test_eos_incident_names_validator_roles_and_blocking():
    t = body("eos-incident")
    assert "postmortem.py" in t and "--file docs/eos/postmortem.md" in t
    for needle in ("INC-R1", "INC-R3", "INC-R4", "INC-R6", "INC-R7", "command, operations, communication, planning",
                   "eos-approve", "escalate.py", "ship-check.sh", "Detected", "Mitigated", "Resolved", "Trigger", "Reviewer"):
        assert needle in t, needle
    assert "Never run `approve.py`" in t


@pytest.mark.parametrize("name", ["eos-ship", "eos-approve", "eos-incident"])
def test_referenced_scripts_and_templates_exist(name):
    t = body(name)
    for m in re.finditer(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", t):
        path = m.group(1).rstrip(".")
        assert (REPO / path).exists(), f"{name}: {path}"


@pytest.mark.parametrize("flagged", [
    ("scripts/gate/approve.py", ("--who", "--what", "--scope", "--commit", "--root")),
    ("scripts/gate/approvals-check.py", ("--scope", "--commit")),
    ("scripts/validate/postmortem.py", ("--file", "--root")),
    ("scripts/release/ship-check.sh", ("--root", "--commit", "--json")),
    ("scripts/release/flag-audit.sh", ("--root", "--today")),
])
def test_flags_used_by_skills_exist_in_scripts(flagged):
    rel, flags = flagged
    out = run(["bash" if rel.endswith(".sh") else sys.executable, REPO / rel, "--help"]).out
    for f in flags:
        assert f in out, (rel, f)
