import json
import os
import stat
import subprocess
import sys

from conftest import REPO, run, script, write

L = script("validate/rulesets.py")
GOOD = json.loads((REPO / ".github/rulesets/main.json").read_text())


def put(tmp_path, rs):
    write(tmp_path / ".github" / "rulesets" / "main.json", json.dumps(rs))
    return tmp_path


def mod(fn):
    d = json.loads(json.dumps(GOOD))
    fn(d)
    return d


def test_real_repo_passes():
    assert run([L, "--root", REPO]).returncode == 0


def test_missing_file(tmp_path):
    assert run([L, "--root", tmp_path]).returncode == 1


def test_empty_required_checks_fails(tmp_path):
    def f(d):
        d["rules"] = [r for r in d["rules"] if r["type"] != "required_status_checks"]
    p = run([L, "--root", put(tmp_path, mod(f))])
    assert p.returncode == 1 and "RULESET-CHECKS" in p.out


def test_missing_min_check_and_rules(tmp_path):
    def f(d):
        d["rules"][3]["parameters"]["required_status_checks"] = [{"context": "shellcheck"}]
        d["rules"] = [r for r in d["rules"] if r["type"] != "non_fast_forward"]
        d["bypass_actors"] = [{"actor_id": 1}]
        d["enforcement"] = "disabled"
    out = run([L, "--root", put(tmp_path, mod(f))]).out
    for k in ("yaml-lint", "non_fast_forward", "RULESET-BYPASS", "RULESET-ENFORCEMENT"):
        assert k in out


def fake_gh(tmp_path, remote):
    b = tmp_path / "bin"
    write(b / "gh", "#!/bin/sh\ncase \"$2\" in\n*/rulesets) echo '[{\"id\":1,\"name\":\"main protection\"}]';;\n*) cat \"$FAKE_REMOTE\";;\nesac\n")
    os.chmod(b / "gh", os.stat(b / "gh").st_mode | stat.S_IEXEC)
    write(tmp_path / "remote.json", json.dumps(remote))
    return {"PATH": f"{b}:{os.environ['PATH']}", "FAKE_REMOTE": str(tmp_path / "remote.json")}


def test_live_matches_and_drifts(tmp_path):
    r = put(tmp_path / "p", GOOD)
    env = fake_gh(tmp_path, GOOD)
    assert run([L, "--root", r, "--live"], env=env).returncode == 0
    env = fake_gh(tmp_path, mod(lambda d: d["rules"].pop()))
    p = run([L, "--root", r, "--live"], env=env)
    assert p.returncode == 1 and "RULESET-LIVE-DRIFT" in p.out


def test_live_without_gh_exits_3(tmp_path):
    r = put(tmp_path, GOOD)
    q = subprocess.run([sys.executable, L, "--root", str(r), "--live"], env={"PATH": "/nonexistent"},
                       capture_output=True, text=True)
    assert q.returncode == 3 and "gh" in q.stderr
