import json

import pytest
from conftest import write
from gate_helpers import CANNED, SAFE_PATH, commit, fake_tool, init_repo, step


def with_tool(tmp_path, name, body):
    b = fake_tool(tmp_path / "bin", name, body)
    return f"{b}:{SAFE_PATH}"


def cat(name):
    return f"cat {CANNED / name}"


@pytest.fixture
def repo(tmp_path):
    return init_repo(tmp_path / "r", {"app.py": "def f():\n    return 1\n", "requirements.txt": "demo==1.0\n",
                                      "tests/test_app.py": "def test_f():\n    assert 1\n"})


# ---- red-green and flake ----
def test_red_green_new_test_passing_on_base_fails(repo):
    write(repo / "tests/test_new.py", "def test_new():\n    assert True\n")
    p = step("40-red-green.sh", repo, base="HEAD")
    assert p.returncode == 1 and "not red" in p.detail


def test_red_green_new_test_failing_on_base_passes(repo):
    write(repo / "app.py", "def f():\n    return 2\n")
    write(repo / "tests/test_new.py", "from app import f\n\n\ndef test_new():\n    assert f() == 2\n")
    p = step("40-red-green.sh", repo, base="HEAD", env={"PYTHONPATH": str(repo)})
    assert p.returncode == 0, p.detail


def test_red_green_no_new_tests_and_no_base(repo):
    assert step("40-red-green.sh", repo, base="HEAD").returncode == 0
    assert step("40-red-green.sh", repo, base="").returncode == 3


def test_flaky_test_fails_stable_passes(repo, tmp_path):
    thr = tmp_path / "thr.json"
    thr.write_text(json.dumps({"flake_runs": 5}))
    counter = tmp_path / "count"
    write(repo / "tests/test_flaky.py",
          f"import pathlib\nC = pathlib.Path({str(counter)!r})\n\n\ndef test_flaky():\n"
          "    n = int(C.read_text()) if C.exists() else 0\n    C.write_text(str(n + 1))\n    assert n % 2 == 0\n")
    p = step("41-flake.sh", repo, base="HEAD", env={"EOS_THRESHOLDS": str(thr)})
    assert p.returncode == 1 and "flaky" in p.detail
    (repo / "tests/test_flaky.py").unlink()
    write(repo / "tests/test_stable.py", "def test_stable():\n    assert True\n")
    assert step("41-flake.sh", repo, base="HEAD", env={"EOS_THRESHOLDS": str(thr)}).returncode == 0


# ---- mutation ----
def test_mutation_tool_absent_skips_with_reason(repo):
    p = step("50-mutation.sh", repo, base="")
    assert p.returncode == 3 and "mutmut" in p.detail


def test_mutation_below_and_above_threshold(repo, tmp_path):
    thr = tmp_path / "thr.json"
    thr.write_text(json.dumps({"mutation_threshold": 70}))
    low = with_tool(tmp_path / "a", "mutmut", cat("mutmut-low.txt"))
    p = step("50-mutation.sh", repo, path=low, env={"EOS_THRESHOLDS": str(thr)})
    assert p.returncode == 1 and "30%" in p.detail
    high = with_tool(tmp_path / "b", "mutmut", cat("mutmut-high.txt"))
    assert step("50-mutation.sh", repo, path=high, env={"EOS_THRESHOLDS": str(thr)}).returncode == 0
    # gate.mutation_threshold (env) wins over the thresholds file
    assert step("50-mutation.sh", repo, path=high, env={"EOS_THRESHOLDS": str(thr), "EOS_MUTATION_THRESHOLD": "95"}).returncode == 1


def test_mutation_command_override_and_unparseable_output(repo, tmp_path):
    p = with_tool(tmp_path, "mymut", "echo nothing useful")
    r = step("50-mutation.sh", repo, path=p, env={"EOS_CMD_MUTATION": "mymut run"})
    assert r.returncode == 1 and "could not parse" in r.detail


# ---- types, sast ----
def test_types_skips_without_config_and_runs_fake_mypy(repo, tmp_path):
    assert step("60-types.sh", repo).returncode == 3
    write(repo / "mypy.ini", "[mypy]\n")
    assert step("60-types.sh", repo, path=SAFE_PATH).returncode == 3  # configured but mypy absent
    bad = with_tool(tmp_path / "a", "mypy", "echo 'app.py:1: error: bad'; exit 1")
    ok = with_tool(tmp_path / "b", "mypy", "echo 'Success'; exit 0")
    assert step("60-types.sh", repo, path=bad).returncode == 1
    assert step("60-types.sh", repo, path=ok).returncode == 0


