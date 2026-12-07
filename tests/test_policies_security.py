"""Structure checks for the security and governance policies (builder 1C).

Layout contract is documented in policies/secure-sdlc-policy.md ("Policy file layout"):
sections Purpose, Scope, Rules, Rationale, Exceptions; a rules table
`| ID | Rule | Enforcement | Basis | Waiver |`; unique IDs `<PREFIX>-R<n>`; Enforcement is a
list of backticked repository paths or `manual (owner: <role>)`.
"""
import fnmatch
import pathlib
import re

import pytest
import yaml

REPO = pathlib.Path(__file__).resolve().parents[1]
POL = REPO / "policies"

POLICIES = {
    "agent-permissions.md": "AGENT-PERM",
    "security-policy.md": "SEC",
    "dependency-policy.md": "DEP",
    "data-retention.md": "RET",
    "skill-installation-policy.md": "SKILLINST",
    "exceptions-and-waivers-policy.md": "WAIVER",
    "budget-and-cost-policy.md": "BUDGET",
    "supply-chain-policy.md": "SUPPLY",
    "ci-hardening.md": "CI",
    "secure-sdlc-policy.md": "SSDLC",
    "mcp-and-tool-governance-policy.md": "MCP",
    "ai-governance-policy.md": "AIGOV",
    "data-handling-policy.md": "DATA",
}
SECTIONS = ["Purpose", "Scope", "Rules", "Rationale", "Exceptions"]
HEADER = ["ID", "Rule", "Enforcement", "Basis", "Waiver"]
ID_RE = re.compile(r"^([A-Z]+(?:-[A-Z]+)*)-R(\d+)$")
MANUAL_RE = re.compile(r"^manual \(owner: [^)]+\)$")
# Project-side artifacts (live in a consuming project, not in this repo).
PROJECT_PREFIXES = ("docs/eos/", ".eos/")
PATH_EXT = (".py", ".sh", ".json", ".yaml", ".yml", ".md", ".jsonl", "/")
RESEARCH = "docs/research/R-C-security-governance.md"


def parse_policy(name):
    text = (POL / name).read_text()
    sections = re.findall(r"^## (.+?)\s*$", text, re.M)
    rules = []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        rules.append(cells)
    header_idx = next((i for i, c in enumerate(rules) if c == HEADER), None)
    body = [] if header_idx is None else rules[header_idx + 2:]
    return text, sections, header_idx, body


def brace_expand(s):
    m = re.search(r"\{([^{}]*)\}", s)
    if not m:
        return [s]
    out = []
    for alt in m.group(1).split(","):
        out.extend(brace_expand(s[:m.start()] + alt.strip() + s[m.end():]))
    return out


def planned_patterns():
    """Backticked paths in the register and interface contract (planned deliverables)."""
    pats = set()
    for f in ("docs/factory/GAP_REGISTER.md", "docs/factory/INTERFACES.md"):
        for tok in re.findall(r"`([^`\n]+)`", (REPO / f).read_text()):
            for t in tok.split():
                for p in brace_expand(t):
                    p = p.rstrip(",;.")
                    if "/" in p and not p.startswith(("http", "--")):
                        pats.add(p.replace("**", "*"))
    return pats


def enforcement_paths(cell):
    return [t for t in re.findall(r"`([^`]+)`", cell)]


def all_rows():
    for name, prefix in POLICIES.items():
        _, _, _, body = parse_policy(name)
        for cells in body:
            yield name, prefix, cells


@pytest.mark.parametrize("name", sorted(POLICIES))
def test_required_sections_and_table(name):
    text, sections, header_idx, body = parse_policy(name)
    for sec in SECTIONS:
        assert sec in sections, f"{name}: missing section '## {sec}'"
    assert header_idx is not None, f"{name}: rules table header {HEADER} not found"
    assert body, f"{name}: no rules"
    assert f"Rule ID prefix: `{POLICIES[name]}`" in text, f"{name}: prefix line missing"
    rationale = text.split("## Rationale", 1)[1].split("\n## ", 1)[0]
    assert RESEARCH.rsplit("/", 1)[1] in rationale, f"{name}: Rationale must cite R-C"


def test_rule_ids_unique_and_prefixed():
    seen = {}
    for name, prefix, cells in all_rows():
        assert len(cells) == 5, f"{name}: row has {len(cells)} cells: {cells[:1]}"
        m = ID_RE.match(cells[0])
        assert m, f"{name}: bad rule ID {cells[0]!r}"
        assert m.group(1) == prefix, f"{name}: {cells[0]} should use prefix {prefix}"
        assert cells[0] not in seen, f"duplicate rule ID {cells[0]} ({name}, {seen[cells[0]]})"
        seen[cells[0]] = name
    assert len(seen) >= 80


