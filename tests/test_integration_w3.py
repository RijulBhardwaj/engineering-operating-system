"""Wave 3 integration: seams between skills, stages.yaml, verdict.py, ship-check and the agent list."""
import json
import re
import shutil

import yaml

from conftest import PY, REPO, run, script, write
from test_integration_w2 import _git, real, ship  # noqa: F401  (real: green project with real gate tools)
from test_integration_w2 import _release_project  # noqa: F401  (fixture real depends on)
from test_verdict import ENVOFF, FIX

STAGES = yaml.safe_load((REPO / "scripts/factory/stages.yaml").read_text())
GOOD = REPO / "tests" / "fixtures" / "spec" / "good"
IDS = {"EOS_REVIEWER_ID": "rev-1", "EOS_SESSION_ID": "author-1"}


# (d) every agent named in a skill or stage exists and is listed in plugin.json
def _named_agents():
    names = set()
    pat = re.compile(r"`([a-z][a-z-]+)`(?: read-only)? (?:sub)?agent|agents? `([a-z][a-z-]+)`|agent:([a-z][a-z-]+)")
    for f in list((REPO / "skills").glob("*/SKILL.md")) + [REPO / "scripts/factory/stages.yaml"]:
        for m in pat.finditer(f.read_text()):
            names.add(next(g for g in m.groups() if g))
    for roles in STAGES["role_agents"].values():
        names.update(roles)
    return names


def test_every_named_agent_exists_and_is_in_plugin_json():
    named = _named_agents()
    assert {"code-goldfish", "design-elephant", "plan-goldfish", "threat-modeler", "sre-reviewer"} <= named
    listed = json.loads((REPO / ".claude-plugin/plugin.json").read_text())["agents"]
    for n in sorted(named):
        assert (REPO / ".claude/agents" / f"{n}.md").is_file(), f"agent file missing: {n}"
        assert f"./.claude/agents/{n}.md" in listed, f"not in plugin.json: {n}"


# (a) one postmortem path across stages.yaml, the skill, the template and the stage page
def test_postmortem_path_and_command_agree():
    st = next(s for s in STAGES["stages"] if s["id"] == 11)
    br = st["exit"][0]["branch"]
    assert br["exists"] == "postmortem.md"
    assert br["then"][0]["cmd"] == "validate/postmortem.py --root {root} --file {docs}/postmortem.md"
    for rel in ("skills/eos-incident/SKILL.md", "workflows/factory-stages/README.md"):
        t = (REPO / rel).read_text()
        assert "docs/eos/postmortem.md" in t and "postmortem.py --root {root} --docs" not in t, rel
    assert "--file {docs}/postmortem.md" in (REPO / "workflows/factory-stages/README.md").read_text()


def test_stage11_postmortem_command_validates_the_template_path(tmp_path):
    shutil.copy(GOOD / "PRD.md", tmp_path / "PRD.md")
    docs = tmp_path / "docs" / "eos"
    write(docs / "postmortem.md", "# Postmortem\n")
    p = run([PY, script("validate/postmortem.py"), "--root", tmp_path, "--file", str(docs / "postmortem.md")])
    assert p.returncode == 1  # the file is read, an unfilled postmortem fails


# (e) stage page links the reviewer agents and the two ship skills
def test_stage_readme_links_agents_and_skills():
    t = (REPO / "workflows/factory-stages/README.md").read_text()
    for rel in ("skills/eos-approve/SKILL.md", "skills/eos-incident/SKILL.md", ".claude/agents/threat-modeler.md",
                ".claude/agents/sre-reviewer.md", ".claude/agents/code-goldfish.md", ".claude/agents/design-elephant.md"):
        assert rel in t, rel
        assert (REPO / rel).is_file()
    for link in re.findall(r"\]\((\.\./\.\./[^)#]+)\)", t):
        assert (REPO / "workflows/factory-stages" / link).resolve().exists(), link


