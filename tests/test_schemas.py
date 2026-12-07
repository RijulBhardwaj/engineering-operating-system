import json

from conftest import REPO, run, script, write

S = script("validate/schemas.py")

ENTRY = """skills:
  - id: a
    name: A
    description: d
    category: c
    source: s
    installation_status: installed
    last_reviewed: "2026-01-01"
    security_status: ok
"""


def test_real_repo_passes():
    p = run([S])
    assert p.returncode == 0, p.out
    assert "PASS schemas" in p.out


def test_valid_registry_passes(root):
    write(root / "registry/skills.yaml", ENTRY)
    assert run([S, "--root", root]).returncode == 0


def test_registry_missing_required_field_fails(root):
    write(root / "registry/skills.yaml", ENTRY.replace("    security_status: ok\n", ""))
    p = run([S, "--root", root])
    assert p.returncode == 1 and "security_status" in p.out


def test_registry_bad_enum_fails(root):
    write(root / "registry/skills.yaml", ENTRY.replace("installed", "maybe"))
    p = run([S, "--root", root])
    assert p.returncode == 1 and "installation_status" in p.out


def test_project_registry_validated(root):
    write(root / "projects/project-registry.yaml", "projects:\n  - project_id: x\n    name: X\n    status: bogus\n")
    p = run([S, "--root", root])
    assert p.returncode == 1 and "status" in p.out


def test_agent_file_must_exist(root):
    write(root / "registry/agents.yaml", "agents:\n  - {id: a, file: .claude/agents/a.md, invoke_when: now}\n")
    p = run([S, "--root", root])
    assert p.returncode == 1 and "does not exist" in p.out


def test_plugin_manifest_ok_and_bad_name(root):
    write(root / ".claude-plugin/plugin.json", json.dumps({"name": "ok-name", "skills": "./skills"}))
    write(root / ".claude-plugin/marketplace.json", json.dumps(
        {"name": "m", "owner": {"name": "o"}, "plugins": [{"name": "ok-name", "source": "./"}]}))
    assert run([S, "--root", root]).returncode == 0
    write(root / ".claude-plugin/plugin.json", json.dumps({"name": "Bad Name"}))
    p = run([S, "--root", root])
    assert p.returncode == 1 and "kebab-case" in p.out


def test_plugin_component_path_rules(root):
    write(root / ".claude-plugin/plugin.json", json.dumps({"name": "p", "skills": "skills", "agents": ["./nope"]}))
    write(root / ".claude-plugin/marketplace.json", json.dumps(
        {"name": "m", "owner": {"name": "o"}, "plugins": [{"name": "p", "source": "./"}]}))
    p = run([S, "--root", root])
    assert p.returncode == 1
    assert "must start with './'" in p.out and "does not exist" in p.out


def test_marketplace_requires_owner_and_plugins(root):
    write(root / ".claude-plugin/plugin.json", json.dumps({"name": "p"}))
    write(root / ".claude-plugin/marketplace.json", json.dumps({"name": "m", "plugins": []}))
    p = run([S, "--root", root])
    assert p.returncode == 1 and "owner.name" in p.out and "non-empty" in p.out


def test_audit_jsonl_validated(root):
    good = {"timestamp": "2026-01-01T00:00:00Z", "actor": "a", "event_type": "t", "status": "passed"}
    write(root / "observability/audit/2026-01-01.jsonl", json.dumps(good) + "\n")
    assert run([S, "--root", root]).returncode == 0
    write(root / "observability/audit/2026-01-02.jsonl", json.dumps({**good, "status": "nope"}) + "\nnot json\n")
    p = run([S, "--root", root])
    assert p.returncode == 1 and "invalid JSON" in p.out
