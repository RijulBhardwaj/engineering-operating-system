"""v1.2: agents-lint (REQ-1), round counter (REQ-3), gate completeness (REQ-4), policies-lint (REQ-7)."""
import json
import pathlib
import shutil

from conftest import PY, REPO, jsonl, run, script, write

AGENT = "---\nname: {n}\ndescription: Reviews things carefully for the factory. Use when stage 8 needs a reviewer.\ntools: {t}\nmodel: {m}\n---\n# {n}\n"


def agents_root(tmp_path, **over):
    r = tmp_path / "r"
    write(r / ".claude/agents/rev.md", AGENT.format(n=over.get("n", "rev"), t=over.get("t", "Read, Grep"), m=over.get("m", "sonnet")))
    write(r / ".claude-plugin/plugin.json", json.dumps({"agents": ["./.claude/agents/rev.md"]}))
    (r / "skills/eos-review").mkdir(parents=True)
    write(r / "registry/factory-catalog.yaml", "stages:\n  - id: review\n    eos_skills: [eos-review]\n    eos_agents: [rev]\n"
          "    external:\n      - {name: x, licence: MIT, licence_verified: true}\n")
    return r


def lint(r, which="agents_lint.py"):
    return run([PY, script(f"validate/{which}"), "--root", r])


def test_agents_lint_real_repo_passes():
    p = lint(REPO)
    assert p.returncode == 0, p.out


def test_agents_lint_good_fixture(tmp_path):
    assert lint(agents_root(tmp_path)).returncode == 0


def test_agents_lint_rejects_agent_tool_bad_model_name_mismatch(tmp_path):
    for over, msg in [({"t": "Read, Agent"}, "never spawn"), ({"m": "gpt"}, "not in"), ({"n": "other"}, "!= file name")]:
        r = agents_root(tmp_path / msg.replace(" ", "_"), **over)
        p = lint(r)
        assert p.returncode == 1 and msg in p.out, (over, p.out)


def test_agents_lint_no_frontmatter_and_unlisted_and_catalog_gaps(tmp_path):
    r = agents_root(tmp_path)
    write(r / ".claude/agents/bare.md", "# Bare\nno frontmatter\n")
    write(r / "registry/factory-catalog.yaml", "stages:\n  - id: s\n    eos_skills: [nope]\n    eos_agents: [ghost]\n  - id: t\n    eos_agents: []\n")
    out = lint(r).out
    for msg in ["bare.md: missing or invalid YAML frontmatter", "agent bare exists but is not listed", "agent 'ghost' does not exist",
                "skill 'nope' does not exist", "catalog:t: no eos_agents"]:
        assert msg in out, (msg, out)


def test_policies_lint_real_repo_passes():
    p = lint(REPO, "policies_lint.py")
    assert p.returncode == 0, p.out


def test_policies_lint_catches_missing_long_digest_and_owner_text(tmp_path):
    r = tmp_path / "r"
    shutil.copytree(REPO / "policies", r / "policies")
    write(r / "README.md", "# x\n## Prerequisites\n")
    (r / "policies/model-routing.md").unlink()
    write(r / "policies/DIGEST.md", "x\n" * 81)
    write(r / "skills/a/SKILL.md", "see C:\\\\Coding Projects\\\\x\n")
    out = lint(r, "policies_lint.py").out
    assert "model-routing.md: missing" in out and "DIGEST.md: 81 lines" in out and "skills/a/SKILL.md:1" in out
    write(r / "README.md", "# x\n")
    assert "Prerequisites" in lint(r, "policies_lint.py").out


def counter(d, *a):
    return run(["bash", script("loops/round-counter.sh"), *a, "--dir", d / "rounds"])


def test_round_counter_caps_and_logs(tmp_path):
    for i in (1, 2, 3):
        p = counter(tmp_path, "goldfish")
        assert p.returncode == 0 and f"round {i}/3" in p.stdout
    p = counter(tmp_path, "goldfish")
    assert p.returncode == 10 and "exceeds cap" in p.stderr
    assert counter(tmp_path, "goldfish", "--reset").returncode == 0
    assert counter(tmp_path, "goldfish", "--cap", "1").returncode == 0
    assert counter(tmp_path, "goldfish", "--cap", "1").returncode == 10
    events = [e["event"] for e in jsonl(tmp_path / "audit/rounds.jsonl")]
    assert events.count("cap_exceeded") == 2 and "reset" in events
    assert counter(tmp_path, "bad name!").returncode == 2
    assert counter(tmp_path, "g", "--cap", "0").returncode == 2


def test_gate_reports_skipped_and_incomplete(sample, tmp_path):
    rep = tmp_path / "rep.json"
    # A PATH without the optional scanners, whatever is installed on this machine.
    hide = {"semgrep", "bandit", "pip-audit", "gitleaks", "npm"}
    shadow = tmp_path / "bin"
    shadow.mkdir()
    for d in ("/usr/local/bin", "/usr/bin", "/bin"):
        for f in sorted(pathlib.Path(d).iterdir()) if pathlib.Path(d).is_dir() else []:
            if f.name not in hide and not (shadow / f.name).is_symlink():
                (shadow / f.name).symlink_to(f)
    env = {"PATH": str(shadow)}
    run(["bash", script("gate/run.sh"), sample, "--report", rep], env=env)
    data = json.loads(rep.read_text())
    assert data["complete"] is False and data["skipped"], data
    assert all(s["status"] != "passed" for s in data["steps"] if s["name"] in data["skipped"])
    assert any("SAST" in s for s in data["skipped"])


def test_stop_hook_warns_on_incomplete_gate(tmp_path):
    p = tmp_path / "p"
    write(p / "docs/eos/tasks.md", "x\n")
    write(p / "docs/eos/gate-report.json", json.dumps({"overall": "passed", "complete": False, "skipped": ["SAST"]}))
    out = run([PY, script("hooks/stop_gate.py")], input=json.dumps({"cwd": str(p)}), env={"CLAUDE_PROJECT_DIR": str(p)})
    msg = json.loads(out.stdout)
    assert "decision" not in msg and "INCOMPLETE" in msg["systemMessage"]


def session_start(project):
    cmd = json.loads((REPO / "hooks/hooks.json").read_text())["hooks"]["SessionStart"][0]["hooks"][0]["command"]
    return run(["bash", "-c", cmd], env={"CLAUDE_PLUGIN_ROOT": str(REPO), "CLAUDE_PROJECT_DIR": str(project)})


def test_session_start_prints_digest_only_in_eos_projects(tmp_path):
    first = (REPO / "policies/DIGEST.md").read_text().splitlines()[0]
    assert session_start(tmp_path).stdout.strip() == ""
    (tmp_path / "docs/eos").mkdir(parents=True)
    p = session_start(tmp_path)
    assert p.returncode == 0 and first in p.stdout
