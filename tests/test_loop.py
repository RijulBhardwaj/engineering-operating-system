import json

from conftest import PY, REPO, jsonl, run, script, write

LOOP = script("loops/build-fix-loop.sh")


def loop(args, audit, **kw):
    return run([LOOP, *args, "--audit-dir", audit], **kw)


def events(audit):
    out = []
    for f in sorted(audit.glob("*.jsonl")):
        out += jsonl(f)
    return out


def test_help():
    p = run([LOOP, "--help"])
    assert p.returncode == 0 and "Exit codes" in p.out


def test_usage_errors(tmp_path):
    assert loop([], tmp_path / "a").returncode == 2
    assert loop(["--cmd", "true", "--max", "0"], tmp_path / "a").returncode == 2
    assert loop(["--cmd", "true", "--bogus"], tmp_path / "a").returncode == 2


def test_pass_first_try_exit_0(tmp_path):
    p = loop(["--cmd", "true"], tmp_path / "a")
    assert p.returncode == 0 and "PASS on iteration 1" in p.out
    assert [e["status"] for e in events(tmp_path / "a")] == ["passed"]


def test_fails_then_fix_then_pass_on_sample_app(sample, tmp_path):
    a = tmp_path / "a"
    p = loop(["--cmd", f"{PY} -m pytest -q", "--workdir", sample, "--fix-cmd", "patch -p1 < expected/fix.patch"], a)
    assert p.returncode == 0, p.out
    assert "EOS_FAILURE_DIGEST" in p.out and "iteration 2/5" in p.out and "PASS on iteration 2" in p.out
    assert [e["status"] for e in events(a)] == ["failed", "passed"]


def test_digest_is_machine_readable(sample, tmp_path):
    p = loop(["--cmd", f"{PY} -m pytest -q", "--workdir", sample], tmp_path / "a")
    assert p.returncode == 1
    line = next(x for x in p.out.splitlines() if x.startswith("EOS_FAILURE_DIGEST "))
    d = json.loads(line.split(" ", 1)[1])
    assert d["iteration"] == 1 and d["exit_code"] != 0 and len(d["fingerprint"]) == 64
    assert any("2.5" in x for x in d["failing_lines"])


def test_cap_reached_exit_10(tmp_path):
    w = tmp_path / "w"
    w.mkdir()
    # each iteration fails differently AND the fix changes the tree
    cmd = 'echo "failure number $(cat n)"; exit 1'
    fix = 'echo $(( $(cat n) + 1 )) > n'
    write(w / "n", "0\n")
    p = loop(["--cmd", cmd, "--fix-cmd", fix, "--max", "3", "--workdir", w], tmp_path / "a")
    assert p.returncode == 10, p.out
    assert "cap 3 reached" in p.out
    ev = events(tmp_path / "a")
    assert ev[-1]["status"] == "blocked" and ev[-1]["details"]["outcome"] == "cap_reached"
    assert len(ev) == 3


def test_repeated_failure_exit_11(tmp_path):
    w = tmp_path / "w"
    w.mkdir()
    write(w / "n", "0\n")
    # tree changes every time, but the failure text is identical
    p = loop(["--cmd", 'echo "assert x == y"; exit 1', "--fix-cmd", 'echo $RANDOM > n', "--workdir", w],
             tmp_path / "a")
    assert p.returncode == 11, p.out
    assert "identical failure fingerprint" in p.out
    assert events(tmp_path / "a")[-1]["details"]["outcome"] == "repeated_failure"


def test_fingerprint_ignores_timings_and_paths(tmp_path):
    w = tmp_path / "w"
    w.mkdir()
    write(w / "n", "0\n")
    cmd = 'echo "error in /tmp/abc$RANDOM took $RANDOM.5s"; exit 1'
    p = loop(["--cmd", cmd, "--fix-cmd", "echo $RANDOM > n", "--workdir", w], tmp_path / "a")
    assert p.returncode == 11, p.out


def test_no_progress_exit_12(tmp_path):
    w = tmp_path / "w"
    w.mkdir()
    write(w / "f", "x\n")
    p = loop(["--cmd", 'echo "boom $RANDOM"; exit 1', "--fix-cmd", "true", "--workdir", w], tmp_path / "a")
    assert p.returncode == 12, p.out
    assert "no working-tree change" in p.out
    assert events(tmp_path / "a")[-1]["details"]["outcome"] == "no_progress"


def test_single_step_mode_persists_state(sample, tmp_path):
    a = tmp_path / "a"
    args = ["--cmd", f"{PY} -m pytest -q", "--workdir", sample]
    assert loop(args, a).returncode == 1                       # fail, continue
    assert loop(args, a).returncode == 12                      # re-run with no edit: no progress
    assert loop(args + ["--reset"], a).returncode == 1         # reset starts over
    run(["patch", "-p1", "-i", "expected/fix.patch"], cwd=sample)
    p = loop(args, a)
    assert p.returncode == 0 and "PASS on iteration 2" in p.out
    assert not (a / "build-fix-loop.state").exists()


def test_never_modifies_test_files(sample, tmp_path):
    before = (sample / "tests/test_stats.py").read_text()
    loop(["--cmd", f"{PY} -m pytest -q", "--workdir", sample, "--max", "2"], tmp_path / "a")
    assert (sample / "tests/test_stats.py").read_text() == before


def test_audit_events_validate_against_schema(sample, tmp_path):
    import jsonschema
    schema = json.loads((REPO / "schemas/audit-event.schema.json").read_text())
    a = tmp_path / "a"
    loop(["--cmd", f"{PY} -m pytest -q", "--workdir", sample, "--fix-cmd", "patch -p1 < expected/fix.patch"], a)
    ev = events(a)
    assert ev
    for e in ev:
        jsonschema.validate(e, schema)
        assert e["actor"] == "build-fix-loop" and e["event_type"] == "build_fix_iteration"
