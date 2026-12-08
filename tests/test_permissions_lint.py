import json

from conftest import REPO, run, script, write

L = script("validate/permissions_lint.py")


def lint(tmp_path, settings, rel=".claude/settings.json"):
    write(tmp_path / rel, json.dumps(settings))
    return run([L, "--root", tmp_path])


def test_real_repo_passes():
    assert run([L, "--root", REPO]).returncode == 0


def test_no_configs_passes(tmp_path):
    assert run([L, "--root", tmp_path]).returncode == 0


def test_clean_settings_pass(tmp_path):
    p = lint(tmp_path, {"permissions": {"allow": ["Bash(git status)", "Read"], "defaultMode": "default"}})
    assert p.returncode == 0, p.out


def test_bash_star_fails(tmp_path):
    for rule in ("Bash(*)", "Bash", "Bash(:*)", "*"):
        p = lint(tmp_path, {"permissions": {"allow": [rule]}})
        assert p.returncode == 1 and "PERM-BASH-ALL" in p.out, rule


def test_bypass_default_fails(tmp_path):
    p = lint(tmp_path, {"permissions": {"defaultMode": "bypassPermissions"}}, ".claude/settings.local.json")
    assert p.returncode == 1 and "PERM-BYPASS" in p.out


def test_mcp_wildcard_fails(tmp_path):
    for rule in ("mcp__*", "mcp__github__*"):
        p = lint(tmp_path, {"permissions": {"allow": [rule]}}, "hooks/x.json")
        assert p.returncode == 1 and "PERM-MCP-WILDCARD" in p.out
    assert lint(tmp_path, {"permissions": {"allow": ["mcp__github__get_issue"]}}, "hooks/x.json").returncode == 0


def test_invalid_json_fails(tmp_path):
    write(tmp_path / ".claude" / "settings.json", "{")
    p = run([L, "--root", tmp_path])
    assert p.returncode == 1 and "PERM-JSON" in p.out
