import json
import pathlib
import subprocess
import sys

import pytest

from conftest import REPO, run, script, write

sys.path.insert(0, str(pathlib.Path(__file__).parent / "fixtures" / "ops"))
from gitkit import commit, git, tag  # noqa: E402

PY = sys.executable
BUMP, FLAGS, SHIP = script("release/bump-check.sh"), script("release/flag-audit.sh"), script("release/ship-check.sh")

CL = "# Changelog\n\n## [Unreleased]\n\n## [{v}] - 2026-02-01\n\n### Added\n- x\n\n## [1.0.0] - 2026-01-01\n\n### Added\n- first\n"
STUB_APPROVALS = '''import json, subprocess, sys
a = sys.argv
commit = a[a.index("--commit") + 1]
head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
ok = False
try:
    for ln in open("docs/eos/security/approvals.jsonl"):
        r = json.loads(ln)
        ok = ok or (r["scope"] == "ship" and head.startswith(r["commit"]))
except FileNotFoundError:
    pass
print("ok" if ok else "FAIL no ship approval for this commit")
sys.exit(0 if ok else 1)
'''
STUB_VERDICT = '''import os, sys
if os.path.exists("docs/eos/verdicts/STALE"):
    print("STALE verdict"); sys.exit(1)
'''
STUB_WAIVER = '''import json, sys
a = sys.argv; today = a[a.index("--today") + 1]
try:
    for ln in open("docs/eos/security/waivers.jsonl"):
        if json.loads(ln)["expires"] < today:
            print("ERROR expired waiver"); sys.exit(1)
except FileNotFoundError:
    pass
'''


def versioned(repo, v):
    write(repo / ".claude-plugin" / "plugin.json", json.dumps({"name": "x", "version": v}))


@pytest.fixture
def project(tmp_path):
    """Green project: tag v1.0.0, one feat commit, version 1.1.0, all artifacts present."""
    r = tmp_path / "proj"
    r.mkdir()
    git(r, "init", "-q")
    versioned(r, "1.0.0")
    write(r / "CHANGELOG.md", CL.format(v="1.0.0").replace("## [1.0.0] - 2026-02-01\n\n### Added\n- x\n\n", ""))
    commit(r, "chore: init", {"a.txt": "a", ".claude-plugin/plugin.json": json.dumps({"version": "1.0.0"}), "CHANGELOG.md": (r / "CHANGELOG.md").read_text()})
    tag(r, "v1.0.0", "2026-01-01T00:00:00+00:00")
    versioned(r, "1.1.0")
    write(r / "CHANGELOG.md", CL.format(v="1.1.0"))
    commit(r, "feat: add b", {"b.txt": "b", ".claude-plugin/plugin.json": json.dumps({"version": "1.1.0"}), "CHANGELOG.md": CL.format(v="1.1.0")})
    docs = r / "docs" / "eos"
    write(docs / "design.md", "# d")
    write(docs / "review-findings.md", "# f")
    write(docs / "gate-report.json", json.dumps({"overall": "passed", "steps": [{"name": "sbom (syft)", "status": "passed"}]}))
    write(docs / "ship-report.md", "# Ship\n\n## Rollback plan\n\n- Command: `deploy rollback`\n- Trigger: error ratio above 2%\n- Owner: alice\n\n## Notes\n")
    head = git(r, "rev-parse", "HEAD").strip()
    write(docs / "security" / "approvals.jsonl", json.dumps({"scope": "ship", "commit": head[:12]}) + "\n")
    gate = tmp_path / "gate"
    write(gate / "approvals-check.py", STUB_APPROVALS)
    write(gate / "verdict.py", STUB_VERDICT)
    write(gate / "waiver-check.py", STUB_WAIVER)
    return r


def ship(project, *extra):
    return run([SHIP, "--root", project, "--commit", "HEAD", "--today", "2026-06-01", *extra],
               env={"EOS_GATE_DIR": str(project.parent / "gate")})


def test_all_green(project):
    p = ship(project)
    assert p.returncode == 0, p.out


def test_json_output_is_lint_result(project):
    p = ship(project, "--json")
    d = json.loads(p.stdout)
    assert d["tool"] == "ship-check" and d["status"] == "passed"


def test_missing_approval(project):
    (project / "docs/eos/security/approvals.jsonl").unlink()
    p = ship(project)
    assert p.returncode == 1 and "[approval]" in p.out


def test_stale_verdict(project):
    write(project / "docs/eos/verdicts/STALE", "")
    p = ship(project)
    assert p.returncode == 1 and "verdict:design.md" in p.out


def test_expired_waiver(project):
    write(project / "docs/eos/security/waivers.jsonl", json.dumps({"expires": "2026-05-01"}) + "\n")
    p = ship(project)
    assert p.returncode == 1 and "[waivers]" in p.out


