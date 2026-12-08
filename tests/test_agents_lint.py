import json

from conftest import REPO, run, script, write

L = script("validate/agents_lint.py")
FM = "---\nname: {n}\ndescription: Reviews things.\ntools: {t}\n---\n# Body\n"


def project(tmp_path, agents):
    """agents: {name: file text}; all listed in plugin.json."""
    for n, text in agents.items():
        write(tmp_path / ".claude" / "agents" / f"{n}.md", text)
    write(tmp_path / ".claude-plugin" / "plugin.json",
          json.dumps({"agents": [f"./.claude/agents/{n}.md" for n in agents]}))
    return tmp_path


def test_real_repo_passes_with_legacy_exemption():
    p = run([L, "--root", REPO])
    assert p.returncode == 0, p.out


def test_readonly_agent_ok(tmp_path):
    r = project(tmp_path, {"rev": FM.format(n="rev", t="Read, Grep, Glob")})
    assert run([L, "--root", r, "--require-readonly", "rev"]).returncode == 0


def test_reviewer_with_edit_fails(tmp_path):
    r = project(tmp_path, {"rev": FM.format(n="rev", t="Read, Edit")})
    p = run([L, "--root", r, "--require-readonly", "rev"])
    assert p.returncode == 1 and "Edit" in p.out
    assert run([L, "--root", r]).returncode == 0  # not required read-only


def test_required_without_frontmatter_or_missing(tmp_path):
    r = project(tmp_path, {"rev": "# no frontmatter\n"})
    assert run([L, "--root", r, "--require-readonly", "rev"]).returncode == 1
    p = run([L, "--root", r, "--require-readonly", "ghost"])
    assert p.returncode == 1 and "AGENT-MISSING" in p.out


def test_unlisted_agent_fails(tmp_path):
    r = project(tmp_path, {"a": FM.format(n="a", t="Read")})
    write(r / ".claude" / "agents" / "b.md", FM.format(n="b", t="Read"))
    p = run([L, "--root", r])
    assert p.returncode == 1 and "AGENT-UNLISTED" in p.out


def test_listed_but_missing_fails(tmp_path):
    r = project(tmp_path, {"a": FM.format(n="a", t="Read")})
    write(r / ".claude-plugin" / "plugin.json",
          json.dumps({"agents": ["./.claude/agents/a.md", "./.claude/agents/z.md"]}))
    assert "AGENT-LISTED-MISSING" in run([L, "--root", r]).out


def test_frontmatter_checks(tmp_path):
    r = project(tmp_path, {"a": FM.format(n="other", t="Read")})
    assert "AGENT-NAME" in run([L, "--root", r]).out
    r2 = project(tmp_path / "x", {"a": "---\nname: a\ndescription: d\nmaxTurns: 0\npermissionMode: bypassPermissions\n---\n"})
    out = run([L, "--root", r2]).out
    assert "AGENT-MAXTURNS" in out and "AGENT-BYPASS" in out


def test_legacy_exempt_even_with_bad_frontmatter(tmp_path):
    r = project(tmp_path, {"qa-engineer": "---\nname: wrong\n---\n"})
    assert run([L, "--root", r]).returncode == 0
