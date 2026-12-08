import json
import pathlib

import pytest

from conftest import PY, REPO, run, script, write

GATE = script("gate/design-gate.sh")
VERDICT = script("gate/verdict.py")
LINT = REPO / "scripts" / "validate"

STUB = """import pathlib, sys
a = sys.argv
docs = pathlib.Path(a[a.index('--docs') + 1])
bad = docs / 'BAD_{name}'
if bad.exists():
    print('stub {name} failure'); sys.exit(1)
"""
NAMES = ["prd_lint", "adr_lint", "design_lint", "nfr_lint", "threat_lint", "trace"]


@pytest.fixture
def stubs(tmp_path):
    d = tmp_path / "lints"
    for n in NAMES:
        write(d / f"{n}.py", STUB.format(name=n))
    return d


@pytest.fixture
def proj(tmp_path):
    p = tmp_path / "p"
    for f in ("PRD.md", "design.md", "test-plan.md"):
        write(p / "docs/eos" / f, f"# {f}\n")
    write(p / "rubric.md", "r\n")
    return p


def gate(proj, stubs, *args, env=None):
    return run(["bash", GATE, "--root", proj, *args], env={"EOS_LINT_DIR": str(stubs), **(env or {})})


def vwrite(proj, role, verdict="APPROVED"):
    return run([PY, VERDICT, "--root", proj, "write", "--artifact", "docs/eos/design.md", "--role", role,
                "--rubric", "rubric.md", "--audit-dir", str(proj / "au")],
               input=json.dumps({"verdict": verdict, "findings": []}))


def approve_both(proj):
    vwrite(proj, "goldfish")
    vwrite(proj, "elephant")


def test_clean_passes_all_profiles(proj, stubs):
    approve_both(proj)
    for prof in ("lite", "standard"):
        assert gate(proj, stubs, "--profile", prof).returncode == 0
    # strict needs audit attestation; the verdicts here are self-asserted
    p = gate(proj, stubs, "--profile", "strict")
    assert p.returncode == 1 and "UNATTESTED" in p.out


def test_no_verdict_skips_verdict_check(proj, stubs):
    p = gate(proj, stubs, "--profile", "lite", "--no-verdict")
    assert p.returncode == 0 and "verdict check" not in p.out


def test_missing_verdicts_fail(proj, stubs):
    p = gate(proj, stubs, "--profile", "lite")
    assert p.returncode == 1 and "MISSING" in p.out


def test_stale_verdict_fails_under_lite(proj, stubs):
    approve_both(proj)
    with open(proj / "docs/eos/design.md", "a") as f:
        f.write("change\n")
    p = gate(proj, stubs, "--profile", "lite")
    assert p.returncode == 1 and "STALE" in p.out


@pytest.mark.parametrize("lint", ["prd_lint", "adr_lint", "trace"])
def test_core_lint_failures_fail_under_lite(proj, stubs, lint):
    write(proj / "docs/eos/adr/ADR-0001-x.md", "# ADR\n")
    write(proj / f"docs/eos/BAD_{lint}", "")
    p = gate(proj, stubs, "--profile", "lite", "--no-verdict")
    assert p.returncode == 1 and f"[FAIL] {lint}.py" in p.out


@pytest.mark.parametrize("lint", ["design_lint", "nfr_lint", "threat_lint"])
def test_standard_only_lints(proj, stubs, lint):
    write(proj / f"docs/eos/BAD_{lint}", "")
    assert gate(proj, stubs, "--profile", "standard", "--no-verdict").returncode == 1
    assert gate(proj, stubs, "--profile", "lite", "--no-verdict").returncode == 0


def test_missing_lint_script_is_a_failure(proj, stubs):
    (stubs / "trace.py").unlink()
    p = gate(proj, stubs, "--profile", "lite", "--no-verdict")
    assert p.returncode == 1 and "script not found" in p.out


def test_third_revise_exits_10(proj, stubs):
    for _ in range(3):
        vwrite(proj, "goldfish", "REVISE")
    vwrite(proj, "elephant")
    assert gate(proj, stubs, "--profile", "lite").returncode == 10


def test_profile_from_project_yaml(proj, stubs):
    write(proj / "docs/eos/BAD_nfr_lint", "")
    write(proj / "docs/eos/project.yaml", "risk_tier: low\nsize: small\n")
    assert gate(proj, stubs, "--no-verdict").returncode == 0
    assert "profile lite" in gate(proj, stubs, "--no-verdict").out
    write(proj / "docs/eos/project.yaml", "risk_tier: med\nsize: small\n")
    assert gate(proj, stubs, "--no-verdict").returncode == 1
    write(proj / "docs/eos/project.yaml", "risk_tier: high\nsize: small\n")
    assert "profile strict" in gate(proj, stubs, "--no-verdict").out


def test_usage(proj, stubs):
    assert gate(proj, stubs, "--profile", "bogus").returncode == 2
    assert gate(proj, stubs, "--wat").returncode == 2
    assert gate(proj, stubs, "-h").returncode == 0


REAL = [LINT / f for f in ("prd_lint.py", "adr_lint.py", "design_lint.py", "nfr_lint.py", "threat_lint.py", "trace.py")]


@pytest.mark.skipif(not all(f.exists() for f in REAL), reason="2A lints not merged yet")
def test_real_lints_run_without_crashing(proj):
    p = run(["bash", GATE, "--root", proj, "--profile", "lite", "--no-verdict"])
    assert p.returncode in (0, 1)
    assert "Traceback" not in p.out