def test_open_escalation_and_resolved(project):
    esc = project / "docs/eos/escalations.jsonl"
    rec = {"id": "ESC-1", "status": "open"}
    write(esc, json.dumps(rec) + "\n")
    p = ship(project)
    assert p.returncode == 1 and "ESC-1" in p.out
    write(esc, json.dumps(rec) + "\n" + json.dumps({**rec, "status": "resolved"}) + "\n")
    assert ship(project).returncode == 0


def test_version_not_bumped(project):
    versioned(project, "1.0.0")
    p = ship(project)
    assert p.returncode == 1 and "[bump]" in p.out and "minor" in p.out


def test_gate_failed_no_sbom_and_rollback(project):
    write(project / "docs/eos/gate-report.json", json.dumps({"overall": "failed", "steps": []}))
    write(project / "docs/eos/ship-report.md", "# Ship\n\n## Rollback\n\nowner: bob\n")
    p = ship(project)
    assert p.returncode == 1
    for s in ("[gate-report]", "[sbom]", "lacks: command, trigger"):
        assert s in p.out, p.out


def test_cyclonedx_file_satisfies_sbom(project):
    write(project / "docs/eos/gate-report.json", json.dumps({"overall": "passed", "steps": []}))
    assert "[sbom]" in ship(project).out
    write(project / "docs/eos/security/sbom.cdx.json", json.dumps({"bomFormat": "CycloneDX"}))
    assert ship(project).returncode == 0


def test_missing_gate_script_fails(project):
    p = run([SHIP, "--root", project, "--today", "2026-06-01"], env={"EOS_GATE_DIR": str(project / "nogate")})
    assert p.returncode == 1 and "not found" in p.out


def test_ship_report_absent_only_warns(project):
    (project / "docs/eos/ship-report.md").unlink()
    p = ship(project)
    assert p.returncode == 0 and "WARN" in p.out


# bump-check

def bump(repo, *extra):
    return run([BUMP, "--root", repo, *extra])


def test_bump_feat_with_patch_fails(project):
    versioned(project, "1.0.1")
    p = bump(project)
    assert p.returncode == 1 and "require a minor bump" in p.out


def test_bump_breaking_requires_major(project):
    commit(project, "refactor!: drop api", {"c.txt": "c"})
    assert bump(project).returncode == 1
    versioned(project, "2.0.0")
    write(project / "CHANGELOG.md", "# Changelog\n\n## [2.0.0] - 2026-03-01\n\n### Changed\n- x. Migration: see docs.\n")
    assert bump(project).returncode == 0


def test_bump_breaking_footer_and_zero_major(tmp_path):
    r = tmp_path / "z"
    r.mkdir()
    git(r, "init", "-q")
    write(r / "VERSION", "0.1.0\n")
    commit(r, "chore: init", {"VERSION": "0.1.0\n"})
    tag(r, "v0.1.0", "2026-01-01T00:00:00+00:00")
    commit(r, "fix: x\n\nBREAKING CHANGE: y", {"x": "1"})
    assert bump(r).returncode == 1
    write(r / "VERSION", "0.2.0\n")
    assert bump(r).returncode == 0  # 0.y.z: minor bump covers a breaking change


def test_bump_changelog_entry_required_and_no_tag(project, tmp_path):
    write(project / "CHANGELOG.md", "# Changelog\n\n## [1.0.0] - 2026-01-01\n\n### Added\n- a\n")
    assert "no changelog heading for 1.1.0" in bump(project).out
    r = tmp_path / "n"
    r.mkdir()
    git(r, "init", "-q")
    commit(r, "feat: a", {"VERSION": "0.0.1"})
    assert bump(r).returncode == 0


def test_bump_backwards_and_no_commits(project):
    versioned(project, "0.9.0")
    assert "lower than" in bump(project).out
    versioned(project, "1.1.0")
    git(project, "tag", "v1.1.0")
    assert bump(project).returncode == 0  # nothing since the tag


# flag-audit

def flags(repo, items, *extra):
    write(repo / "docs/eos/flags.json", json.dumps(items))
    return run([FLAGS, "--root", repo, "--today", "2026-06-01", *extra])


def test_flags(tmp_path):
    ok = {"name": "f", "owner": "a", "expires": "2026-06-10", "removal_task": "T-1", "default": "off"}
    assert flags(tmp_path, [ok]).returncode == 0
    assert "expired" in flags(tmp_path, [{**ok, "expires": "2026-05-31"}]).out
    assert "missing owner" in flags(tmp_path, [{**ok, "owner": ""}]).out
    assert "default must be off" in flags(tmp_path, [{**ok, "default": "on"}]).out
    p = flags(tmp_path, [{**ok, "created": "2026-05-01"}])
    assert p.returncode == 0 and "FLAG-WINDOW" in p.out
    assert run([FLAGS, "--root", tmp_path / "empty", "--today", "2026-06-01"]).returncode == 0


def test_help_prints_header():
    for s in (BUMP, FLAGS, SHIP):
        p = run([s, "-h"])
        assert p.returncode == 0 and "Usage:" in p.out
