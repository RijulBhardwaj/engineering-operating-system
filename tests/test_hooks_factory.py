import hashlib
import json

import jsonschema
import pytest

from conftest import PY, REPO, jsonl, run, script, write

AUDIT = script("hooks/audit_event.py")
GUARD = script("hooks/pretool_guard.py")
CONFIG = script("hooks/config_change.py")
STOP = script("hooks/stop_gate_rerun.py")
SUBSTOP = script("hooks/subagent_stop.py")
SCHEMA = json.loads((REPO / "schemas/audit-event.schema.json").read_text())


def hook(path, payload, proj, args=(), env=None):
    audit = proj / "au"
    return run([PY, path, *args], input=json.dumps(payload),
               env={"CLAUDE_PROJECT_DIR": str(proj), "EOS_AUDIT_DIR": str(audit), "EOS_RUN_ID": "", **(env or {})})


def events(proj):
    out = []
    for f in sorted((proj / "au").glob("*.jsonl")):
        out += jsonl(f)
    return out


# ---- audit chain
def emit(d, n):
    for i in range(n):
        assert run([PY, AUDIT, "--dir", d, "--type", "t", "--status", "passed", "--details", json.dumps({"i": i})]).returncode == 0
    return next(d.glob("*.jsonl"))


def test_chain_of_5_verifies(tmp_path):
    f = emit(tmp_path, 5)
    evs = jsonl(f)
    assert evs[0]["prev_hash"] == "0" * 64 and all(len(e["prev_hash"]) == 64 for e in evs)
    p = run([PY, AUDIT, "--verify", f])
    assert p.returncode == 0, p.out


def test_deleting_line_3_names_line_4(tmp_path):
    f = emit(tmp_path, 5)
    lines = f.read_text().splitlines()
    del lines[2]
    f.write_text("\n".join(lines) + "\n")
    p = run([PY, AUDIT, "--verify", f])
    assert p.returncode == 1 and "line 3" in p.out          # the line now at position 3 no longer follows its predecessor


def test_editing_a_line_breaks_next_line(tmp_path):
    f = emit(tmp_path, 4)
    lines = f.read_text().splitlines()
    lines[1] = lines[1].replace('"i": 1', '"i": 9')
    f.write_text("\n".join(lines) + "\n")
    p = run([PY, AUDIT, "--verify", f])
    assert p.returncode == 1 and "line 3" in p.out


def test_legacy_lines_without_prev_hash_accepted_before_chain(tmp_path):
    f = tmp_path / "2026-01-01.jsonl"
    legacy = json.dumps({"timestamp": "2026-01-01T00:00:00Z", "actor": "a", "event_type": "t", "status": "passed"})
    f.write_text(legacy + "\n" + legacy + "\n")
    assert run([PY, AUDIT, "--verify", f]).returncode == 0
    run([PY, AUDIT, "--dir", tmp_path, "--type", "t", "--status", "passed"])      # appends to today's file, not this one
    g = tmp_path / "chain.jsonl"
    g.write_text(legacy + "\n")
    # chained line appended after a legacy line, then a legacy line after it must fail
    from_cli = run([PY, AUDIT, "--dir", tmp_path, "--type", "u", "--status", "passed"])
    assert from_cli.returncode == 0
    h = hashlib.sha256(legacy.encode()).hexdigest()
    chained = json.dumps({"timestamp": "2026-01-01T00:00:00Z", "actor": "a", "event_type": "t", "status": "passed", "prev_hash": h})
    g.write_text(legacy + "\n" + chained + "\n")
    assert run([PY, AUDIT, "--verify", g]).returncode == 0
    g.write_text(legacy + "\n" + chained + "\n" + legacy + "\n")
    p = run([PY, AUDIT, "--verify", g])
    assert p.returncode == 1 and "line 3" in p.out


def test_new_fields_validate_against_schema(tmp_path):
    p = run([PY, AUDIT, "--dir", tmp_path, "--type", "x", "--status", "passed", "--tool", "Bash",
             "--permission-decision", "deny", "--approver", "h", "--approval-ref", "r", "--artifact-path", "a",
             "--artifact-sha256", "a" * 64, "--reply-sha256", "b" * 64, "--model", "m", "--tokens", '{"input": 1, "output": 2}',
             "--cost-usd", "0.5", "--redacted", "--run-id", "run-1", "--stage", "3", "--agent-id", "i",
             "--agent-type", "t", "--parent-session-id", "s", "--escalation-id", "ESC-1"])
    assert p.returncode == 0, p.out
    (ev,) = jsonl(next(tmp_path.glob("*.jsonl")))
    jsonschema.validate(ev, SCHEMA, format_checker=jsonschema.FormatChecker())
    assert ev["cost_usd"] == 0.5 and ev["stage"] == 3 and ev["redacted"] is True


