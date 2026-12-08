import pytest

from conftest import run, script
from spec_helpers import GOOD, lint, fails, project

T = "adr_lint"
F = "adr/ADR-0001-use-stdlib.md"
OPT = "| numpy.median | fast | new dependency | adds a dependency for a small gain |"


def test_good_passes():
    p = run([script("validate/adr_lint.py"), "--root", GOOD, "--docs", GOOD])
    assert p.returncode == 0, p.out


def test_file_flag(tmp_path):
    d = project(tmp_path)
    assert run([script("validate/adr_lint.py"), "--root", tmp_path, "--file", d / F]).returncode == 0


@pytest.mark.parametrize("old,new,frag", [
    (OPT + "\n", "", "option(s)"),
    ("**Approver:** maintainer\n", "", "approver"),
    ("**Approver:** maintainer", "**Approver:** maintainer\n**Author:** maintainer", "author may not approve"),
    ("**Requirements:** REQ-1, NFR-1\n", "", "links no REQ"),
    ("## Confirmation\nConfirmed by the benchmark test TC-3 in CI.", "", "Confirmation"),
    ("## Decision drivers\n- No new dependencies.\n- p95 <= 50 ms for 10,000 values.\n", "", "Decision drivers"),
    ("- Bad: slower than numpy on very large lists.", "- Good: simple.", "negative"),
    ("**Status:** Accepted", "**Status:** Proposed | Accepted", "single valid value"),
    ("**Status:** Accepted", "**Status:** Maybe", "single valid value"),
    ("Use statistics.median.", "TBD", "placeholder"),
])
def test_rules_fire(tmp_path, old, new, frag):
    p = lint(T, tmp_path, **{F: (old, new)})
    assert p.returncode == 1 and frag.lower() in p.out.lower(), p.out
    assert "ARCH-R" in p.out or "ADR-PLACEHOLDER" in p.out


def test_two_accepted_same_topic(tmp_path):
    d = project(tmp_path)
    t = (d / F).read_text().replace("ADR-0001", "ADR-0002")
    (d / "adr" / "ADR-0002-use-stdlib-again.md").write_text(t)
    p = run([script("validate/adr_lint.py"), "--root", tmp_path, "--docs", d])
    fails(p, "ARCH-R3", "same topic")


def test_supersession_consistent(tmp_path):
    d = project(tmp_path)
    t = (d / F).read_text().replace("ADR-0001", "ADR-0002").replace("Use the standard library", "Use numpy")
    t = t.replace("**Requirements:**", "**Supersedes:** ADR-0001\n**Requirements:**")
    (d / "adr" / "ADR-0002-use-numpy.md").write_text(t)
    p = run([script("validate/adr_lint.py"), "--root", tmp_path, "--docs", d])
    assert p.returncode == 1  # ADR-0001 not yet marked superseded (and still Accepted)
    assert "Superseded by ADR-0002" in p.out
    old = (d / F).read_text().replace("**Status:** Accepted", "**Status:** Superseded by ADR-0002")
    (d / F).write_text(old)
    p = run([script("validate/adr_lint.py"), "--root", tmp_path, "--docs", d])
    assert p.returncode == 0, p.out


def test_superseded_target_missing(tmp_path):
    p = lint(T, tmp_path, **{F: ("**Status:** Accepted", "**Status:** Superseded by ADR-0009")})
    fails(p, "ARCH-R3", "ADR-0009")


def test_bullet_options(tmp_path):
    new = "- Option A: stdlib (chosen)\n- Option B: numpy, rejected because it adds a dependency"
    old = "\n".join(l for l in (GOOD / F).read_text().split("\n") if l.startswith("|"))
    p = lint(T, tmp_path, **{F: (old, new)})
    assert p.returncode == 0, p.out


def test_options_without_rejection_reasons(tmp_path):
    p = lint(T, tmp_path, **{F: [("| adds a dependency for a small gain |", "| |"), ("| chosen |", "| |")]})
    fails(p, "ARCH-R2", "rejection reasons")
