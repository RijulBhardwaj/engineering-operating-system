"""Factory runner tests (scripts/factory/run.py, escalate.py, eos-resume.sh). Offline, stub scripts only."""
import datetime
import json
import subprocess
import sys

import jsonschema
import pytest
import yaml

from conftest import PY, REPO, jsonl, run, write

sys.path.insert(0, str(REPO / "scripts" / "factory"))
import run as runner  # noqa: E402
import escalate  # noqa: E402

FACTORY = REPO / "scripts" / "factory"
RUN_PY = str(FACTORY / "run.py")


def schema(name):
    return json.loads((REPO / "schemas" / name).read_text())


def stages_yaml(tmp_path):
    cfg = {"fix_lane": {"skipped": [1, 2, 3, 4], "optional": [9, 11, 12]},
           "stages": [{"id": n, "name": f"s{n}", "runs": [f"skill:s{n}"], "entry": "x",
                       "exit": [{"cmd": f"stub/chk.py {n}"}]} for n in range(1, 13)]}
    p = tmp_path / "stages.yaml"
    p.write_text(yaml.safe_dump(cfg))
    return p


@pytest.fixture
def env(tmp_path, monkeypatch):
    """Plugin root with a stub exit command, a project root, and a helper to call main()."""
    plugin = tmp_path / "plugin"
    write(plugin / "scripts" / "stub" / "chk.py",
          "import os, sys\nsys.exit(1 if sys.argv[1] in os.environ.get('STUB_FAIL', '').split(',') else 0)\n")
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "a.txt").write_text("x\n")
    sp = stages_yaml(tmp_path)
    monkeypatch.delenv("STUB_FAIL", raising=False)
    monkeypatch.delenv("EOS_AUDIT_DIR", raising=False)

    class E:
        pass
    e = E()
    e.root, e.plugin, e.stages = proj, plugin, sp
    e.state = proj / "docs" / "eos" / "run-state.json"
    e.esc = proj / "docs" / "eos" / "escalations.jsonl"

    def call(*args, stages=True):
        extra = ["--plugin-root", str(plugin)] + (["--stages", str(sp)] if stages else [])
        return runner.main([args[0], "--root", str(proj), *extra, *args[1:]])
    e.call = call
    e.st = lambda: json.loads(e.state.read_text())
    return e


def approve(env, eid, at="2999-01-01T00:00:00Z"):
    rec = {"who": "human", "what": "docs/eos/escalations.jsonl", "artifact_sha256": "a" * 64, "commit": "abcdef1",
           "scope": f"escalation:{eid}", "at": at}
    p = env.root / "docs" / "eos" / "security" / "approvals.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a") as f:
        f.write(json.dumps(rec) + "\n")


def test_init_valid_state_and_refuses_second(env):
    assert env.call("init") == 0
    st = env.st()
    jsonschema.validate(st, schema("run-state.schema.json"))
    assert st["stage"] == 1 and st["stage_status"] == "in_progress" and st["lane"] == "feature"
    assert st["caps"]["max_rounds"] == 3 and st["caps"]["max_iterations"] == 5
    assert env.call("init") == 1


def test_enter_requires_predecessor_passed(env):
    env.call("init")
    assert env.call("enter", "--stage", "3") == 1
    assert env.call("advance") == 0  # 1 -> 2
    assert env.st()["stage"] == 2
    assert env.call("enter", "--stage", "4") == 1


def test_enter_checks_predecessor_freshness(env, monkeypatch):
    env.call("init")
    env.call("advance")
    monkeypatch.setenv("STUB_FAIL", "1")  # stage 1 exit commands no longer pass
    assert env.call("enter", "--stage", "2") == 1


def test_advance_failing_exit_leaves_state_unchanged(env, monkeypatch):
    env.call("init")
    before = env.state.read_text()
    monkeypatch.setenv("STUB_FAIL", "1")
    assert env.call("advance") == 1
    assert env.state.read_text() == before


def test_advance_walks_all_twelve_and_state_validates(env):
    env.call("init")
    for n in range(1, 13):
        assert env.call("advance") == 0, n
        jsonschema.validate(env.st(), schema("run-state.schema.json"))
    st = env.st()
    assert st["stage"] == 12 and st["stage_status"] == "passed"
    assert all(s["status"] == "passed" for s in st["stages"].values())
    assert env.call("advance") == 1


def test_fix_lane_skips_stages(env):
    env.call("init", "--lane", "fix")
    st = env.st()
    for n in (1, 2, 3, 4, 9, 11, 12):
        assert st["stages"][str(n)]["status"] == "skipped_by_lane" and st["stages"][str(n)]["reason"]
    assert st["stage"] == 5
    assert env.call("enter", "--stage", "2") == 1
    for _ in range(4):  # 5,6,7,8 -> 10
        env.call("advance")
    assert env.st()["stage"] == 10
    assert env.call("advance") == 0 and env.st()["stage_status"] == "passed"