def test_concurrent_appends_keep_chain(tmp_path):
    import subprocess
    ps = [subprocess.Popen([PY, AUDIT, "--dir", str(tmp_path), "--type", "t", "--status", "passed"],
                           stdout=subprocess.DEVNULL) for _ in range(8)]
    for p in ps:
        p.wait()
    assert run([PY, AUDIT, "--verify", next(tmp_path.glob("*.jsonl"))]).returncode == 0


# ---- pretool_guard
@pytest.mark.parametrize("tool,ti,rc", [
    ("Write", {"file_path": ".claude/settings.json", "content": "{}"}, 2),
    ("Edit", {"file_path": "{P}/.github/workflows/ci.yml", "new_string": "x"}, 2),
    ("Write", {"file_path": "scripts/gate/run.sh", "content": "x"}, 2),
    ("Write", {"file_path": "docs/eos/security/approvals.jsonl", "content": "x"}, 2),
    ("Write", {"file_path": "docs/eos/verdicts/a.goldfish.1.json", "content": "x"}, 2),
    ("Write", {"file_path": "src/x.py", "content": "print(1)\n"}, 0),
    ("Write", {"file_path": "/elsewhere/.claude/settings.json", "content": "x"}, 0),
    ("Write", {"file_path": "src/x.py", "content": "k = '" + "AKIA" + "ABCDEFGHIJKLMNOP" + "'"}, 2),
    ("Write", {"file_path": "src/x.py", "content": "-----BEGIN " + "RSA PRIVATE KEY-----"}, 2),
    ("Edit", {"file_path": "src/x.py", "new_string": "password = '" + "hunter2hunter2hunter2" + "'"}, 2),
    ("MultiEdit", {"file_path": "src/x.py", "edits": [{"new_string": "ok"}, {"new_string": "ghp_" + "a" * 36}]}, 2),
    ("Bash", {"command": "echo '{}' > .claude/settings.json"}, 2),
    ("Bash", {"command": "sed -i s/a/b/ scripts/gate/run.sh"}, 2),
    ("Bash", {"command": "cat .claude/settings.json"}, 0),
    ("Bash", {"command": "pytest -q"}, 0),
])
def test_pretool_guard(tmp_path, tool, ti, rc):
    ti = {k: v.replace("{P}", str(tmp_path)) if isinstance(v, str) else v for k, v in ti.items()}
    p = hook(GUARD, {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": ti, "cwd": str(tmp_path)}, tmp_path)
    assert p.returncode == rc, p.out
    if rc == 2:
        assert "blocked" in p.stderr
        ev = events(tmp_path)[-1]
        assert ev["event_type"] == "pretool_guard" and ev["permission_decision"] == "deny"
        jsonschema.validate(ev, SCHEMA)
    else:
        assert not events(tmp_path)


def test_pretool_guard_garbage_stdin_allows(tmp_path):
    p = run([PY, GUARD], input="not json", env={"CLAUDE_PROJECT_DIR": str(tmp_path)})
    assert p.returncode == 0


# ---- config_change
def test_config_change_blocks_without_approval_and_allows_with(tmp_path):
    cfg = write(tmp_path / ".claude/settings.json", '{"permissions": {}}\n')
    payload = {"hook_event_name": "ConfigChange", "source": "project_settings", "file_path": str(cfg)}
    p = hook(CONFIG, payload, tmp_path)
    assert p.returncode == 2 and "permission-change" in p.stderr
    digest = hashlib.sha256(cfg.read_bytes()).hexdigest()
    rec = {"who": "h", "what": ".claude/settings.json", "artifact_sha256": digest, "commit": "abc1234",
           "scope": "permission-change", "at": "2026-01-01T00:00:00Z"}
    write(tmp_path / "docs/eos/security/approvals.jsonl", json.dumps(rec) + "\n")
    assert hook(CONFIG, payload, tmp_path).returncode == 0
    cfg.write_text('{"permissions": {"allow": ["Bash"]}}\n')               # changed after approval
    assert hook(CONFIG, payload, tmp_path).returncode == 2


def test_config_change_without_file_blocks(tmp_path):
    assert hook(CONFIG, {"source": "user_settings"}, tmp_path).returncode == 2


# ---- stop_gate
def stop(tmp_path, cmd, sid="s1", extra=()):
    return hook(STOP, {"hook_event_name": "Stop", "session_id": sid}, tmp_path, args=["--cmd", cmd, *extra])


def test_stop_gate_blocks_below_cap_then_allows(tmp_path):
    for i in range(1, 4):
        p = stop(tmp_path, "echo 'FAILED test_x'; exit 1", extra=["--max", "3"])
        assert p.returncode == 2 and f"block {i}/3" in p.stderr and "FAILED test_x" in p.stderr
    p = stop(tmp_path, "exit 1", extra=["--max", "3"])
    assert p.returncode == 0 and "allowing stop" in p.stderr
    assert events(tmp_path)[-1]["event_type"] == "stop_gate_cap"
    assert stop(tmp_path, "exit 1", extra=["--max", "3"]).returncode == 2        # counter was reset


def test_stop_gate_pass_resets_counter(tmp_path):
    assert stop(tmp_path, "exit 1").returncode == 2
    assert stop(tmp_path, "exit 0").returncode == 0
    counts = json.loads((tmp_path / "au/stop-gate.counts.json").read_text())
    assert "s1" not in counts


def test_stop_gate_counts_per_session_and_tolerates_skip_or_usage(tmp_path):
    assert stop(tmp_path, "exit 1", sid="a", extra=["--max", "1"]).returncode == 2
    assert stop(tmp_path, "exit 1", sid="b", extra=["--max", "1"]).returncode == 2
    assert stop(tmp_path, "exit 3").returncode == 0
    assert stop(tmp_path, "exit 2").returncode == 0


def test_task_completed_uses_same_gate(tmp_path):
    p = hook(STOP, {"hook_event_name": "TaskCompleted", "session_id": "t"}, tmp_path, args=["--cmd", "exit 1"])
    assert p.returncode == 2


# ---- subagent_stop
def test_subagent_stop_writes_chained_event_with_reply_hash(tmp_path):
    reply = "VERDICT text"
    payload = {"hook_event_name": "SubagentStop", "session_id": "sess-1", "agent_id": "ag-1",
               "agent_type": "design-goldfish", "last_assistant_message": reply}
    for _ in range(2):
        assert hook(SUBSTOP, payload, tmp_path).returncode == 0
    evs = events(tmp_path)
    assert len(evs) == 2
    e = evs[-1]
    jsonschema.validate(e, SCHEMA, format_checker=jsonschema.FormatChecker())
    assert (e["event_type"], e["agent_id"], e["agent_type"], e["parent_session_id"]) == ("subagent_stop", "ag-1", "design-goldfish", "sess-1")
    assert e["reply_sha256"] == hashlib.sha256(reply.encode()).hexdigest()
    assert run([PY, AUDIT, "--verify", next((tmp_path / "au").glob("*.jsonl"))]).returncode == 0


def test_subagent_stop_reads_transcript_fallback_and_never_blocks(tmp_path):
    tr = write(tmp_path / "t.jsonl", json.dumps({"message": {"role": "assistant", "content": [{"type": "text", "text": "hello"}]}}) + "\n")
    p = hook(SUBSTOP, {"session_id": "s", "agent_id": "a", "agent_type": "design-elephant", "agent_transcript_path": str(tr)}, tmp_path)
    assert p.returncode == 0
    assert events(tmp_path)[-1]["reply_sha256"] == hashlib.sha256(b"hello").hexdigest()
    p = hook(SUBSTOP, {"session_id": "s"}, tmp_path)
    assert p.returncode == 0 and "reply_sha256" not in events(tmp_path)[-1]
    assert run([PY, SUBSTOP], input="garbage", env={"CLAUDE_PROJECT_DIR": str(tmp_path)}).returncode == 0


def test_hook_event_feeds_verdict_attestation(tmp_path):
    """End to end: SubagentStop hook event -> verdict.py write attests it."""
    proj = tmp_path / "p"
    write(proj / "docs/eos/design.md", "# D\n")
    write(proj / "rubric.md", "r\n")
    reply = json.dumps({"verdict": "APPROVED", "findings": []})
    hook(SUBSTOP, {"session_id": "main", "agent_id": "ag", "agent_type": "design-goldfish", "last_assistant_message": reply}, proj)
    p = run([PY, script("gate/verdict.py"), "--root", proj, "write", "--artifact", "docs/eos/design.md", "--role", "goldfish",
             "--rubric", "rubric.md", "--audit-dir", str(proj / "au")], input=reply)
    assert p.returncode == 0, p.out
    v = json.loads(next((proj / "docs/eos/verdicts").glob("*.json")).read_text())
    assert v["attestation"] == "audit" and v["reviewer_id"] == "ag" and v["author"] == "main"


# ---- example hooks file
def test_enforce_example_is_valid_and_commands_exist():
    d = json.loads((REPO / "hooks/enforce.hooks.example.json").read_text())
    names = set(d["hooks"])
    assert {"PreToolUse", "ConfigChange", "Stop", "TaskCompleted", "SubagentStop"} <= names
    for entries in d["hooks"].values():
        for e in entries:
            for h in e["hooks"]:
                cmd = h["command"]
                rel = cmd.split("${CLAUDE_PLUGIN_ROOT}/")[1].split('"')[0]
                assert (REPO / rel).is_file(), cmd
    assert "enforce" not in (REPO / "hooks/hooks.json").read_text()
