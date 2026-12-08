"""Offline end-to-end test of the factory chain on the committed worked example (G-065, G-071).

Replays examples/factory-demo/walk.json with `run.py walk --dry-run` (real lints, verdict.py, gate, approve.py,
ship-check; recorded text in place of models and humans), asserts the happy path, then breaks the finished tree
on purpose and asserts every gate fails closed. Each mutation works on its own copy of the walked tree.
"""
import json
import shutil
import subprocess

import pytest

from conftest import PY, REPO, run, script

DEMO = REPO / "examples" / "factory-demo"
RUN_PY = script("factory/run.py")
SHIP = script("release/ship-check.sh")
GUARD = script("gate/guard-tests.sh")


@pytest.fixture(scope="module")
def walked(tmp_path_factory):
    wd = tmp_path_factory.mktemp("walk") / "wd"
    p = run([PY, RUN_PY, "walk", "--walk", DEMO / "walk.json", "--dry-run", "--workdir", wd, "--keep"], cwd=REPO, timeout=600)
    return wd, p


@pytest.fixture
def tree(walked, tmp_path):
    """A private copy of the walked tree (git history included)."""
    wd, p = walked
    assert p.returncode == 0, p.out
    dest = tmp_path / "t"
    shutil.copytree(wd, dest)
    return dest


def git(tree, *a):
    return subprocess.run(["git", "-C", str(tree), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                           "-c", "commit.gpgsign=false", *a], capture_output=True, text=True, check=True).stdout.strip()


def state(tree):
    return json.loads((tree / "docs/eos/run-state.json").read_text())


def ship(tree):
    return run(["bash", SHIP, "--root", tree, "--commit", "HEAD"])


def at_final_stage_in_progress(tree):
    """Reopen stage 12 in run-state so `advance` has something to do (test scaffolding, not a runner feature)."""
    p = tree / "docs/eos/run-state.json"
    st = json.loads(p.read_text())
    st["stage"], st["stage_status"] = 12, "in_progress"
    st["stages"]["12"].update(status="in_progress")
    st["stages"]["12"].pop("exited_at", None)
    p.write_text(json.dumps(st, indent=2, sort_keys=True) + "\n")


def runpy(tree, *args):
    return run([PY, RUN_PY, args[0], "--root", tree, *args[1:]])


# ---------------------------------------------------------------- happy path

def test_walk_passes_all_twelve_stages(walked):
    wd, p = walked
    assert p.returncode == 0, p.out
    res = json.loads((wd / "walk-result.json").read_text())
    assert res["passed"] is True
    assert [s["stage"] for s in res["stages"]] == list(range(1, 13))
    assert all(s["advance_exit"] == 0 and all(x["exit"] == 0 for x in s["steps"]) for s in res["stages"])


def test_run_state_ends_shipped(tree):
    st = state(tree)
    assert st["stage"] == 12 and st["stage_status"] == "passed" and st["open_escalations"] == 0
    assert all(v["status"] == "passed" for v in st["stages"].values())


def test_ship_check_passes_on_the_walked_tree(tree):
    p = ship(tree)
    assert p.returncode == 0 and "PASS ship-check" in p.out, p.out


def test_walk_result_matches_expected(walked):
    wd, _ = walked
    exp = json.loads((DEMO / "expected" / "walk-result.expected.json").read_text())
    res = json.loads((wd / "walk-result.json").read_text())
    got = [{"stage": s["stage"], "step_exits": [x["exit"] for x in s["steps"]], "advance_exit": s["advance_exit"]}
           for s in res["stages"]]
    assert got == exp["stages"] and res["passed"] is exp["passed"]
    st = json.loads((wd / "docs/eos/run-state.json").read_text())
    assert (st["stage"], st["stage_status"]) == (exp["final_stage"], exp["final_status"])
    assert (DEMO / "expected" / "ship-check.expected.txt").read_text().strip() in ship(wd).out


def test_verdicts_are_audit_attested_and_chain_verifies(tree):
    vs = sorted((tree / "docs/eos/verdicts").glob("*.json"))
    assert len(vs) == 4
    for f in vs:
        v = json.loads(f.read_text())
        assert v["attestation"] == "audit" and v["verdict"] == "APPROVED" and v["audit_ref"]
    p = run([PY, script("gate/verdict.py"), "check", "--root", tree, "--artifact", "docs/eos/design.md",
             "--require", "goldfish,elephant", "--min-attestation", "audit"])
    assert p.returncode == 0, p.out


