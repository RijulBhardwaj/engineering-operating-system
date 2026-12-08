import json
import time

from conftest import PY, jsonl, run, script, write

LOOP = script("loops/build-fix-loop.sh")
SPEC = script("loops/spec-review-loop.sh")
VERDICT = script("gate/verdict.py")


def loop(args, audit, **kw):
    return run([LOOP, *args, "--audit-dir", audit], **kw)


def events(audit):
    out = []
    for f in sorted(audit.glob("*.jsonl")):
        out += jsonl(f)
    return out


def test_oscillation_a_b_a_b_exit_15(tmp_path):
    w = tmp_path / "w"
    write(w / "n", "0\n")
    # failure text alternates A, B, A, B; the fix changes the tree every time
    cmd = 'if [ $(( $(cat n) % 2 )) = 0 ]; then echo "error alpha"; else echo "error beta"; fi; exit 1'
    p = loop(["--cmd", cmd, "--fix-cmd", "echo $(( $(cat n) + 1 )) > n", "--workdir", w, "--max", "9"], tmp_path / "a")
    assert p.returncode == 15, p.out
    ev = events(tmp_path / "a")
    assert len(ev) == 3 and ev[-1]["details"]["outcome"] == "oscillation"


def test_wall_clock_exit_13(tmp_path):
    w = tmp_path / "w"
    write(w / "n", "0\n")
    cmd = 'sleep 2; echo "error $(cat n)"; exit 1'
    p = loop(["--cmd", cmd, "--fix-cmd", "echo $(( $(cat n) + 1 )) > n", "--workdir", w, "--max-seconds", "1"], tmp_path / "a")
    assert p.returncode == 13, p.out
    assert events(tmp_path / "a")[-1]["details"]["outcome"] == "wall_clock"


def test_wall_clock_persists_across_single_step_calls(tmp_path):
    w = tmp_path / "w"
    write(w / "n", "0\n")
    a = tmp_path / "a"
    args = ["--cmd", 'echo "error $(cat n)"; exit 1', "--workdir", w, "--max-seconds", "2", "--max", "9"]
    assert loop(args, a).returncode == 1
    run(["bash", "-c", "echo 1 > n"], cwd=w)
    time.sleep(2.2)
    p = loop(args, a)
    assert p.returncode == 13 and "before the next iteration" in p.out


def test_cost_cap_exit_14_from_canned_audit_events(tmp_path):
    w = tmp_path / "w"
    write(w / "n", "0\n")
    a = tmp_path / "a"
    write(a / "2026-01-01.jsonl", "\n".join(json.dumps(
        {"timestamp": "2026-01-01T00:00:00Z", "actor": "x", "event_type": "model_call", "status": "passed",
         "run_id": rid, "cost_usd": c}) for rid, c in (("run-A", 1.5), ("run-A", 2.0), ("run-B", 99))) + "\n")
    cmd = 'echo "error $(cat n)"; exit 1'
    fix = "echo $(( $(cat n) + 1 )) > n"
    p = loop(["--cmd", cmd, "--fix-cmd", fix, "--workdir", w, "--run-id", "run-A", "--max-cost", "3"], a)
    assert p.returncode == 14, p.out
    # the same canned events do not trip a different run id
    write(w / "n", "0\n")
    p = loop(["--cmd", cmd, "--fix-cmd", fix, "--workdir", w, "--run-id", "run-C", "--max-cost", "3", "--max", "2"], a)
    assert p.returncode == 10, p.out


def test_reset_is_logged(tmp_path):
    a = tmp_path / "a"
    loop(["--cmd", "true", "--reset"], a)
    ev = events(a)
    assert [e["event_type"] for e in ev] == ["loop_reset", "build_fix_iteration"]


def test_events_are_chained_and_carry_run_id(tmp_path):
    a = tmp_path / "a"
    loop(["--cmd", "true", "--reset", "--run-id", "run-X"], a)
    assert all(e["run_id"] == "run-X" for e in events(a))
    f = next(a.glob("*.jsonl"))
    assert run([PY, script("hooks/audit_event.py"), "--verify", f]).returncode == 0


def test_usage_errors_for_new_flags(tmp_path):
    assert loop(["--cmd", "true", "--max-seconds", "x"], tmp_path / "a").returncode == 2
    assert loop(["--cmd", "true", "--max-cost", "-1"], tmp_path / "a").returncode == 2


def stub_escalate(tmp_path):
    s = tmp_path / "esc.py"
    log = tmp_path / "esc.log"
    write(s, f"import sys\nopen({str(log)!r}, 'a').write(' '.join(sys.argv[1:]) + '\\n')\n")
    return s, log


def test_loop_exit_calls_escalate_only_with_run_id(tmp_path):
    esc, log = stub_escalate(tmp_path)
    w = tmp_path / "w"
    write(w / "n", "0\n")
    base = ["--cmd", 'echo "error $(cat n)"; exit 1', "--fix-cmd", "echo $(( $(cat n) + 1 )) > n", "--max", "2", "--workdir", w]
    assert loop(base, tmp_path / "a", env={"EOS_ESCALATE": str(esc)}).returncode == 10
    assert not log.exists()
    write(w / "n", "0\n")
    assert loop(base + ["--run-id", "run-1"], tmp_path / "b", env={"EOS_ESCALATE": str(esc)}).returncode == 10
    assert "--reason loop_cap" in log.read_text() and "--stage 6" in log.read_text()


# ---- spec-review-loop (uses real verdict.py)
def spec_proj(tmp_path):
    p = tmp_path / "p"
    write(p / "docs/eos/design.md", "# Design\n")
    write(p / "rubric.md", "r\n")
    return p


def vwrite(p, role, verdict):
    reply = json.dumps({"verdict": verdict, "findings": []})
    return run([PY, VERDICT, "--root", p, "write", "--artifact", "docs/eos/design.md", "--role", role,
                "--rubric", "rubric.md", "--audit-dir", str(p / "au")], input=reply)


def spec(p, env=None, *extra):
    return run([SPEC, "--root", p, "--artifact", "docs/eos/design.md", "--audit-dir", str(p / "au"), *extra], env=env)


def test_spec_loop_continue_then_cap_opens_escalation(tmp_path):
    esc, log = stub_escalate(tmp_path)
    p = spec_proj(tmp_path)
    env = {"EOS_ESCALATE": str(esc)}
    for _ in range(2):
        vwrite(p, "goldfish", "REVISE")
        assert spec(p, env, "--require", "goldfish").returncode == 1
    assert (p / "docs/eos/.spec-loop.state").exists()
    vwrite(p, "goldfish", "REVISE")
    r = spec(p, env, "--require", "goldfish")
    assert r.returncode == 10, r.out
    assert "--reason review_rounds" in log.read_text()
    assert not (p / "docs/eos/.spec-loop.state").exists()


def test_spec_loop_pass_clears_state(tmp_path):
    p = spec_proj(tmp_path)
    vwrite(p, "goldfish", "REVISE")
    assert spec(p, None, "--require", "goldfish").returncode == 1
    vwrite(p, "goldfish", "APPROVED")
    assert spec(p, None, "--require", "goldfish").returncode == 0
    assert not (p / "docs/eos/.spec-loop.state").exists()


def test_spec_loop_usage(tmp_path):
    assert run([SPEC]).returncode == 2
    assert run([SPEC, "-h"]).returncode == 0