def test_fix_lane_needs_adr_keeps_stage_4(env):
    write(env.root / "docs" / "eos" / "features.json", json.dumps({"tasks": [{"id": "T1", "needs_adr": True}]}))
    env.call("init", "--lane", "fix")
    st = env.st()
    assert st["stage"] == 4 and st["stages"]["4"]["status"] == "in_progress"


def test_resume_tree_change_exits_1_naming_stage(env, capsys):
    env.call("init")
    env.call("advance")
    env.call("advance")  # stage 3 in progress
    assert env.call("resume") == 0
    (env.root / "a.txt").write_text("changed\n")
    capsys.readouterr()
    assert env.call("resume") == 1
    msg = capsys.readouterr().err
    assert "TREE_CHANGED" in msg and "stage 3" in msg
    assert env.call("resume", "--accept-tree") == 0
    assert env.call("resume") == 0


def test_resume_after_interruption_at_stage_8(env, capsys):
    env.call("init")
    for _ in range(7):
        env.call("advance")
    capsys.readouterr()
    assert env.st()["stage"] == 8
    assert env.call("resume") == 0
    assert "stage 8" in capsys.readouterr().out
    (env.root / "new.txt").write_text("n\n")  # untracked new file also counts as a tree change
    assert env.call("resume") == 1


def test_resume_ignores_run_state_and_gate_report(env):
    env.call("init")
    (env.root / "gate-report.json").write_text("{}")
    (env.root / "observability").mkdir(exist_ok=True)
    (env.root / "observability" / "x.jsonl").write_text("1")
    assert env.call("resume") == 0


def test_resume_after_escalate_is_not_tree_changed(env):
    env.call("init")
    assert env.call("escalate", "--reason", "manual", "--detail", "needs a human") == 0
    assert env.esc.is_file()
    assert env.call("resume") == 0


def test_resume_wrapper_script(env):
    env.call("init")
    p = run(["bash", REPO / "scripts" / "eos-resume.sh", env.root])
    assert p.returncode == 0 and "stage 1" in p.out
    (env.root / "a.txt").write_text("changed\n")
    p = run(["bash", REPO / "scripts" / "eos-resume.sh", env.root])
    assert p.returncode == 1 and "TREE_CHANGED" in p.out


def test_open_escalation_blocks_advance_until_resolved(env):
    env.call("init")
    assert env.call("escalate", "--reason", "manual", "--detail", "stuck") == 0
    rec = jsonl(env.esc)
    assert len(rec) == 1 and rec[0]["id"] == "ESC-1" and rec[0]["status"] == "open"
    jsonschema.validate(rec[0], schema("escalation.schema.json"))
    st = env.st()
    assert st["open_escalations"] == 1 and st["stage_status"] == "escalated"
    assert env.call("advance") == 1
    assert env.st()["stage"] == 1
    # resolve without approval refuses
    assert env.call("resolve", "--id", "ESC-1") == 1
    approve(env, "ESC-1")
    assert env.call("resolve", "--id", "ESC-1") == 0
    last = jsonl(env.esc)[-1]
    assert last["status"] == "resolved" and "approvals.jsonl" in last["approval_ref"]
    jsonschema.validate(last, schema("escalation.schema.json"))
    assert env.st()["open_escalations"] == 0
    assert env.call("advance") == 0
    assert env.call("resolve", "--id", "ESC-1") == 1  # already resolved


def test_resolve_ignores_approval_for_other_id_or_older_than_open(env):
    env.call("init")
    env.call("escalate", "--reason", "manual", "--detail", "d")
    approve(env, "ESC-2")
    approve(env, "ESC-1", at="2000-01-01T00:00:00Z")
    assert env.call("resolve", "--id", "ESC-1") == 1


def test_escalate_script_cli_prints_id_and_ids_increment(env):
    docs = env.root / "docs" / "eos"
    args = [PY, str(FACTORY / "escalate.py"), "--root", str(env.root), "--stage", "6", "--reason", "loop_cap",
            "--detail", "5 iterations", "--run-id", "run-x"]
    assert run(args).stdout.strip() == "ESC-1"
    assert run(args).stdout.strip() == "ESC-2"
    assert escalate.open_ids(docs) == ["ESC-1", "ESC-2"]
    assert run(args[:-4] + ["--reason", "bogus", "--detail", "d"]).returncode == 2


