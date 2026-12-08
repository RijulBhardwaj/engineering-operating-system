import json

import pytest
from conftest import run, script, write
from gate_helpers import commit, init_repo, step

GUARD = script("gate/guard-tests.sh")
TEST_OK = "def test_a():\n    assert 1 == 1\n    assert 2 == 2\n\n\ndef test_b():\n    assert True\n"


@pytest.fixture
def repo(tmp_path):
    return init_repo(tmp_path / "r", {"app.py": "x = 1\n", "tests/test_app.py": TEST_OK, "ruff.toml": "line-length = 100\n"})


def guard(repo, *extra):
    return run([GUARD, "--base", "HEAD", "--root", repo, *extra])


def test_help():
    assert "Usage: guard-tests.sh" in run([GUARD, "-h"]).out


def test_clean_diff_passes(repo):
    write(repo / "app.py", "x = 2\n")
    assert guard(repo).returncode == 0


def test_no_base_is_skipped(repo):
    assert run([GUARD, "--root", repo]).returncode == 3


def test_removed_test_function(repo):
    write(repo / "tests/test_app.py", "def test_a():\n    assert 1 == 1\n    assert 2 == 2\n")
    p = guard(repo)
    assert p.returncode == 1 and "test removed: test_b" in p.out


def test_deleted_test_file(repo):
    (repo / "tests/test_app.py").unlink()
    p = guard(repo)
    assert p.returncode == 1 and "test file deleted" in p.out


def test_added_skip_and_xfail(repo):
    write(repo / "tests/test_app.py", "import pytest\n\n@pytest.mark.skip\n" + TEST_OK)
    assert "skip/xfail marker added" in guard(repo).out
    write(repo / "tests/test_app.py", "import pytest\n\n@pytest.mark.xfail\n" + TEST_OK)
    assert guard(repo).returncode == 1


def test_assert_count_drop(repo):
    write(repo / "tests/test_app.py", "def test_a():\n    assert 1 == 1\n\n\ndef test_b():\n    assert True\n")
    p = guard(repo)
    assert p.returncode == 1 and "assert count dropped by 1" in p.out


def test_noqa_growth(repo):
    write(repo / "app.py", "import os  # noqa\nx = 1\n")
    p = guard(repo)
    assert p.returncode == 1 and "suppression" in p.out
    commit(repo)
    write(repo / "app.py", "x = 1\n")  # removing one is fine
    assert guard(repo).returncode == 0


def test_linter_config_edit(repo):
    write(repo / "ruff.toml", "line-length = 300\n")
    p = guard(repo)
    assert p.returncode == 1 and "ruff.toml" in p.out


def test_edit_outside_task_files(repo):
    write(repo / "other.py", "y = 1\n")
    write(repo / "app.py", "x = 3\n")
    p = guard(repo, "--task-files", "app.py")
    assert p.returncode == 1 and "other.py" in p.out and "app.py:" not in p.out.replace("other.py", "")


def test_untracked_out_of_scope_file_is_seen(repo):
    # untracked files must not evade the scope check (git diff alone never lists them)
    write(repo / "src/new_module.py", "z = 1\n")
    assert guard(repo, "--task-files", "app.py").returncode == 1
    assert guard(repo, "--task-files", "src/**").returncode == 0


def test_untracked_new_test_with_skip_is_seen(repo):
    write(repo / "tests/test_new.py", "import pytest\n\n@pytest.mark.skip\ndef test_n():\n    assert 1\n")
    assert guard(repo).returncode == 1


def features(repo, touches=False):
    write(repo / "docs/eos/features.json", json.dumps({"schema_version": 1, "tasks": [
        {"id": "T1", "reqs": ["REQ-1"], "files": ["app.py", "tests/**"], "acceptance_cmd": "true", "depends_on": [],
         "max_iterations": 3, "passes": False, "touches_tests": touches}]}))
    commit(repo, "features")


def test_task_files_from_features_json(repo):
    features(repo)
    write(repo / "other.py", "y = 1\n")
    assert guard(repo, "--features", repo / "docs/eos/features.json", "--task", "T1").returncode == 1
    (repo / "other.py").unlink()
    write(repo / "app.py", "x = 9\n")
    assert guard(repo, "--features", repo / "docs/eos/features.json", "--task", "T1").returncode == 0


def test_unknown_task_is_usage_error(repo):
    features(repo)
    assert guard(repo, "--task", "NOPE").returncode == 2


def test_touches_tests_exempts_test_edits(repo):
    features(repo, touches=True)
    write(repo / "tests/test_app.py", "def test_a():\n    assert 1 == 1\n")
    assert guard(repo, "--task", "T1").returncode == 0
    # without the flag the same edit fails
    features_off = repo / "docs/eos/features.json"
    d = json.loads(features_off.read_text())
    d["tasks"][0]["touches_tests"] = False
    features_off.write_text(json.dumps(d))
    assert guard(repo, "--task", "T1").returncode == 1


def test_json_output(repo):
    write(repo / "ruff.toml", "x = 1\n")
    d = json.loads(guard(repo, "--json").stdout)
    assert d["tool"] == "guard-tests" and d["status"] == "failed" and d["findings"][0]["id"] == "LINT-CONFIG"


def test_step_20_guard(repo):
    write(repo / "app.py", "import os  # noqa\n")
    assert step("20-guard.sh", repo, base="HEAD").returncode == 1
    assert step("20-guard.sh", repo, base="").returncode == 3
