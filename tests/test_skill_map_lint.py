import json

from conftest import run, script, write

L = script("validate/skill_map_lint.py")
ALL = script("validate/all.sh")

MAP = """schema_version: 1
updated: "2026-12-13"
entries:
  - {id: demo, kind: skill, source: "repo:skills/demo/SKILL.md", status: enabled, verified: repo}
  - id: bundle
    kind: plugin
    source: "registry:skills.yaml#bundle"
    status: enabled
    verified: registry
    features:
      - {name: maker, jobs: [make], role: primary}
  - {id: later, kind: plugin, source: "official:claude-plugins-official/later", status: candidate, verified: official-source}
jobs:
  - {id: make, title: "Make a thing", primary: "bundle:maker", fallback: [demo]}
  - {id: demo-job, title: "Demo", primary: demo, never_stack: [later]}
gaps:
  - {job: missing, note: "no skill yet", since: "2026-12-13"}
"""
REG = "skills:\n  - id: bundle\n    installation_status: installed\n  - id: unused\n    installation_status: not-installed\n"


def setup(root, text=MAP, reg=REG):
    write(root / "registry" / "skills.yaml", reg)
    write(root / "registry" / "skill-map.yaml", text)


def lint(root):
    return run([L, "--root", root])


def test_real_repo_map_passes():
    p = run([L])
    assert p.returncode == 0, p.out


def test_valid_map_passes(root):
    setup(root)
    p = lint(root)
    assert p.returncode == 0, p.out


def test_missing_map_is_skipped(root):
    assert lint(root).returncode == 3


def test_all_sh_reports_skill_map_layer(root):
    setup(root)
    p = run([ALL, "--json", "--root", root, "--skip", "counts,links,shell,vendored"])
    st = {x["layer"]: x["status"] for x in json.loads(p.stdout)["layers"]}
    assert st["skill-map"] == "PASS", p.out


def test_job_needs_known_primary(root):
    setup(root, MAP.replace('primary: demo,', 'primary: ghost,'))
    p = lint(root)
    assert p.returncode == 1 and "unknown entry 'ghost'" in p.out


def test_feature_reference_must_exist(root):
    setup(root, MAP.replace('"bundle:maker"', '"bundle:nope"'))
    p = lint(root)
    assert p.returncode == 1 and "lists no feature 'nope'" in p.out


def test_primary_cannot_be_a_list(root):
    setup(root, MAP.replace('primary: demo,', 'primary: [demo, later],'))
    p = lint(root)
    assert p.returncode == 1 and "exactly one primary" in p.out


def test_removed_primary_fails(root):
    setup(root, MAP.replace("status: candidate", "status: removed").replace('primary: demo,', 'primary: later,')
          .replace("never_stack: [later]", "never_stack: [demo]"))
    p = lint(root)
    assert p.returncode == 1 and "is removed" in p.out


def test_same_item_twice_fails(root):
    setup(root, MAP.replace("fallback: [demo]", 'fallback: ["bundle:maker"]'))
    p = lint(root)
    assert p.returncode == 1 and "same item twice" in p.out


def test_unmapped_repo_skill_fails(root):
    write(root / "skills" / "extra" / "SKILL.md", "---\nname: extra\ndescription: x\n---\n")
    setup(root)
    p = lint(root)
    assert p.returncode == 1 and "skills/extra has no map entry" in p.out


def test_installed_registry_entry_must_be_mapped(root):
    setup(root, reg=REG + "  - id: orphan\n    installation_status: installed\n")
    p = lint(root)
    assert p.returncode == 1 and "skills.yaml#orphan is installed" in p.out


def test_registry_source_must_exist(root):
    setup(root, MAP.replace("registry:skills.yaml#bundle", "registry:skills.yaml#ghost"))
    p = lint(root)
    assert p.returncode == 1 and "names no entry" in p.out


def test_repo_source_must_exist(root):
    setup(root, MAP.replace("repo:skills/demo/SKILL.md", "repo:skills/gone/SKILL.md"))
    p = lint(root)
    assert p.returncode == 1 and "does not exist" in p.out


def test_bad_enum_fails(root):
    setup(root, MAP.replace("kind: skill", "kind: gadget", 1))
    p = lint(root)
    assert p.returncode == 1 and "kind 'gadget'" in p.out


def test_feature_job_must_be_known(root):
    setup(root, MAP.replace("jobs: [make]", "jobs: [elsewhere]"))
    p = lint(root)
    assert p.returncode == 1 and "unknown job 'elsewhere'" in p.out


def test_feature_job_may_be_a_gap(root):
    setup(root, MAP.replace("jobs: [make]", "jobs: [make, missing]"))
    assert lint(root).returncode == 0


def test_gap_needs_fields(root):
    setup(root, MAP.replace('note: "no skill yet", ', ""))
    p = lint(root)
    assert p.returncode == 1 and "gap needs" in p.out


def test_duplicate_entry_fails(root):
    setup(root, MAP.replace("  - {id: later,", "  - {id: demo,"))
    p = lint(root)
    assert p.returncode == 1 and "duplicate entry id" in p.out
