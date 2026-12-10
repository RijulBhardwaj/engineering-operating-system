"""REQ-3 trace.py, REQ-4 duplicate frontmatter keys, REQ-5 fresh-review.sh."""
import os
import stat

from conftest import PY, run, script, write


def trace(root):
    return run([PY, script("validate/trace_tests.py"), "--root", root])


def test_trace_passes_when_every_req_has_task_and_test(tmp_path):
    write(tmp_path / "docs/eos/PRD.md", "REQ-1 WHEN a THE SYSTEM SHALL b\nREQ-10 WHEN c THE SYSTEM SHALL d\n")
    write(tmp_path / "docs/eos/tasks.md", "- T1 (REQ-1)\n- T2 (REQ-10)\n")
    write(tmp_path / "tests/test_a.py", "# REQ-1\n")
    write(tmp_path / "docs/eos/test-plan.md", "REQ-10 covered\n")
    p = trace(tmp_path)
    assert p.returncode == 0, p.out


def test_trace_req1_not_satisfied_by_req10(tmp_path):
    write(tmp_path / "docs/eos/PRD.md", "REQ-1\nREQ-10\n")
    write(tmp_path / "docs/eos/tasks.md", "REQ-10\n")
    write(tmp_path / "docs/eos/test-plan.md", "REQ-10\n")
    p = trace(tmp_path)
    assert p.returncode == 1 and "REQ-1: not referenced in tasks.md or tests/test-plan" in p.out


def test_trace_flags_orphans_and_missing_prd(tmp_path):
    write(tmp_path / "docs/eos/PRD.md", "REQ-1\n")
    write(tmp_path / "docs/eos/tasks.md", "REQ-1 REQ-7\n")
    write(tmp_path / "src/widget.test.ts", "// REQ-1\n")
    p = trace(tmp_path)
    assert p.returncode == 1 and "REQ-7" in p.out and "orphan" in p.out
    assert trace(tmp_path / "nothing").returncode == 1


def test_skills_lint_rejects_duplicate_key(root):
    write(root / "skills/dup/SKILL.md", "---\nname: dup\ndescription: Dup skill. Use when the user asks to test duplicate keys.\n"
          "allowed-tools: Read\nallowed-tools: Read Write\n---\n# Dup\n")
    p = run([PY, script("validate/skills_lint.py"), "--root", root])
    assert p.returncode == 1 and "duplicate key 'allowed-tools'" in p.out


def stub(tmp_path, body):
    b = tmp_path / "bin" / "claude"
    write(b, "#!/usr/bin/env bash\n" + body)
    b.chmod(b.stat().st_mode | stat.S_IEXEC)
    return b


def fresh(design, out, claude_bin):
    return run(["bash", script("goldfish/fresh-review.sh"), design, out], env={"CLAUDE_BIN": str(claude_bin)})


def test_fresh_review_records_rounds_and_isolates(tmp_path):
    design = write(tmp_path / "proj/docs/eos/design.md", "# Design\n")
    write(tmp_path / "proj/CLAUDE.md", "secret project context\n")
    log = tmp_path / "seen.txt"
    b = stub(tmp_path, f'ls -A > "{log}"; printf "%s\\n" "$@" >> "{log}"; echo "VERDICT: REVISE"; echo "1. [blocking] x"\n')
    out = tmp_path / "proj/docs/eos/goldfish-review.md"
    p = fresh(design, out, b)
    assert p.returncode == 0 and "VERDICT: REVISE (round 1" in p.stdout, p.out
    seen = log.read_text()
    assert seen.splitlines()[0] == "design.md" and "CLAUDE.md" not in seen  # only the design in reach
    for flag in ("--tools", "--setting-sources", "--strict-mcp-config", "--no-session-persistence", "--max-budget-usd"):
        assert flag in seen
    assert fresh(design, out, b).returncode == 0
    text = out.read_text()
    assert "## Round 1 (fresh session" in text and "## Round 2 (fresh session" in text


def test_fresh_review_without_cli_exits_3(tmp_path):
    design = write(tmp_path / "d.md", "x\n")
    p = fresh(design, tmp_path / "o.md", tmp_path / "missing-claude")
    assert p.returncode == 3 and "fall back" in p.out.lower()


def test_fresh_review_cli_failure_exits_3_and_cleans_up(tmp_path):
    design = write(tmp_path / "d.md", "x\n")
    marker = tmp_path / "wd.txt"
    b = stub(tmp_path, f'pwd > "{marker}"; echo "not logged in" >&2; exit 1\n')
    p = fresh(design, tmp_path / "o.md", b)
    assert p.returncode == 3 and "subagent goldfish" in p.out
    assert not os.path.exists(marker.read_text().strip())  # temp dir removed


def test_fresh_review_no_verdict_exits_1(tmp_path):
    design = write(tmp_path / "d.md", "x\n")
    p = fresh(design, tmp_path / "o.md", stub(tmp_path, 'echo "looks fine"\n'))
    assert p.returncode == 1 and "Round 1" in (tmp_path / "o.md").read_text()


def test_fresh_review_json_result_records_cost(tmp_path):
    design = write(tmp_path / "d.md", "x\n")
    audit = tmp_path / "audit"
    body = ('printf "%s\\n" "$@" > "' + str(tmp_path / "args.txt") + '"\n'
            'echo \'{"type":"result","result":"VERDICT: APPROVED\\n1. [non-blocking] ok","total_cost_usd":0.42}\'\n')
    p = run(["bash", script("goldfish/fresh-review.sh"), design, tmp_path / "o.md"],
            env={"CLAUDE_BIN": str(stub(tmp_path, body)), "EOS_AUDIT_DIR": str(audit), "EOS_RUN_ID": "run-7"})
    assert p.returncode == 0 and "VERDICT: APPROVED (round 1" in p.stdout, p.out
    args = (tmp_path / "args.txt").read_text().splitlines()
    assert args[args.index("--model") + 1] == "opus" and args[args.index("--output-format") + 1] == "json"
    text = (tmp_path / "o.md").read_text()
    assert "## Round 1 (fresh session, model opus, cost USD 0.42)" in text and "VERDICT: APPROVED" in text
    assert '"type":"result"' not in text  # the answer, not the raw JSON
    import json
    events = [json.loads(line) for f in audit.glob("*.jsonl") for line in f.read_text().splitlines()]
    assert len(events) == 1 and events[0]["cost_usd"] == 0.42 and events[0]["run_id"] == "run-7", events