# (c) threat and sre roles
def test_threat_and_sre_roles_write_and_check(real):
    rubric = "rubric.md"
    for art, role, agent in (("docs/eos/design.md", "threat", "threat-modeler"), ("docs/eos/design.md", "sre", "sre-reviewer")):
        p = run([PY, script("gate/verdict.py"), "--root", real, "write", "--artifact", art, "--role", role,
                 "--rubric", rubric], input=(FIX / "approved.json").read_text(),
                env={**ENVOFF, **IDS, "EOS_REVIEWER_AGENT": agent})
        assert p.returncode == 0, p.out
        c = run([PY, script("gate/verdict.py"), "--root", real, "check", "--artifact", art, "--require", role])
        assert c.returncode == 0, c.out
    bad = run([PY, script("gate/verdict.py"), "--root", real, "write", "--artifact", "docs/eos/design.md", "--role", "threat",
               "--rubric", rubric], input=(FIX / "approved.json").read_text(),
              env={**ENVOFF, **IDS, "EOS_REVIEWER_AGENT": "sre-reviewer"})
    assert bad.returncode == 1 and "WRONG_AGENT" in bad.out


def test_skill_calls_verdict_write_for_threat_role():
    t = (REPO / "skills/eos-threat-model/SKILL.md").read_text()
    assert "verdict.py" in t and "--role threat" in t


# (f) one full review round: stub reply -> verdict.py write -> design-gate / ship-check
def test_full_round_reply_to_design_gate(tmp_path):
    shutil.copytree(GOOD, tmp_path / "docs" / "eos")
    shutil.copy(FIX / "rubric.md", tmp_path / "rubric.md")
    gate = ["bash", script("gate/design-gate.sh"), "--root", tmp_path, "--profile", "standard"]
    assert run(gate).returncode == 1  # no verdicts yet
    for role, agent, reply in (("goldfish", "design-goldfish", "approved.json"), ("elephant", "design-elephant", "approved.json")):
        w = run([PY, script("gate/verdict.py"), "--root", tmp_path, "write", "--artifact", "docs/eos/design.md",
                 "--role", role, "--rubric", "rubric.md"], input="Review done.\n" + (FIX / reply).read_text(),
                env={**ENVOFF, **IDS, "EOS_REVIEWER_AGENT": agent})
        assert w.returncode == 0, w.out
    p = run(gate)
    assert p.returncode == 0, p.out
    with (tmp_path / "docs/eos/design.md").open("a") as f:
        f.write("\nchanged after review\n")
    p = run(gate)
    assert p.returncode == 1 and "STALE" in p.out, p.out


# (b) ship-check with the approved sha after approvals.jsonl is committed
def test_ship_check_uses_approved_sha_after_approvals_committed(real):
    approved = _git(real, "rev-parse", "HEAD")
    p = run([PY, script("gate/approve.py"), "--root", real, "write", "--who", "alice", "--what",
             "docs/eos/ship-report.md", "--scope", "ship", "--commit", approved])
    assert p.returncode == 0, p.out
    _git(real, "add", "-A")
    _git(real, "commit", "-qm", "docs: record ship approval")
    assert _git(real, "rev-parse", "HEAD") != approved
    assert "[approval]" in ship(real).out  # --commit HEAD no longer matches
    assert ship(real).returncode == 1
    ok = run([script("release/ship-check.sh"), "--root", real, "--commit", approved, "--today", "2026-06-01"])
    assert ok.returncode == 0, ok.out
    # editing the approved report (post-deploy evidence) voids the approval
    with (real / "docs/eos/ship-report.md").open("a") as f:
        f.write("\nPost-deploy: all good\n")
    bad = run([script("release/ship-check.sh"), "--root", real, "--commit", approved, "--today", "2026-06-01"])
    assert bad.returncode == 1 and "STALE" in bad.out, bad.out
    t = (REPO / "skills/eos-ship/SKILL.md").read_text()
    assert "--commit <approved" in t and "verification.md" in t