def test_escalate_emits_audit_event_when_script_present(env, tmp_path):
    audit = tmp_path / "audit"
    write(env.root / "scripts" / "hooks" / "audit_event.py", "")  # not the plugin one; ensure no crash
    p = run([PY, str(FACTORY / "escalate.py"), "--root", str(env.root), "--stage", "3", "--reason", "manual",
             "--detail", "d", "--run-id", "r1"], env={"EOS_AUDIT_DIR": str(audit)})
    assert p.returncode == 0
    hook = REPO / "scripts" / "hooks" / "audit_event.py"
    if hook.is_file():
        ev = [e for f in audit.glob("*.jsonl") for e in jsonl(f)]
        assert any(e.get("event_type") == "escalation_open" for e in ev)


def test_caps_rounds_open_review_rounds_escalation(env):
    env.call("init")
    for _ in range(2):
        assert env.call("caps", "--add-round") == 0
    assert env.call("caps", "--add-round") == 1
    rec = jsonl(env.esc)
    assert rec[0]["reason"] == "review_rounds" and env.st()["stage_status"] == "escalated"
    assert env.call("caps") == 0  # no duplicate escalation
    assert len(jsonl(env.esc)) == 1
    assert env.call("advance") == 1


def test_caps_iterations(env):
    env.call("init", "--cap", "max_iterations=2")
    assert env.call("caps", "--add-iteration") == 0
    assert env.call("caps", "--add-iteration") == 1
    assert jsonl(env.esc)[0]["reason"] == "loop_cap"


def test_caps_wall_clock(env):
    env.call("init")
    st = env.st()
    st["started_at"] = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=7200)).strftime("%Y-%m-%dT%H:%M:%SZ")
    env.state.write_text(json.dumps(st))
    assert env.call("advance") == 1  # cap breach escalates and blocks
    assert jsonl(env.esc)[0]["reason"] == "wall_clock"


def test_caps_cost_from_audit_events(env, tmp_path, monkeypatch):
    env.call("init", "--cap", "max_cost_usd=1")
    rid = env.st()["run_id"]
    audit = tmp_path / "audit"
    write(audit / "a.jsonl", json.dumps({"run_id": rid, "cost_usd": 0.75}) + "\n" + json.dumps({"run_id": rid, "cost_usd": 0.5}) + "\n"
          + json.dumps({"run_id": "other", "cost_usd": 99}) + "\n")
    monkeypatch.setenv("EOS_AUDIT_DIR", str(audit))
    assert env.call("caps") == 1
    assert jsonl(env.esc)[0]["reason"] == "cost"


def test_resolved_cap_escalation_not_reopened_for_same_stage(env):
    env.call("init", "--cap", "max_iterations=1")
    env.call("caps", "--add-iteration")
    approve(env, "ESC-1")
    assert env.call("resolve", "--id", "ESC-1") == 0
    assert env.call("caps") == 0
    assert len(jsonl(env.esc)) == 2  # open + resolved lines only


def test_fail_closed_missing_scripts_with_real_stage_table(env):
    # real stages.yaml against an empty plugin root: every script is absent
    env.call("init", stages=False)
    assert env.call("check", "--json", stages=False) == 1
    assert env.call("advance", stages=False) == 1
    assert env.st()["stage"] == 1 and env.st()["stages"]["1"]["status"] == "in_progress"


def test_unavailable_recorded_in_check_output(env, capsys):
    env.call("init", stages=False)
    capsys.readouterr()
    env.call("check", "--json", stages=False)
    data = json.loads(capsys.readouterr().out)
    assert data["ok"] is False
    assert {r["status"] for r in data["results"]} == {"unavailable"}
    assert all(r["exit"] is None for r in data["results"])


def test_exit_3_skipped_never_passes(env, tmp_path):
    write(env.plugin / "scripts" / "stub" / "skip.py", "import sys\nsys.exit(3)\n")
    cfg = yaml.safe_load(env.stages.read_text())
    cfg["stages"][0]["exit"] = [{"cmd": "stub/skip.py"}]
    env.stages.write_text(yaml.safe_dump(cfg))
    env.call("init")
    assert env.call("advance") == 1


def test_stage_without_exit_commands_fails_closed(env):
    cfg = yaml.safe_load(env.stages.read_text())
    cfg["stages"][0]["exit"] = []
    env.stages.write_text(yaml.safe_dump(cfg))
    env.call("init")
    assert env.call("advance") == 1


