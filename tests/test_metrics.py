import json
import pathlib
import sys

from conftest import run, script, write

sys.path.insert(0, str(pathlib.Path(__file__).parent / "fixtures" / "ops"))
from gitkit import commit, git, tag  # noqa: E402

PM = """# Postmortem
**Release:** 1.1.0
**Detected:** 2026-02-05T10:00:00Z
**Resolved:** 2026-02-05T12:00:00Z
"""


def history(repo):
    git(repo, "init", "-q")
    commit(repo, "feat: a", date="2026-01-01T00:00:00+00:00")
    tag(repo, "v1.0.0", "2026-01-02T00:00:00+00:00")                 # lead 1 day
    commit(repo, "feat: b", date="2026-02-01T00:00:00+00:00")
    commit(repo, "feat: c", date="2026-02-01T12:00:00+00:00")
    tag(repo, "v1.1.0", "2026-02-02T00:00:00+00:00")                 # leads 1d, 12h
    commit(repo, "fix: d", date="2026-02-04T00:00:00+00:00")
    tag(repo, "v1.1.1", "2026-02-05T00:00:00+00:00")                 # lead 1d, rework
    write(repo / "docs" / "eos" / "postmortems" / "pm.md", PM)


def dora(repo, *extra):
    p = run([sys.executable, script("metrics/dora.py"), "--root", repo, "--audit-dir", repo / "nope", *extra])
    assert p.returncode == 0, p.out
    return json.loads(p.stdout)


def test_dora_five_metrics(git_repo):
    history(git_repo)
    m = dora(git_repo, "--since", "2026-01-01", "--until", "2026-03-01")
    assert m["deployments"] == 3
    assert m["deployment_frequency"]["per_day"] == round(3 / 59, 4)
    assert m["change_lead_time"]["n"] == 4 and m["change_lead_time"]["median_seconds"] == 86400
    assert m["change_fail_rate"] == {"failed": 1, "deployments": 3, "rate": 0.3333}
    assert m["failed_deployment_recovery_time"]["median_seconds"] == 7200
    assert m["deployment_rework_rate"] == {"rework": 1, "deployments": 3, "rate": 0.3333}


def test_dora_window_and_audit_deploys(git_repo, tmp_path):
    history(git_repo)
    assert dora(git_repo, "--since", "2026-02-01", "--until", "2026-03-01")["deployments"] == 2
    ev = [{"timestamp": "2026-02-10T00:00:00Z", "actor": "a", "event_type": "deploy", "status": s, "details": {"version": "v1.1.1"}}
          for s in ("passed", "failed")]
    audit = tmp_path / "audit"
    write(audit / "x.jsonl", "\n".join(json.dumps(e) for e in ev) + "\nnot json\n")
    m = dora(git_repo, "--since", "2026-02-01", "--until", "2026-03-01", "--audit-dir", str(audit))
    assert m["sources"]["deployment_source"] == "audit" and m["sources"]["audit_lines_unparsed"] == 1
    assert m["deployments"] == 2 and m["change_fail_rate"]["failed"] == 1


def test_dora_empty_and_usage(git_repo, tmp_path):
    git(git_repo, "init", "-q")
    m = dora(git_repo, "--since", "2026-01-01", "--until", "2026-02-01")
    assert m["deployments"] == 0 and m["change_fail_rate"]["rate"] is None
    assert run([sys.executable, script("metrics/dora.py"), "--root", tmp_path, "--since", "bad"]).returncode == 2
    assert run([sys.executable, script("metrics/dora.py"), "--root", tmp_path]).returncode == 2


def test_factory_metrics(tmp_path):
    ev = lambda run_id, cost, stage=None, st="passed": {"timestamp": "2026-03-01T00:00:00Z", "actor": "a", "event_type": "x",  # noqa: E731
                                                       "status": st, "run_id": run_id, "cost_usd": cost, **({"stage": stage} if stage else {})}
    audit = tmp_path / "audit"
    write(audit / "a.jsonl", "\n".join(json.dumps(e) for e in [ev("r1", 1.0), ev("r2", 2.0), ev("r2", 1.0, 10), ev("r3", 0.5), ev("r4", 0)]) + "\n")
    esc = {"id": "ESC-1", "run_id": "r1", "stage": 6, "reason": "loop_cap", "detail": "d", "opened_at": "2026-03-01T00:00:00Z", "status": "open"}
    write(tmp_path / "docs" / "eos" / "escalations.jsonl", json.dumps(esc) + "\n" + json.dumps({**esc, "status": "resolved"}) + "\n")
    p = run([sys.executable, script("metrics/factory.py"), "--root", tmp_path, "--audit-dir", audit])
    m = json.loads(p.stdout)
    assert m["runs"] == 4 and m["loop_cap_hit_rate"] == 0.25 and m["escalations_by_reason"] == {"loop_cap": 1}
    assert m["cost_usd_total"] == 4.5 and m["shipped_changes"] == 1 and m["cost_per_shipped_change"] == 3.0
