"""REQ-5: walk the sample app through all 12 stages with the real scripts and hooks.

Asserts, in order: the stage advances only as each artifact appears; trace fails before tests
reference the requirement and passes after; the gate fails on the seeded bug and passes after the
fix; the Stop hook blocks before a gate run and after a source edit, and allows after a re-run;
the goldfish round counter stops at its cap; status reaches 'complete' only with every artifact.
"""
import json
import subprocess

from conftest import PY, run, script, write


def git(cwd, *a):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, check=True, capture_output=True)


def stage(p):
    return json.loads(run(["bash", script("eos-status.sh"), p, "--json"]).stdout)["current_stage"]


def stop(p):
    r = run([PY, script("hooks/stop_gate.py")], input=json.dumps({"cwd": str(p)}), env={"CLAUDE_PROJECT_DIR": str(p)})
    return json.loads(r.stdout) if r.stdout.strip() else {}


def gate(p):
    return run(["bash", script("gate/run.sh"), p, "--report", p / "docs/eos/gate-report.json"])


def trace(p):
    return run([PY, script("validate/trace.py"), "--root", p])


def test_full_pipeline(sample):
    p = sample
    git(p, "init", "-q", "-b", "feat/median")
    git(p, "add", "-A")
    git(p, "commit", "-qm", "start")
    eos = p / "docs/eos"
    assert stage(p) == 1

    write(eos / "PRD.md", "# PRD\n- REQ-1 WHEN median() gets an even-length list THE SYSTEM SHALL return the mean of the two middle values\n")
    write(eos / "project.yaml", "project_id: sample\nname: sample\nstatus: active\ntechnology_stack: [python]\n"
          "profile: {size: weekend, risk: low, ui: none, team: solo-agent}\nenforce_gate: true\n")
    assert stage(p) == 2
    write(eos / "design.md", "# Design\nFix median for even lengths (REQ-1). Alternatives: statistics.median (rejected: none).\n")
    assert stage(p) == 3

    for _ in range(3):
        assert run(["bash", script("loops/round-counter.sh"), "goldfish", "--dir", eos / "rounds"]).returncode == 0
    assert run(["bash", script("loops/round-counter.sh"), "goldfish", "--dir", eos / "rounds"]).returncode == 10
    write(eos / "goldfish-review.md", "## Round 3\nVERDICT: APPROVED\n")
    assert stage(p) == 4
    write(eos / "adr/ADR-0001-median.md", "# ADR-0001\nStatus: Accepted\n")
    assert stage(p) == 5

    write(eos / "tasks.md", "| T1 | REQ-1 | fix median | sample_app/stats.py |\n")
    r = trace(p)
    assert r.returncode == 1 and "REQ-1: not referenced in tests/test-plan" in r.out  # no test names REQ-1 yet
    stop_before = stop(p)
    assert stop_before.get("decision") == "block" and "missing" in stop_before["reason"]

    assert gate(p).returncode == 1  # seeded bug
    assert stop(p).get("decision") == "block"  # failing report
    assert run(["patch", "-p1", "-i", "expected/fix.patch"], cwd=p).returncode == 0
    tests = p / "tests/test_stats.py"
    tests.write_text(tests.read_text() + "\n# REQ-1 covered by the even-length tests above\n")
    assert trace(p).returncode == 0
    assert gate(p).returncode == 0
    assert "decision" not in stop(p)
    write(eos / "build-log.md", "| 1 | T1 | gate | 1 | seeded bug |\n| 2 | T1 | gate | 0 | fixed |\n")
    assert stage(p) == 8

    write(p / "sample_app/stats.py", (p / "sample_app/stats.py").read_text() + "\n# late edit\n")
    assert "stale" in stop(p)["reason"]
    assert gate(p).returncode == 0 and "decision" not in stop(p)

    write(eos / "review-findings.md", "# Review\nVerdict: SHIP\nResidual risk: low\n")
    write(eos / "validation.md", "# Validation\nsecret scan: passed\n")
    assert stage(p) == 10
    write(eos / "SETUP_AND_RUN.md", "python3 -m pytest -q\n")
    write(eos / "ship-report.md", "# Ship\nno incident\n## Accepted skipped checks\n- SAST: no tool installed in CI image\n")
    assert stage(p) == 12
    write(eos / "retro.md", "# Retro\nLesson: write the even-length test first.\n")
    assert stage(p) is None  # all 12 stages have artifacts
