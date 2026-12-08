"""Wave 3D: reviewer personas and the plugin manifest."""
import json
import sys

import pytest

from conftest import REPO, run, script

sys.path.insert(0, str(REPO / "scripts" / "validate"))
from _md import frontmatter  # noqa: E402

REVIEWERS = ["design-goldfish", "design-elephant", "code-goldfish", "plan-goldfish",
             "requirements-analyst", "threat-modeler", "sre-reviewer"]
WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit", "Bash"}
SECTIONS = ["## Role", "## Inputs", "## Rubric", "## Output format", "## Restrictions"]


def load(name):
    return frontmatter((REPO / ".claude" / "agents" / f"{name}.md").read_text(encoding="utf-8"))


def tools(fm):
    t = fm["tools"]
    return {x.strip() for x in t.split(",")} if isinstance(t, str) else set(t)


def test_every_listed_agent_exists_and_new_ones_listed():
    agents = json.loads((REPO / ".claude-plugin" / "plugin.json").read_text())["agents"]
    for a in agents:
        assert (REPO / a).is_file(), a
    listed = {a.rsplit("/", 1)[-1][:-3] for a in agents}
    assert set(REVIEWERS) <= listed
    assert len(agents) == len(set(agents))


@pytest.mark.parametrize("name", REVIEWERS)
def test_frontmatter_and_readonly(name):
    fm, body = load(name)
    assert fm["name"] == name
    assert fm["description"].strip()
    assert tools(fm) == {"Read", "Grep", "Glob"}
    assert not tools(fm) & WRITE_TOOLS
    assert fm.get("permissionMode") != "bypassPermissions"
    assert isinstance(fm["maxTurns"], int) and fm["maxTurns"] > 0
    assert fm.get("model")
    for s in SECTIONS:
        assert s in body, s
    assert "Never edit" in body and "verdict.py write" in body
    assert "APPROVED" in body and "check_id" in body


def test_only_elephant_has_memory():
    for n in REVIEWERS:
        fm, _ = load(n)
        assert (fm.get("memory") == "project") == (n == "design-elephant"), n


def test_lint_requires_readonly_for_all():
    p = run([script("validate/agents_lint.py"), "--root", REPO, "--require-readonly", ",".join(REVIEWERS)])
    assert p.returncode == 0, p.out
