import json
import shutil
import subprocess

from conftest import REPO, run, script

L = script("validate/tasks_lint.py")
FIX = REPO / "tests" / "fixtures" / "build"


def feats(tmp_path, mutate=None, name="features.json"):
    d = json.loads((FIX / "features_good.json").read_text())
    if mutate:
        mutate(d)
    p = tmp_path / name
    p.write_text(json.dumps(d))
    return p


def lint(tmp_path, p, *extra):
    return run([L, "--root", tmp_path, "--features", p, *extra])


def test_good_passes(tmp_path):
    p = lint(tmp_path, feats(tmp_path), "--prd", FIX / "PRD.md")
    assert p.returncode == 0, p.out


def test_missing_file(tmp_path):
    assert lint(tmp_path, tmp_path / "nope.json").returncode == 1


def test_duplicate_file_across_parallel_tasks(tmp_path):
    p = lint(tmp_path, feats(tmp_path, lambda d: d["tasks"][1].update(depends_on=[])))
    assert p.returncode == 1 and "TASK-FILE-OVERLAP" in p.out


def test_cycle(tmp_path):
    p = lint(tmp_path, feats(tmp_path, lambda d: d["tasks"][0].update(depends_on=["T2"])))
    assert p.returncode == 1 and "TASK-CYCLE" in p.out


def test_unknown_dependency(tmp_path):
    p = lint(tmp_path, feats(tmp_path, lambda d: d["tasks"][0].update(depends_on=["T9"])))
    assert p.returncode == 1 and "TASK-DEP-UNKNOWN" in p.out


def test_duplicate_id_and_schema(tmp_path):
    p = lint(tmp_path, feats(tmp_path, lambda d: d["tasks"][1].update(id="T1")))
    assert p.returncode == 1 and "TASK-DUP-ID" in p.out
    p = lint(tmp_path, feats(tmp_path, lambda d: d["tasks"][0].pop("acceptance_cmd")))
    assert p.returncode == 1 and "TASK-SCHEMA" in p.out


def test_orphan_req(tmp_path):
    p = lint(tmp_path, feats(tmp_path, lambda d: d["tasks"][1].update(reqs=["REQ-2"])), "--prd", FIX / "PRD.md")
    assert p.returncode == 1 and "TASK-ORPHAN-REQ" in p.out and "NFR-1" in p.out


def test_unknown_req(tmp_path):
    p = lint(tmp_path, feats(tmp_path, lambda d: d["tasks"][0].update(reqs=["REQ-1", "REQ-9"])), "--prd", FIX / "PRD.md")
    assert p.returncode == 1 and "TASK-UNKNOWN-REQ" in p.out


def frozen_repo(git_repo):
    shutil.copy(FIX / "features_good.json", git_repo / "features.json")
    subprocess.run(["git", "-C", git_repo, "add", "."], check=True)
    subprocess.run(["git", "-C", git_repo, "commit", "-qm", "freeze"], check=True)
    return git_repo


def test_frozen_passes_flag_only_change(git_repo):
    r = frozen_repo(git_repo)
    feats(r, lambda d: d["tasks"][0].update(passes=True))
    p = run([L, "--root", r, "--features", r / "features.json", "--frozen-from", "HEAD"])
    assert p.returncode == 0, p.out


def test_frozen_field_change_fails(git_repo):
    r = frozen_repo(git_repo)
    feats(r, lambda d: d["tasks"][0].update(files=["src/z.py"]))
    p = run([L, "--root", r, "--features", r / "features.json", "--frozen-from", "HEAD"])
    assert p.returncode == 1 and "frozen field 'files'" in p.out


def test_frozen_list_limits_scope_and_removal_fails(git_repo):
    r = frozen_repo(git_repo)
    d = json.loads((r / "features.json").read_text())
    d["tasks"][0]["frozen"] = ["reqs"]
    (r / "features.json").write_text(json.dumps(d))
    subprocess.run(["git", "-C", r, "commit", "-qam", "frozen list"], check=True)
    d["tasks"][0]["max_iterations"] = 9
    d["tasks"].pop(1)
    (r / "features.json").write_text(json.dumps(d))
    p = run([L, "--root", r, "--features", r / "features.json", "--frozen-from", "HEAD"])
    assert p.returncode == 1 and "task T2 removed" in p.out and "max_iterations" not in p.out
