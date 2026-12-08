import pytest

from conftest import run, script
from spec_helpers import GOOD, lint, fails

T = "design_lint"
EDGE2 = '  stats -->|validates input| validator["Input validator"]'


def test_good_passes():
    p = run([script("validate/design_lint.py"), "--root", GOOD, "--docs", GOOD])
    assert p.returncode == 0, p.out


@pytest.mark.parametrize("old,new,ident,frag", [
    (EDGE2, EDGE2 + '\n  stats -->|calls| cache["Cache"]', "DESIGN-NAMES", "'cache'"),
    ("### Input validator", "### Input checker", "DESIGN-NAMES", "input checker"),
    (EDGE2, '  stats --> validator["Input validator"]', "DESIGN-EDGE", "unlabelled"),
    (EDGE2, '  stats -- validates input --> validator["Input validator"]', None, None),
    (EDGE2, '  stats -->|validates input| validator', "DESIGN-NODE", "'validator'"),
    ("title: Median helper components\n", "", "DESIGN-TITLE", "title"),
    ("Legend: boxes", "Key: boxes", "DESIGN-LEGEND", "legend"),
    ("| Sample list | Stats module | no | not stored |", "| Sample list | | no | not stored |", "DESIGN-DATA", "owner"),
    ("| Sample list | Stats module | no | not stored |", "| Sample list | Stats module | | not stored |", "DESIGN-DATA", "PII"),
    ("| Sample list | Stats module | no | not stored |", "| Sample list | Stats module | no | |", "DESIGN-DATA", "retention"),
    ("No migration is needed.", "A migration adds a column.", "DESIGN-DATA", "rollback"),
    ("## Data model", "## Storage", "DESIGN-DATA", "Data model"),
    ("Computes the median", "TBD the median", "DESIGN-PLACEHOLDER", "placeholder"),
])
def test_rules_fire(tmp_path, old, new, ident, frag):
    p = lint(T, tmp_path, **{"design.md": (old, new)})
    if ident is None:
        assert p.returncode == 0, p.out  # alternative label syntax is accepted
    else:
        fails(p, ident, frag)


def test_no_diagram(tmp_path):
    t = (GOOD / "design.md").read_text()
    s, e = t.index("```mermaid"), t.index("```\n", t.index("```mermaid") + 5) + 4
    p = lint(T, tmp_path, **{"design.md": (t[s:e], "")})
    fails(p, "DESIGN-DIAGRAM", "no text diagram")


def test_unsupported_diagram_only_warns(tmp_path):
    p = lint(T, tmp_path, **{"design.md": ("```mermaid\n---\ntitle: Median helper components\n---\nflowchart LR", "```mermaid\nsequenceDiagram")})
    assert "[DESIGN-DIAGRAM]" in p.out and "WARN" in p.out
