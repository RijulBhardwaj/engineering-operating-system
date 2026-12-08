import json

import pytest
from conftest import PY, REPO, jsonl, run, script, write
from gate_helpers import GATE, commit, init_repo, step

APPROVE = script("gate/approve.py")
CHECK = script("gate/approvals-check.py")
WAIVER = script("gate/waiver-check.py")


@pytest.fixture
def repo(tmp_path):
    r = init_repo(tmp_path / "r", {"docs/eos/ship-report.md": "ship\n", "app.py": "x = 1\n"})
    return r


def approve(repo, scope="ship", what="docs/eos/ship-report.md", commit_sha=None, who="alice"):
    from gate_helpers import git
    sha = commit_sha or git(repo, "rev-parse", "HEAD")
    return run([PY, APPROVE, "write", "--root", repo, "--who", who, "--what", what, "--scope", scope, "--commit", sha])


def check(repo, scope="ship", sha=None, *extra):
    from gate_helpers import git
    return run([PY, CHECK, "--root", repo, "--scope", scope, "--commit", sha or git(repo, "rev-parse", "HEAD"), *extra])


def test_approve_writes_valid_record(repo):
    import jsonschema
    p = approve(repo)
    assert p.returncode == 0, p.out
    recs = jsonl(repo / "docs/eos/security/approvals.jsonl")
    jsonschema.validate(recs[0], json.loads((REPO / "schemas/approval.schema.json").read_text()))
    assert recs[0]["scope"] == "ship" and json.loads(p.stdout) == recs[0]


def test_approve_refuses_missing_artifact_and_commit_mismatch(repo):
    assert approve(repo, what="docs/eos/nope.md").returncode == 1
    assert approve(repo, commit_sha="deadbeef").returncode == 1
    assert not (repo / "docs/eos/security/approvals.jsonl").exists()
    assert approve(repo, scope="bogus").returncode == 1  # schema rejects unknown scope


def test_check_matching_commit_passes_and_older_fails(repo):
    approve(repo)
    assert check(repo).returncode == 0
    write(repo / "app.py", "x = 2\n")
    commit(repo, "later")
    p = check(repo)
    assert p.returncode == 1 and "bound to" in p.out


def test_check_missing_file_scope_and_stale_artifact(repo):
    assert check(repo).returncode == 1  # no file
    approve(repo, scope="adr:1")
    assert check(repo, "ship").returncode == 1  # no record for scope
    write(repo / "docs/eos/ship-report.md", "changed\n")
    approve(repo, scope="adr:2")
    write(repo / "docs/eos/ship-report.md", "changed again\n")
    assert "STALE" in check(repo, "adr:2").out


def test_short_sha_prefix_matches(repo):
    approve(repo)
    from gate_helpers import git
    assert check(repo, "ship", git(repo, "rev-parse", "--short=8", "HEAD")).returncode == 0


def test_open_escalation_blocks_ship_only(repo):
    approve(repo)
    esc = {"id": "ESC-1", "run_id": "r", "stage": 6, "reason": "loop_cap", "detail": "d", "opened_at": "2026-01-01T00:00:00Z",
           "status": "open"}
    write(repo / "docs/eos/escalations.jsonl", json.dumps(esc) + "\n")
    p = check(repo)
    assert p.returncode == 1 and "ESC-1" in p.out
    res = {**esc, "status": "resolved", "resolved_at": "2026-01-02T00:00:00Z", "approval_ref": "x"}
    with open(repo / "docs/eos/escalations.jsonl", "a") as f:
        f.write(json.dumps(res) + "\n")
    assert check(repo).returncode == 0  # last line per id wins


# ---- waiver-check ----
def waiver(**kw):
    w = {"id": "W1", "rule": "CI-R2", "scope": "ci.yml", "owner": "bob", "approver": "alice", "expires": "2026-12-31"}
    w.update(kw)
    return json.dumps(w) + "\n"


def wcheck(tmp_path, text, today="2026-12-08"):
    f = write(tmp_path / "w.jsonl", text)
    return run([PY, WAIVER, "--today", today, "--waivers", f, "--root", tmp_path])