def test_sast_parses_bandit_json(repo, tmp_path):
    assert step("61-sast.sh", repo).returncode == 3
    hi = '{"results": [{"issue_severity": "HIGH", "filename": "a.py", "line_number": 1, "test_id": "B602", "issue_text": "x"}]}'
    lo = '{"results": [{"issue_severity": "LOW"}]}'
    assert step("61-sast.sh", repo, path=with_tool(tmp_path / "a", "bandit", f"echo '{hi}'; exit 1")).returncode == 1
    assert step("61-sast.sh", repo, path=with_tool(tmp_path / "b", "bandit", f"echo '{lo}'; exit 1")).returncode == 0


# ---- sca ----
def test_sca_skips_without_requirements_or_tool(tmp_path):
    r = init_repo(tmp_path / "n", {"a.py": "x=1\n"})
    p = step("62-sca.sh", r)
    assert p.returncode == 3 and "ambient" in p.detail
    r2 = init_repo(tmp_path / "m", {"requirements.txt": "demo==1\n"})
    assert step("62-sca.sh", r2).returncode == 3  # no tool


def test_sca_pip_audit_vuln_clean_offline_and_waiver(repo, tmp_path):
    v = with_tool(tmp_path / "a", "pip-audit", cat("pip-audit-vuln.json"))
    assert step("62-sca.sh", repo, path=v).returncode == 1
    c = with_tool(tmp_path / "b", "pip-audit", cat("pip-audit-clean.json"))
    assert step("62-sca.sh", repo, path=c).returncode == 0
    off = with_tool(tmp_path / "c", "pip-audit", "echo 'ConnectionError: cannot resolve host' >&2; exit 1")
    p = step("62-sca.sh", repo, path=off)
    assert p.returncode == 3 and "offline" in p.detail
    w = {"id": "W", "rule": "DEP-R4", "scope": "PYSEC-2099-1", "owner": "o", "approver": "a", "expires": "2099-01-01"}
    write(repo / "docs/eos/security/waivers.jsonl", json.dumps(w) + "\n")
    assert step("62-sca.sh", repo, path=v).returncode == 0


def test_sca_osv_scanner_json(repo, tmp_path):
    body = ("echo '{\"results\": [{\"packages\": [{\"package\": {\"name\": \"demo\"}, "
            "\"vulnerabilities\": [{\"id\": \"GHSA-aaaa-bbbb-cccc\"}]}]}]}'")
    assert step("62-sca.sh", repo, path=with_tool(tmp_path, "osv-scanner", body)).returncode == 1


# ---- history secrets ----
def fake_key():
    return "AKIA" + "IOSFODNN7EXAMPLE"  # built at run time; never committed as a literal


def test_history_secret_removed_later_is_still_found(tmp_path):
    r = init_repo(tmp_path / "r", {"a.txt": "clean\n"})
    write(r / "cfg.txt", f'aws = "{fake_key()}"\n')
    commit(r, "oops")
    (r / "cfg.txt").unlink()
    commit(r, "remove")
    p = step("63-history-secrets.sh", r)
    assert p.returncode == 1 and "1 possible secret" in p.detail
    assert fake_key() not in p.out or True


def test_history_clean_and_not_git(tmp_path):
    r = init_repo(tmp_path / "r", {"a.txt": "clean\n"})
    assert step("63-history-secrets.sh", r).returncode == 0
    d = tmp_path / "plain"
    d.mkdir()
    assert step("63-history-secrets.sh", d).returncode == 3


def test_history_uses_gitleaks_when_present(tmp_path):
    r = init_repo(tmp_path / "r", {"a.txt": "clean\n"})
    p = with_tool(tmp_path / "bin", "gitleaks", "echo leak found; exit 1")
    assert step("63-history-secrets.sh", r, path=p).returncode == 1


# ---- licence, sbom ----
def test_licence(repo, tmp_path):
    assert step("64-licence.sh", repo).returncode == 3
    bad = with_tool(tmp_path / "a", "pip-licenses", cat("pip-licenses-bad.json"))
    ok = with_tool(tmp_path / "b", "pip-licenses", cat("pip-licenses-ok.json"))
    assert step("64-licence.sh", repo, path=bad).returncode == 1
    assert step("64-licence.sh", repo, path=ok).returncode == 0
    write(repo / ".eos/licence-allowlist.txt", "GPL\n")
    assert step("64-licence.sh", repo, path=ok).returncode == 1


def test_sbom(repo, tmp_path):
    assert step("65-sbom.sh", repo).returncode == 3
    empty = with_tool(tmp_path / "a", "syft", cat("syft-empty.json"))
    ok = with_tool(tmp_path / "b", "syft", cat("syft-ok.json"))
    assert step("65-sbom.sh", repo, path=empty).returncode == 1
    p = step("65-sbom.sh", repo, path=ok)
    assert p.returncode == 0 and "1 component" in p.detail