def test_rule_ids_sequential_per_policy():
    for name, prefix in POLICIES.items():
        nums = [int(ID_RE.match(c[0]).group(2)) for c in parse_policy(name)[3]]
        assert nums == list(range(1, len(nums) + 1)), f"{name}: IDs not R1..Rn in order"


def test_every_rule_has_basis_waiver_and_enforcement():
    for name, _, cells in all_rows():
        rid, rule, enf, basis, waiver = cells
        assert rule, f"{rid}: empty rule"
        assert basis, f"{rid}: empty basis"
        assert waiver in ("yes", "no"), f"{rid}: Waiver must be yes or no"
        if not enforcement_paths(enf):
            assert MANUAL_RE.match(enf), f"{rid}: enforcement must be backticked paths or 'manual (owner: ...)': {enf!r}"
        else:
            assert "manual" not in enf.lower() or MANUAL_RE.match(enf), f"{rid}: mix of paths and manual"


def test_enforcement_paths_exist_or_are_planned():
    pats = planned_patterns()
    bad = []
    for name, _, cells in all_rows():
        rid, enf = cells[0], cells[2]
        for tok in enforcement_paths(enf):
            if not tok.endswith(PATH_EXT) and "/" not in tok:
                bad.append((rid, tok, "not a path"))
                continue
            if tok.startswith(PROJECT_PREFIXES):
                continue
            if (REPO / tok).exists():
                continue
            if any(fnmatch.fnmatch(tok, p) or fnmatch.fnmatch(tok.rstrip("/") + "/", p) for p in pats):
                continue
            bad.append((rid, tok, "missing and not in register or interface contract"))
    assert not bad, bad


def test_exceptions_section_consistent_with_waiver_column():
    """A rule listed as 'cannot be waived' must have Waiver = no, and vice versa for named IDs."""
    for name, prefix in POLICIES.items():
        text, _, _, body = parse_policy(name)
        exc = text.split("## Exceptions", 1)[1]
        no_ids = {c[0] for c in body if c[4] == "no"}
        if name == "exceptions-and-waivers-policy.md":
            assert no_ids == {c[0] for c in body}
            continue
        assert "exceptions-and-waivers-policy.md" in exc, f"{name}: Exceptions must link the waiver policy"
        if no_ids and len(no_ids) < len(body):
            assert "cannot be waived" in exc or "marked no" in exc, f"{name}: Exceptions must say which rules cannot be waived"
        for sent in re.split(r"(?<=\.)\s", exc):
            if "cannot be waived" not in sent:
                continue
            # shorthand lists such as "SEC-R1, R3, R6 and R7" or "R3 to R6": expand and check each is no
            ids = set()
            for m in re.finditer(rf"{prefix}-R(\d+)((?:(?:, | and | to )R\d+)*)", sent):
                prev = int(m.group(1))
                ids.add(f"{prefix}-R{prev}")
                for sep, n in re.findall(r"(, | and | to )R(\d+)", m.group(2)):
                    n = int(n)
                    rng = range(prev, n + 1) if sep == " to " else [n]
                    ids.update(f"{prefix}-R{k}" for k in rng)
                    prev = n
            if not ids:
                continue  # generic sentence ("rules marked no cannot be waived")
            assert ids == no_ids, f"{name}: unwaivable list {sorted(ids)} != Waiver=no rules {sorted(no_ids)}"


def test_thresholds_yaml():
    data = yaml.safe_load((POL / "factory-thresholds.yaml").read_text())
    expect = {"mutation_threshold": 70, "flake_runs": 5, "waiver_max_days": 90, "flag_expiry_days": 14,
              "review_max_rounds": 3, "loop_max_iterations": 5, "max_seconds": 3600, "max_cost_usd": 5}
    for k, v in expect.items():
        assert data[k] == v, k
    assert set(data["profiles"]) == {"lite", "standard", "strict"}
    assert len(data["legacy_agents"]) == 15
    for a in data["legacy_agents"]:
        assert (REPO / ".claude" / "agents" / f"{a}.md").is_file(), a
    assert "proposal" in (POL / "factory-thresholds.yaml").read_text().lower()


def test_waiver_days_match_policy_text():
    text = (POL / "exceptions-and-waivers-policy.md").read_text()
    assert "waiver_max_days" in text and "proposal" in text