def test_waiver_expired_fails_and_unexpired_passes(tmp_path):
    assert wcheck(tmp_path, waiver(expires="2026-12-01")).returncode == 1
    assert wcheck(tmp_path, waiver(expires="2026-12-20")).returncode == 0
    assert "expired" in wcheck(tmp_path, waiver(expires="2026-12-01")).out


def test_waiver_lifetime_over_90_days_flagged(tmp_path):
    p = wcheck(tmp_path, waiver(expires="2027-06-01"))
    assert p.returncode == 1 and "WAIVER-R2" in p.out


def test_waiver_approver_equals_owner_and_schema(tmp_path):
    assert wcheck(tmp_path, waiver(approver="bob")).returncode == 1
    assert wcheck(tmp_path, '{"id": "x"}\n').returncode == 1
    assert run([PY, WAIVER, "--today", "bad", "--root", tmp_path]).returncode == 2


def test_waiver_missing_file_is_pass(tmp_path):
    assert run([PY, WAIVER, "--today", "2026-12-08", "--root", tmp_path]).returncode == 0


# ---- 10-gate-integrity: the gate-change round trip ----
def test_gate_integrity_round_trip(tmp_path):
    r = init_repo(tmp_path / "g", {"scripts/gate/x.sh": "echo 1\n", "app.py": "x = 1\n"})
    assert step("10-gate-integrity.sh", r, base="HEAD").returncode == 0  # nothing changed
    write(r / "app.py", "x = 2\n")
    assert step("10-gate-integrity.sh", r, base="HEAD").returncode == 0  # not gate-sensitive
    write(r / "scripts/gate/x.sh", "echo 2\n")
    p = step("10-gate-integrity.sh", r, base="HEAD")
    assert p.returncode == 1 and "gate-change" in p.detail
    diff = run([PY, GATE / "_gate.py", "diff", "--root", r, "--base", "HEAD"]).stdout
    write(r / "gate.diff", diff)
    # approve.py binds to HEAD, which is the base here: bind the approval to the diff file
    assert approve(r, scope="gate-change", what="gate.diff").returncode == 0
    assert step("10-gate-integrity.sh", r, base="HEAD").returncode == 0
    write(r / "scripts/gate/y.sh", "echo y\n")  # one more gate file: the approval no longer matches
    assert step("10-gate-integrity.sh", r, base="HEAD").returncode == 1


def test_gate_integrity_sees_workflow_and_eos_changes(tmp_path):
    r = init_repo(tmp_path / "g", {"a.txt": "1\n"})
    write(r / ".github/workflows/ci.yml", "on: push\n")
    assert step("10-gate-integrity.sh", r, base="HEAD").returncode == 1


def test_check_approved_survives_approvals_commit_but_not_code_change(repo):
    from gate_helpers import git
    approve(repo)
    assert check(repo, "ship", "approved").returncode == 0  # approvals.jsonl still uncommitted
    commit(repo, "approvals")  # commits approvals.jsonl; HEAD moves past the approved sha
    assert git(repo, "rev-parse", "HEAD") != jsonl(repo / "docs/eos/security/approvals.jsonl")[0]["commit"]
    assert check(repo, "ship", "approved").returncode == 0
    write(repo / "docs/eos/retro.md", "later doc\n")
    assert check(repo, "ship", "approved").returncode == 0  # later stage documents do not void it
    write(repo / "app.py", "x = 2\n")
    commit(repo, "code after approval")
    p = check(repo, "ship", "approved")
    assert p.returncode == 1 and "app.py" in p.out


def test_check_approved_fails_closed(repo, tmp_path):
    assert check(repo, "ship", "approved").returncode == 1  # no approvals file
    approve(repo)
    write(repo / "docs/eos/ship-report.md", "edited\n")
    assert check(repo, "ship", "approved").returncode == 1  # STALE artifact
    nogit = tmp_path / "nogit"
    write(nogit / "docs/eos/security/approvals.jsonl", json.dumps({"scope": "ship", "commit": "a" * 40, "what": "x"}) + "\n")
    assert check(nogit, "ship", "approved").returncode == 1
