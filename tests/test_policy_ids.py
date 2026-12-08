"""Policy structure checks across every policies/*.md (G-039, G-040).

Each policy must define unique rule IDs `<PREFIX>-R<n>` in a Rules section,
have Scope, Rules, Enforcement, Rationale and Waivers sections, and every
backticked path in its Enforcement section must exist or be a registered
planned deliverable (named in docs/factory/GAP_REGISTER.md or INTERFACES.md).
"""
import pathlib
import re

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
POLICIES = sorted(p for p in (REPO / "policies").glob("*.md") if p.name not in {"README.md", "DIGEST.md"})  # indexes, not policies
# Two layouts are accepted: rule lines `- **ID-R1** text` with a separate
# Enforcement section (process policies), or a Rules table whose first cell is
# the ID and which has an Enforcement column (security policies). Waiver path
# is a "Waivers" or "Exceptions" section.
REQUIRED = ["scope", "rules", "rationale"]
ID_DEF = re.compile(
    r"^\s*(?:[-*]\s+\*\*|\|\s*)([A-Z]+(?:-[A-Z]+)*-R\d+)(?:\*\*|\s*\|)", re.M)
ID_ANY = re.compile(r"\b[A-Z]+(?:-[A-Z]+)*-R\d+\b")
PATH_EXT = (".py", ".sh", ".md", ".json", ".yaml", ".yml", ".jsonl")


def sections(text):
    out, name = {}, None
    for line in text.splitlines():
        m = re.match(r"##\s+(.*\S)\s*$", line)
        if m:
            name = m.group(1).lower()
            out[name] = []
        elif name is not None:
            out[name].append(line)
    return {k: "\n".join(v) for k, v in out.items()}


def rules_section(text):
    heads = sections(text)
    return next((v for k, v in heads.items() if k.startswith("rules")), "")


def expand(token):
    m = re.search(r"\{([^{}]*)\}", token)
    if not m:
        return [token]
    res = []
    for alt in m.group(1).split(","):
        res += expand(token[:m.start()] + alt + token[m.end():])
    return res


def registered():
    text = ""
    for f in ("GAP_REGISTER.md", "INTERFACES.md"):
        text += (REPO / "docs" / "factory" / f).read_text(encoding="utf-8")
    full, bases = set(), set()
    for tok in re.findall(r"`([^`\n]+)`", text):
        for t in expand(tok):
            full.add(t.strip())
            bases.add(t.strip().rsplit("/", 1)[-1])
    # plain-text mentions such as "41-flake.sh" outside backticks
    bases |= set(re.findall(r"[\w.-]+\.(?:py|sh|md|json|yaml)", text))
    return full, bases


def enforcement_paths(body):
    paths = []
    for tok in re.findall(r"`([^`\n]+)`", body):
        t = tok.strip()
        if " " in t or "/" not in t and not t.endswith(PATH_EXT):
            continue
        if "/" in t or t.endswith(PATH_EXT):
            paths.append(t)
    return paths


def test_policies_exist():
    assert len(POLICIES) >= 9


@pytest.mark.parametrize("p", POLICIES, ids=lambda p: p.name)
def test_required_sections(p):
    heads = sections(p.read_text(encoding="utf-8"))
    for req in REQUIRED:
        assert any(h.startswith(req) for h in heads), f"{p.name}: missing section '{req}'"
    assert any(h.startswith(("waivers", "exceptions")) for h in heads), (
        f"{p.name}: missing Waivers or Exceptions section")
    text = p.read_text(encoding="utf-8")
    assert any(h.startswith("enforcement") for h in heads) or "Enforcement" in text, (
        f"{p.name}: no enforcement mapping")


@pytest.mark.parametrize("p", POLICIES, ids=lambda p: p.name)
def test_has_rule_ids_in_rules_section(p):
    heads = sections(p.read_text(encoding="utf-8"))
    rules = next((v for k, v in heads.items() if k.startswith("rules")), "")
    assert ID_DEF.findall(rules), f"{p.name}: no `**<POLICY>-R<n>**` rule line in Rules"


def test_ids_unique_across_all_policies():
    seen = {}
    for p in POLICIES:
        for rid in ID_DEF.findall(rules_section(p.read_text(encoding="utf-8"))):
            assert rid not in seen, f"{rid} defined in {seen[rid]} and {p.name}"
            seen[rid] = p.name
    assert seen


@pytest.mark.parametrize("p", POLICIES, ids=lambda p: p.name)
def test_enforcement_references_defined_ids(p):
    text = p.read_text(encoding="utf-8")
    defined = set(ID_DEF.findall(rules_section(text)))
    heads = sections(text)
    enf = next((v for k, v in heads.items() if k.startswith("enforcement")), "")
    if not enf:
        return
    # Only ids written as `PREFIX-Rn` in the first column of table rows.
    for row in enf.splitlines():
        if not row.startswith("|") or row.startswith("|---") or row.startswith("| Rule"):
            continue
        first = row.split("|")[1]
        for rid in ID_ANY.findall(first):
            assert rid in defined, f"{p.name}: enforcement cites undefined {rid}"


@pytest.mark.parametrize("p", POLICIES, ids=lambda p: p.name)
def test_enforcement_paths_exist_or_registered(p):
    heads = sections(p.read_text(encoding="utf-8"))
    enf = next((v for k, v in heads.items() if k.startswith("enforcement")), "")
    if not enf:  # table layout: enforcement is a column of the Rules table
        enf = next((v for k, v in heads.items() if k.startswith("rules")), "")
    full, bases = registered()
    for path in enforcement_paths(enf):
        if "*" in path:
            continue
        if (REPO / path).exists():
            continue
        assert path in full or path.rsplit("/", 1)[-1] in bases, (
            f"{p.name}: enforcement path {path} neither exists nor is a registered deliverable")


def test_qa_gate_mutmut_windows_note_fixed():
    text = (REPO / ".claude/rules/ai-code-qa-gate.md").read_text(encoding="utf-8")
    assert "needs WSL" not in text and "won't run natively" not in text
    assert "mutmut" in text


def test_no_planned_label_for_an_existing_enforcement_path():
    """An Enforcement row marked planned must point at a path that does not exist yet."""
    import re
    stale = []
    for f in sorted((REPO / "policies").glob("*.md")):
        for ln in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^\|.*`([^`]+)`[^|]*\| (?:existing, edit )?planned \(", ln)
            if m and (REPO / m.group(1)).exists():
                stale.append(f"{f.name}: {m.group(1)}")
    assert not stale, stale