def test_the_fix_works_and_the_base_was_red(tree):
    assert run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=tree).returncode == 0
    first = git(tree, "rev-list", "--max-parents=0", "HEAD")
    git(tree, "worktree", "add", "-q", str(tree.parent / "base"), first)
    assert run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=tree.parent / "base").returncode == 1


# ---------------------------------------------------------------- mutations fail closed

def test_deleting_the_ship_approval_fails_ship_check(tree):
    ap = tree / "docs/eos/security/approvals.jsonl"
    keep = [ln for ln in ap.read_text().splitlines() if json.loads(ln)["scope"] != "ship"]
    assert len(keep) == 1
    ap.write_text("\n".join(keep) + "\n")
    p = ship(tree)
    assert p.returncode == 1 and "[approval]" in p.out, p.out
    ap.unlink()
    p = ship(tree)
    assert p.returncode == 1 and "[approval]" in p.out, p.out


def test_editing_ship_report_after_approval_is_stale(tree):
    with (tree / "docs/eos/ship-report.md").open("a") as f:
        f.write("\nlate edit\n")
    p = ship(tree)
    assert p.returncode == 1 and "STALE" in p.out, p.out


def test_editing_design_after_verdict_is_stale(tree):
    with (tree / "docs/eos/design.md").open("a") as f:
        f.write("\nA late edit after review.\n")
    v = run([PY, script("gate/verdict.py"), "check", "--root", tree, "--artifact", "docs/eos/design.md",
             "--require", "goldfish,elephant"])
    assert v.returncode == 1 and "STALE" in v.out, v.out
    p = ship(tree)
    assert p.returncode == 1 and "verdict:design.md" in p.out and "STALE" in p.out, p.out
    assert runpy(tree, "check", "--stage", "3").returncode == 1


@pytest.mark.parametrize("mutation", ["skip", "delete"])
def test_weakening_a_test_fails_the_guard(tree, mutation):
    first = git(tree, "rev-list", "--max-parents=0", "HEAD")
    assert run(["bash", GUARD, "--root", tree, "--base", first]).returncode == 0
    tf = tree / "tests" / "test_stats.py"
    src = tf.read_text()
    if mutation == "skip":
        src = src.replace("def test_median_odd", "@pytest.mark.skip\ndef test_median_odd", 1)
    else:
        src = src.replace("def test_median_empty():\n    with pytest.raises(ValueError):\n        median([])\n", "")
    assert src != tf.read_text()
    tf.write_text(src)
    p = run(["bash", GUARD, "--root", tree, "--base", first])
    assert p.returncode == 1, p.out


def test_open_escalation_blocks_advance_and_ship(tree):
    at_final_stage_in_progress(tree)
    # control: with no escalation the reopened final stage advances
    control = tree.parent / "control"
    shutil.copytree(tree, control)
    assert runpy(control, "advance").returncode == 0
    e = run([PY, script("factory/escalate.py"), "--root", tree, "--stage", "12", "--reason", "manual", "--detail", "demo"])
    assert e.returncode == 0 and e.stdout.strip().startswith("ESC-")
    p = runpy(tree, "advance")
    assert p.returncode == 1 and "open escalations block advance" in p.out, p.out
    assert state(tree)["stage_status"] != "passed"
    head = git(tree, "rev-parse", "HEAD")
    a = run([PY, script("gate/approvals-check.py"), "--root", tree, "--scope", "ship", "--commit", head])
    assert a.returncode == 1 and "is open" in a.out, a.out
    s = ship(tree)
    assert s.returncode == 1 and "escalation" in s.out, s.out


def test_exceeding_the_iteration_cap_opens_an_escalation(tree):
    at_final_stage_in_progress(tree)
    cap = state(tree)["caps"]["max_iterations"]
    codes = [runpy(tree, "caps", "--add-iteration").returncode for _ in range(cap)]
    assert codes[:-1] == [0] * (cap - 1) and codes[-1] == 1
    esc = [json.loads(ln) for ln in (tree / "docs/eos/escalations.jsonl").read_text().splitlines()]
    assert esc[-1]["reason"] == "loop_cap" and esc[-1]["status"] == "open"
    assert runpy(tree, "advance").returncode == 1


def test_exceeding_the_review_round_cap_opens_an_escalation(tree):
    at_final_stage_in_progress(tree)
    cap = state(tree)["caps"]["max_rounds"]
    codes = [runpy(tree, "caps", "--add-round").returncode for _ in range(cap)]
    assert codes[-1] == 1
    esc = [json.loads(ln) for ln in (tree / "docs/eos/escalations.jsonl").read_text().splitlines()]
    assert esc[-1]["reason"] == "review_rounds" and esc[-1]["status"] == "open"