def test_builtin_exit_kinds(env):
    docs = env.root / "docs" / "eos"
    write(docs / "adr" / "ADR-0007-x.md", "# ADR\nStatus: Accepted\n")
    write(docs / "adr" / "ADR-0008-y.md", "# ADR\nStatus: Proposed\n")
    assert runner.accepted_adrs(runner.Ctx(_ns(env))) == [7]
    cfg = {"fix_lane": {"skipped": [], "optional": []},
           "stages": [{"id": n, "name": "s", "runs": [], "entry": "", "exit": [{"exists": "v.md"}]} for n in range(1, 13)]}
    cfg["stages"][1]["exit"] = [{"branch": {"exists": "pm.md", "then": [{"exists": "pm.md"}],
                                            "else": [{"contains": {"file": "ship-report.md", "pattern": "no incident"}}]}}]
    cfg["stages"][2]["exit"] = [{"json_prefix": {"file": "gate-report.json", "key": "overall", "prefix": "pass"}}]
    env.stages.write_text(yaml.safe_dump(cfg))
    env.call("init")
    assert env.call("check") == 1
    write(docs / "v.md", "x")
    assert env.call("check") == 0
    assert env.call("check", "--stage", "2") == 1
    write(docs / "ship-report.md", "There was No incident.")
    assert env.call("check", "--stage", "2") == 0
    write(docs / "gate-report.json", json.dumps({"overall": "passed"}))
    assert env.call("check", "--stage", "3") == 0
    write(docs / "gate-report.json", json.dumps({"overall": "failed"}))
    assert env.call("check", "--stage", "3") == 1


def _ns(env):
    import argparse
    return argparse.Namespace(root=str(env.root), docs=None, json=False, plugin_root=str(env.plugin), stages=str(env.stages))


def test_status_and_commands_without_state(env, capsys):
    assert env.call("status") == 1
    env.call("init")
    capsys.readouterr()
    assert env.call("status", "--json") == 0
    d = json.loads(capsys.readouterr().out)
    assert d["stage"] == 1 and d["open_escalations"] == [] and "stage 1" in d["next"]


def test_real_stage_table_is_consistent():
    cfg = yaml.safe_load((FACTORY / "stages.yaml").read_text())
    assert [s["id"] for s in cfg["stages"]] == list(range(1, 13))
    assert all(s["exit"] and s["runs"] for s in cfg["stages"])
    assert set(cfg["role_agents"]) == {"goldfish", "elephant", "threat", "sre"}


def test_walk_requires_dry_run(env, tmp_path):
    w = write(tmp_path / "walk.json", json.dumps({"steps": []}))
    assert env.call("walk", "--walk", str(w)) == 2


def test_walk_dry_run_replays_recorded_outputs(env, tmp_path):
    (env.plugin / "examples" / "sample-app").mkdir(parents=True)
    (env.plugin / "examples" / "sample-app" / "app.txt").write_text("app\n")
    rec = tmp_path / "rec"
    write(rec / "prd.md", "prd")
    write(tmp_path / "walk.json", json.dumps({"steps": [
        {"stage": 1, "copy": [["rec/prd.md", "docs/eos/PRD.md"]], "run": ["python3 -c pass"]}]}))
    wd = tmp_path / "wd"
    assert env.call("walk", "--walk", str(tmp_path / "walk.json"), "--dry-run", "--workdir", str(wd), "--keep") == 0
    res = json.loads((wd / "walk-result.json").read_text())
    assert res["passed"] is True and len(res["stages"]) == 12
    assert (wd / "docs" / "eos" / "PRD.md").read_text() == "prd"
    st = json.loads((wd / "docs" / "eos" / "run-state.json").read_text())
    assert st["stage"] == 12 and st["stage_status"] == "passed"


def test_walk_fails_when_a_stage_fails(env, tmp_path, monkeypatch):
    (env.plugin / "examples" / "sample-app").mkdir(parents=True)
    write(tmp_path / "walk.json", json.dumps({"steps": []}))
    monkeypatch.setenv("STUB_FAIL", "4")
    wd = tmp_path / "wd"
    assert env.call("walk", "--walk", str(tmp_path / "walk.json"), "--dry-run", "--workdir", str(wd), "--keep") == 1
    res = json.loads((wd / "walk-result.json").read_text())
    assert res["passed"] is False and res["stages"][-1]["stage"] == 4 and res["stages"][-1]["advance_exit"] == 1


def test_walk_missing_recorded_file_and_path_escape(env, tmp_path):
    (env.plugin / "examples" / "sample-app").mkdir(parents=True)
    write(tmp_path / "walk.json", json.dumps({"steps": [{"stage": 1, "copy": [["nope.md", "docs/x.md"]]}]}))
    assert env.call("walk", "--walk", str(tmp_path / "walk.json"), "--dry-run", "--workdir", str(tmp_path / "w1")) == 1
    write(tmp_path / "walk2.json", json.dumps({"steps": [{"stage": 1, "copy": [["walk.json", "../../evil"]]}]}))
    assert env.call("walk", "--walk", str(tmp_path / "walk2.json"), "--dry-run", "--workdir", str(tmp_path / "w2")) == 2


def test_cli_subprocess_smoke(env):
    p = subprocess.run([PY, RUN_PY, "init", "--root", str(env.root), "--plugin-root", str(env.plugin),
                        "--stages", str(env.stages)], capture_output=True, text=True)
    assert p.returncode == 0
    assert subprocess.run([PY, RUN_PY, "bogus"], capture_output=True).returncode == 2
