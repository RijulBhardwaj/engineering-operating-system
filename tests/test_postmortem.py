import sys

from conftest import run, script, write

PM = """# Postmortem: db outage

**Author:** alice
**Reviewer:** bob
**Detected:** 2026-03-01T10:00:00Z
**Mitigated:** 2026-03-01T10:30:00Z
**Resolved:** 2026-03-01T12:00:00Z
**Trigger:** user-visible degradation beyond threshold
**Release:** 1.2.0

## Summary
x
## Timeline
x
## Root cause
x
## Impact
x
## Action items
| Action | Owner | Due | Issue |
|---|---|---|---|
| Add index | carol | 2026-03-15 | #12 |
"""


def check(tmp_path, text):
    f = write(tmp_path / "docs" / "eos" / "postmortems" / "pm.md", text)
    return run([sys.executable, script("validate/postmortem.py"), "--root", tmp_path])


def test_good(tmp_path):
    assert check(tmp_path, PM).returncode == 0


def test_action_without_owner_or_date(tmp_path):
    p = check(tmp_path, PM.replace("| Add index | carol | 2026-03-15 | #12 |", "| Add index |  | soon | #12 |"))
    assert p.returncode == 1 and "without owner" in p.out and "due date" in p.out


def test_missing_timestamps(tmp_path):
    p = check(tmp_path, PM.replace("**Detected:** 2026-03-01T10:00:00Z\n", "").replace("**Resolved:** 2026-03-01T12:00:00Z", "**Resolved:** later"))
    assert p.returncode == 1 and "missing detected" in p.out and "not ISO 8601" in p.out


def test_order_reviewer_trigger(tmp_path):
    t = PM.replace("**Mitigated:** 2026-03-01T10:30:00Z", "**Mitigated:** 2026-03-01T09:00:00Z")
    t = t.replace("**Reviewer:** bob", "**Reviewer:** Alice").replace("**Trigger:** user-visible degradation beyond threshold\n", "")
    p = check(tmp_path, t)
    assert p.returncode == 1
    for s in ("mitigated is before detected", "reviewer is the author", "missing trigger"):
        assert s in p.out, p.out


def test_blame_warns(tmp_path):
    p = check(tmp_path, PM.replace("## Impact\nx", "## Impact\nhuman error by dave"))
    assert p.returncode == 0 and "PM-BLAME" in p.out


def test_none_present_passes(tmp_path):
    assert run([sys.executable, script("validate/postmortem.py"), "--root", tmp_path]).returncode == 0
