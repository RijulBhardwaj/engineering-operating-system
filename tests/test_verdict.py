import hashlib
import json
import os
import shutil

import pytest

from conftest import PY, REPO, run, script, write

VERDICT = script("gate/verdict.py")
AUDIT = script("hooks/audit_event.py")
FIX = REPO / "tests" / "fixtures" / "verdicts"
ENVOFF = {k: "" for k in os.environ if k.startswith("EOS_") and k not in ("EOS_PYTHON",)}


@pytest.fixture
def proj(tmp_path):
    p = tmp_path / "p"
    write(p / "docs/eos/design.md", "# Design\n\nProblem.\n")
    write(p / "docs/eos/PRD.md", "# PRD\n\nREQ-1\n")
    write(p / "docs/eos/glossary.md", "# Glossary\n")
    write(p / "docs/eos/adr/ADR-0001-x.md", "# ADR-0001\n\nStatus: Accepted\n")
    write(p / "docs/eos/adr/ADR-0002-y.md", "# ADR-0002\n\nStatus: Proposed\n")
    write(p / "docs/eos/build-log.md", "log\n")
    shutil.copy(FIX / "rubric.md", p / "rubric.md")
    return p


def v(proj, *args, input=None, env=None):
    return run([PY, VERDICT, "--root", proj, *args], input=input, env={**ENVOFF, **(env or {})})


def write_v(proj, role, reply="approved.json", ctx=(), env=None, audit=None, art="docs/eos/design.md"):
    a = ["write", "--artifact", art, "--role", role, "--rubric", "rubric.md"]
    for c in ctx:
        a += ["--context", c]
    if audit:
        a += ["--audit-dir", audit]
    return v(proj, *a, input=(FIX / reply).read_text(), env=env)


def check(proj, *extra, req="goldfish", art="docs/eos/design.md"):
    return v(proj, "check", "--artifact", art, "--require", req, *extra)


def vfile(proj, role, n=1):
    return proj / "docs/eos/verdicts" / f"design.{role}.{n}.json"


def audit_event(audit, text, agent_type="design-goldfish", agent_id="agent-1", parent="sess-main", pre=0):
    for i in range(pre):
        run([PY, AUDIT, "--dir", audit, "--type", "filler", "--status", "passed"])
    h = hashlib.sha256(text.encode()).hexdigest()
    run([PY, AUDIT, "--dir", audit, "--type", "subagent_stop", "--status", "passed", "--agent-id", agent_id,
         "--agent-type", agent_type, "--parent-session-id", parent, "--reply-sha256", h])


def test_write_then_check_passes_and_file_has_computed_fields(proj):
    p = write_v(proj, "goldfish")
    assert p.returncode == 0, p.out
    d = json.loads(vfile(proj, "goldfish").read_text())
    assert d["round"] == 1 and d["attestation"] == "self-asserted" and d["verdict"] == "APPROVED"
    assert d["inputs"] == [] and len(d["artifact_sha256"]) == 64 and len(d["reply_sha256"]) == 64
    assert check(proj).returncode == 0


def test_one_byte_appended_is_stale(proj):
    write_v(proj, "goldfish")
    with open(proj / "docs/eos/design.md", "a") as f:
        f.write("x")
    p = check(proj)
    assert p.returncode == 1 and "STALE" in p.out


def test_crlf_only_change_is_not_stale(proj):
    write_v(proj, "goldfish")
    (proj / "docs/eos/design.md").write_bytes(b"# Design\r\n\r\nProblem.\r\n")
    assert check(proj).returncode == 0


def test_context_change_is_stale_and_unrelated_changes_are_not(proj):
    assert write_v(proj, "elephant", ctx=["docs/eos/PRD.md", "docs/eos/adr/ADR-0001-x.md"]).returncode == 0
    assert check(proj, req="elephant").returncode == 0
    write_v(proj, "goldfish")                                    # a goldfish verdict does not stale it
    with open(proj / "docs/eos/build-log.md", "a") as f:        # nor does the build log
        f.write("more\n")
    assert check(proj, req="goldfish,elephant").returncode == 0
    with open(proj / "docs/eos/PRD.md", "a") as f:
        f.write("REQ-2\n")
    p = check(proj, req="elephant")
    assert p.returncode == 1 and "STALE" in p.out


@pytest.mark.parametrize("ctx", ["docs/eos/verdicts/design.goldfish.1.json", "docs/eos/build-log.md",
                                 ".claude/agent-memory/design-elephant/MEMORY.md", "docs/eos/design.md",
                                 "docs/eos/adr/ADR-0002-y.md"])
def test_forbidden_or_unaccepted_context_exits_2(proj, ctx):
    write(proj / ".claude/agent-memory/design-elephant/MEMORY.md", "m\n")
    write(proj / "docs/eos/verdicts/design.goldfish.1.json", "{}")
    assert write_v(proj, "elephant", ctx=[ctx]).returncode == 2


def test_goldfish_takes_no_context(proj):
    assert write_v(proj, "goldfish", ctx=["docs/eos/PRD.md"]).returncode == 2


def test_missing_and_not_approved(proj):
    p = check(proj)
    assert p.returncode == 1 and "MISSING" in p.out
    write_v(proj, "goldfish", reply="revise.json")
    p = check(proj)
    assert p.returncode == 1 and "NOT_APPROVED" in p.out


