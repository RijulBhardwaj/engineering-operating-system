import json

from conftest import run, script, write
from gate_helpers import commit, init_repo, step

DEPS = script("gate/deps-check.sh")
WF = script("gate/workflow-lint.sh")
REFACTOR = script("gate/refactor-check.sh")
SHA = "a" * 40


def deps(repo, *extra):
    return run([DEPS, "--base", "HEAD", "--root", repo, *extra])


def test_new_dep_not_on_allowlist_fails(tmp_path):
    r = init_repo(tmp_path / "r", {"requirements.txt": "requests==2.31\n"})
    write(r / "requirements.txt", "requests==2.31\nleftpadx==1.0\n")
    p = deps(r)
    assert p.returncode == 1 and "leftpadx" in p.out


def test_new_dep_on_allowlist_passes(tmp_path):
    r = init_repo(tmp_path / "r", {"requirements.txt": "requests==2.31\n", ".eos/dep-allowlist.txt": "# ok\nleftpadx\n"})
    write(r / "requirements.txt", "requests==2.31\nLeftPadX==1.0\n")
    assert deps(r).returncode == 0


def test_typosquat_near_popular_name(tmp_path):
    r = init_repo(tmp_path / "r", {"requirements.txt": "flask==3\n"})
    write(r / "requirements.txt", "flask==3\nrequets==1\n")
    assert "typosquat" in deps(r).out


def test_lockfile_less_project_is_skipped(tmp_path):
    r = init_repo(tmp_path / "r", {"package.json": json.dumps({"dependencies": {}})})
    write(r / "package.json", json.dumps({"dependencies": {"left-pad": "1.0.0"}}))
    assert deps(r).returncode == 3


def test_npm_dep_with_lockfile_must_change_lockfile(tmp_path):
    r = init_repo(tmp_path / "r", {"package.json": json.dumps({"dependencies": {}}), "package-lock.json": "{}",
                                   ".eos/dep-allowlist.txt": "left-pad\n"})
    write(r / "package.json", json.dumps({"dependencies": {"left-pad": "1.0.0"}}))
    p = deps(r)
    assert p.returncode == 1 and "no lockfile changed" in p.out
    write(r / "package-lock.json", '{"x": 1}')
    assert deps(r).returncode == 0


def test_pyproject_dependencies_and_untouched_manifest(tmp_path):
    r = init_repo(tmp_path / "r", {"pyproject.toml": '[project]\nname="a"\ndependencies=["x1"]\n', "uv.lock": ""})
    assert deps(r).returncode == 0
    write(r / "pyproject.toml", '[project]\nname="a"\ndependencies=["x1", "newthing>=1"]\n')
    assert deps(r).returncode == 1


def test_step_30_deps(tmp_path):
    r = init_repo(tmp_path / "r", {"requirements.txt": "a==1\n"})
    write(r / "requirements.txt", "a==1\nb==1\n")
    assert step("30-deps.sh", r, base="HEAD").returncode == 1
    assert step("30-deps.sh", r, base="").returncode == 3
    assert step("30-deps.sh", r, base="HEAD", env={"EOS_DEP_ALLOWLIST": "al.txt"}).returncode == 1
    write(r / "al.txt", "b\n")
    assert step("30-deps.sh", r, base="HEAD", env={"EOS_DEP_ALLOWLIST": "al.txt"}).returncode == 0


# ---- workflow-lint ----
GOOD = f"""on: push
permissions:
  contents: read
jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@{SHA}
      - run: echo hi
"""


def wf(tmp_path, text, *extra):
    write(tmp_path / ".github/workflows/ci.yml", text)
    return run([WF, "--root", tmp_path, "--today", "2026-12-08", *extra])


def test_workflow_good_passes(tmp_path):
    assert wf(tmp_path, GOOD).returncode == 0


def test_workflow_tag_pin_fails(tmp_path):
    p = wf(tmp_path, GOOD.replace(SHA, "v4"))
    assert p.returncode == 1 and "CI-R2" in p.out


def test_workflow_no_permissions_fails(tmp_path):
    p = wf(tmp_path, GOOD.replace("permissions:\n  contents: read\n", ""))
    assert p.returncode == 1 and "CI-R1" in p.out


def test_workflow_injection_fails(tmp_path):
    p = wf(tmp_path, GOOD.replace("echo hi", "echo ${{ github.event.pull_request.title }}"))
    assert p.returncode == 1 and "CI-R3" in p.out


def test_workflow_pull_request_target_checkout(tmp_path):
    text = GOOD.replace("on: push", "on: pull_request_target").replace(
        f"actions/checkout@{SHA}", f"actions/checkout@{SHA}\n        with:\n          ref: ${{{{ github.event.pull_request.head.sha }}}}")
    assert wf(tmp_path, text).returncode == 1


def waiver(**kw):
    w = {"id": "W", "rule": "CI-R2", "scope": "*", "owner": "o", "approver": "a", "expires": "2026-12-30"}
    w.update(kw)
    return json.dumps(w) + "\n"


def test_workflow_waiver_suppresses_tag_pin_until_expiry(tmp_path):
    text = GOOD.replace(SHA, "v4")
    wp = write(tmp_path / "w.jsonl", waiver())
    assert wf(tmp_path, text, "--waivers", wp).returncode == 0
    write(wp, waiver(expires="2026-12-01"))
    assert wf(tmp_path, text, "--waivers", wp).returncode == 1


def test_workflow_ci_r3_cannot_be_waived(tmp_path):
    text = GOOD.replace("echo hi", "echo ${{ github.head_ref }}")
    wp = write(tmp_path / "w.jsonl", waiver(rule="CI-R3"))
    assert wf(tmp_path, text, "--waivers", wp).returncode == 1


def test_workflow_lint_on_no_workflows_passes(tmp_path):
    assert run([WF, "--root", tmp_path]).returncode == 0


# ---- refactor-check ----
def test_refactor_touching_tests_fails(tmp_path):
    r = init_repo(tmp_path / "r", {"a.py": "x=1\n", "tests/test_a.py": "def test_a():\n    assert 1\n"})
    write(r / "a.py", "x = 1\n")
    commit(r)
    assert run([REFACTOR, "--base", "HEAD~1", "--root", r]).returncode == 0
    write(r / "tests/test_a.py", "def test_a():\n    assert 2\n")
    commit(r)
    p = run([REFACTOR, "--base", "HEAD~2", "--root", r])
    assert p.returncode == 1 and "tests/test_a.py" in p.out


def test_refactor_rename_plus_edit_in_one_commit_fails(tmp_path):
    body = "".join(f"line {i}\n" for i in range(30))
    r = init_repo(tmp_path / "r", {"old.py": body})
    (r / "old.py").rename(r / "new.py")
    write(r / "new.py", body.replace("line 3\n", "line three changed\n"))
    commit(r, "rename and edit")
    p = run([REFACTOR, "--base", "HEAD~1", "--root", r])
    assert p.returncode == 1 and "renames old.py" in p.out
    # pure rename passes
    r2 = init_repo(tmp_path / "r2", {"old.py": body})
    (r2 / "old.py").rename(r2 / "new.py")
    commit(r2, "rename only")
    assert run([REFACTOR, "--base", "HEAD~1", "--root", r2]).returncode == 0
    assert run([REFACTOR, "--root", r2]).returncode == 3