def test_three_revise_rounds_exit_10(proj):
    for _ in range(3):
        assert write_v(proj, "goldfish", reply="revise.json").returncode == 0
    assert vfile(proj, "goldfish", 3).exists()
    p = check(proj)
    assert p.returncode == 10 and "ROUNDS_EXCEEDED" in p.out


def test_approved_after_revisions_passes(proj):
    write_v(proj, "goldfish", reply="revise.json")
    write_v(proj, "goldfish")
    assert vfile(proj, "goldfish", 2).exists() and check(proj).returncode == 0


def test_garbage_reply_refused(proj):
    p = v(proj, "write", "--artifact", "docs/eos/design.md", "--role", "goldfish", "--rubric", "rubric.md", input="no json")
    assert p.returncode == 1


def test_no_forgery_flags_exist(proj):
    for flag in ("--author", "--reviewer", "--hash", "--agent"):
        assert write_v(proj, "goldfish").returncode == 0
        p = v(proj, "write", "--artifact", "docs/eos/design.md", "--role", "goldfish", "--rubric", "rubric.md", flag, "x",
              input=(FIX / "approved.json").read_text())
        assert p.returncode == 2


def test_audit_attestation_and_min_attestation(proj, tmp_path):
    audit = tmp_path / "audit"
    audit_event(audit, (FIX / "approved.json").read_text(), pre=2)
    assert write_v(proj, "goldfish", audit=str(audit)).returncode == 0
    d = json.loads(vfile(proj, "goldfish").read_text())
    assert d["attestation"] == "audit" and d["reviewer_agent"] == "design-goldfish"
    assert d["reviewer_id"] == "agent-1" and d["author"] == "sess-main" and len(d["audit_ref"]) == 64
    assert check(proj, "--min-attestation", "audit", "--audit-dir", str(audit)).returncode == 0


def test_self_asserted_is_unattested_under_min_attestation(proj, tmp_path):
    write_v(proj, "goldfish", env={"EOS_REVIEWER_AGENT": "design-goldfish", "EOS_SESSION_ID": "s1"})
    assert json.loads(vfile(proj, "goldfish").read_text())["attestation"] == "self-asserted"
    p = check(proj, "--min-attestation", "audit", "--audit-dir", str(tmp_path / "none"))
    assert p.returncode == 1 and "UNATTESTED" in p.out


def test_high_risk_defaults_to_min_attestation_audit(proj):
    write(proj / "docs/eos/project.yaml", "risk_tier: high\n")
    write_v(proj, "goldfish")
    p = check(proj)
    assert p.returncode == 1 and "UNATTESTED" in p.out


def test_self_review(proj):
    write_v(proj, "goldfish", env={"EOS_REVIEWER_AGENT": "design-goldfish", "EOS_REVIEWER_ID": "s1", "EOS_SESSION_ID": "s1"})
    p = check(proj)
    assert p.returncode == 1 and "SELF_REVIEW" in p.out


def test_self_review_from_audit_event(proj, tmp_path):
    audit = tmp_path / "audit"
    audit_event(audit, (FIX / "approved.json").read_text(), agent_id="same", parent="same")
    write_v(proj, "goldfish", audit=str(audit))
    p = check(proj, "--audit-dir", str(audit))
    assert p.returncode == 1 and "SELF_REVIEW" in p.out


def test_wrong_agent_at_write_and_at_check(proj, tmp_path):
    p = write_v(proj, "goldfish", env={"EOS_REVIEWER_AGENT": "design-elephant"})
    assert p.returncode == 1 and "WRONG_AGENT" in p.out and not vfile(proj, "goldfish").exists()
    write_v(proj, "goldfish", env={"EOS_REVIEWER_AGENT": "design-goldfish"})
    d = json.loads(vfile(proj, "goldfish").read_text())
    d["reviewer_agent"] = "design-elephant"
    vfile(proj, "goldfish").write_text(json.dumps(d))
    assert "WRONG_AGENT" in check(proj).out


def test_chain_broken(proj, tmp_path):
    audit = tmp_path / "audit"
    audit_event(audit, (FIX / "approved.json").read_text(), pre=3)
    write_v(proj, "goldfish", audit=str(audit))
    f = next(audit.glob("*.jsonl"))
    lines = f.read_text().splitlines()
    f.write_text("\n".join(lines[:1] + lines[2:]) + "\n")           # delete an earlier line
    p = check(proj, "--audit-dir", str(audit))
    assert p.returncode == 1 and "CHAIN_BROKEN" in p.out


def test_write_emits_verdict_written_event(proj, tmp_path):
    audit = tmp_path / "audit"
    write_v(proj, "goldfish", audit=str(audit))
    f = next(audit.glob("*.jsonl"))
    assert "verdict_written" in f.read_text()
    assert run([PY, AUDIT, "--verify", f]).returncode == 0


def test_render_and_list(proj):
    write_v(proj, "goldfish")
    p = v(proj, "render", "--artifact", "docs/eos/design.md")
    assert p.returncode == 0 and "APPROVED" in p.out and "DG-1" in p.out
    p = v(proj, "list", "--artifact", "docs/eos/design.md")
    assert "goldfish\t1\tAPPROVED" in p.out


def test_check_json_output(proj):
    p = check(proj, "--json")
    assert p.returncode == 1
    assert json.loads(p.stdout)["findings"][0]["id"] == "MISSING"
