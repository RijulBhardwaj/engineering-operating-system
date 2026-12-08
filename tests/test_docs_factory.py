"""Checks for the factory docs under docs/factory (offline).

Covers: required pages and sections exist, relative links resolve, backticked repo paths and
script names exist, policy rule IDs cited exist in policies/, stage names and cap defaults match
stages.yaml and factory-thresholds.yaml, and the style rules (no exclamation marks, no emoji).
"""
import pathlib
import re

import pytest
import yaml

REPO = pathlib.Path(__file__).resolve().parents[1]
DOCS = REPO / "docs" / "factory"
OWNED = ["FACTORY.md", "OPERATING.md", "ELEPHANT_GOLDFISH.md", "THREAT_MODEL.md", "LIMITATIONS.md"]
TEXT = {n: (DOCS / n).read_text(encoding="utf-8") for n in OWNED}

LINK = re.compile(r"!?\[[^\]]*\]\(\s*(<[^>]+>|[^)\s]+)(?:\s+\"[^\"]*\")?\s*\)")
FENCE = re.compile(r"^\s*(```|~~~)")
TICK = re.compile(r"`([^`\n]+)`")
RULE_ID = re.compile(r"\b[A-Z]+(?:-[A-Z]+)*-R\d+\b")
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐✅❌]")

REQUIRED_HEADINGS = {
    "FACTORY.md": ["Architecture", "Stage map", "Artifact map", "Policies map", "Loops and caps",
                   "Escalation and human approval points", "Profiles: lite, standard, strict",
                   "Adopt in an existing repository", "Extend the factory", "Worked example and evals"],
    "OPERATING.md": ["Install", "First run", "Daily procedures", "Runbook: common failures",
                     "Loop cap hit (exit 10 to 15)", "STALE verdict", "Escalation open",
                     "Gate skip fails a required layer", "CI setup"],
    "ELEPHANT_GOLDFISH.md": ["The pattern", "Why", "How it is bound mechanically", "What each catches", "Limits"],
    "THREAT_MODEL.md": ["Assets and trust boundaries", "T1 Prompt injection via repository content",
                        "T2 Test gaming and gate weakening", "T3 Forged or replayed verdicts and approvals",
                        "T4 Permission widening and self-modification", "T5 Supply chain: dependencies, plugins, skills, MCP servers",
                        "Residual risk summary"],
    "LIMITATIONS.md": ["1. Verified offline", "2. Needs a live Claude Code session",
                       "3. Needs an external tool or network", "4. Proposal-grade (design decisions, not sourced standards)"],
}


def prose_lines(text, keep_fences=False):
    in_fence = False
    for n, line in enumerate(text.splitlines(), 1):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence and not keep_fences:
            continue
        yield n, line


def headings(text):
    return {m.group(2).strip() for m in re.finditer(r"^(#{1,6})\s+(.*)$", text, re.M)}


def basenames():
    names = set()
    for base in ("scripts", "hooks"):
        for p in (REPO / base).rglob("*"):
            if p.is_file():
                names.add(p.name)
    return names


@pytest.mark.parametrize("name", OWNED)
def test_page_exists_and_has_sections(name):
    assert (DOCS / name).is_file()
    have = headings(TEXT[name])
    for h in REQUIRED_HEADINGS[name]:
        assert h in have, f"{name}: missing heading {h!r}"


@pytest.mark.parametrize("name", OWNED)
def test_relative_links_resolve(name):
    bad = []
    for n, line in prose_lines(TEXT[name]):
        for m in LINK.finditer(re.sub(r"`[^`\n]*`", "", line)):
            t = m.group(1).strip("<>")
            if re.match(r"^[a-z][a-z0-9+.-]*:", t) or t.startswith("#"):
                continue
            path = t.split("#", 1)[0]
            if path and not (DOCS / path).resolve().exists():
                bad.append(f"{name}:{n}: {t}")
    assert not bad, "unresolved links:\n" + "\n".join(bad)


@pytest.mark.parametrize("name", OWNED)
def test_backticked_repo_paths_exist(name):
    bad = []
    for n, line in prose_lines(TEXT[name], keep_fences=True):
        for m in TICK.finditer(line):
            tok = m.group(1).strip()
            if re.search(r"[<>*{}$|]", tok) or " " in tok.split("#")[0].strip() and not tok.startswith(("scripts/", "docs/", "policies/", "skills/", ".claude/", "hooks/", "schemas/", "tests/", "templates/", "workflows/", "evals/", "examples/")):
                continue
            path = tok.split()[0].rstrip(",.;:")
            if re.match(r"^(scripts|policies|skills|schemas|templates|workflows|hooks|tests|\.claude/agents|\.claude/rules|\.github)/", path):
                if "<" in path or "NN-" in path or path.endswith("/"):
                    # directory references and patterns: check the parent exists
                    path = path.split("NN-")[0].rstrip("/")
                if not (REPO / path).exists():
                    bad.append(f"{name}:{n}: {path}")
    assert not bad, "missing repo paths:\n" + "\n".join(bad)


@pytest.mark.parametrize("name", OWNED)
def test_script_names_exist(name):
    known = basenames()
    # names the docs mention that are not files in the plugin (project files, examples, tool names)
    ignore = {"approvals.jsonl", "waivers.jsonl", "escalations.jsonl", "run-state.json", "gate-report.json",
              "features.json", "flags.json", "project.yaml", "settings.json", "plugin.json", "hooks.json",
              "validate.yml", "security.yml", "main.json", "dep-allowlist.txt", "MEMORY.md",
              "baseline.json", "stages.yaml", "factory-thresholds.yaml", "all.sh"}
    bad = []
    for n, line in prose_lines(TEXT[name], keep_fences=True):
        for m in TICK.finditer(line):
            first = m.group(1).strip().split()[0].rstrip(",.;:") if m.group(1).strip() else ""
            if "/" in first or not re.match(r"^[A-Za-z0-9_.-]+\.(py|sh)$", first):
                continue
            if first not in known and first not in ignore and not first.startswith("NN-"):
                bad.append(f"{name}:{n}: {first}")
    assert not bad, "unknown script names:\n" + "\n".join(bad)


def test_rule_ids_exist_in_policies():
    policy_text = "\n".join(p.read_text(encoding="utf-8") for p in (REPO / "policies").glob("*.md"))
    defined = set(RULE_ID.findall(policy_text))
    bad = []
    for name, text in TEXT.items():
        for n, line in prose_lines(text, keep_fences=True):
            for rid in RULE_ID.findall(line):
                if rid not in defined:
                    bad.append(f"{name}:{n}: {rid}")
    assert not bad, "rule IDs not defined in policies/:\n" + "\n".join(bad)


def test_stage_map_matches_stages_yaml():
    stages = yaml.safe_load((REPO / "scripts/factory/stages.yaml").read_text())["stages"]
    assert len(stages) == 12
    rows = re.findall(r"^\|\s*(\d+)\s*\|\s*([a-z ]+?)\s*\|", TEXT["FACTORY.md"], re.M)
    got = {int(i): n for i, n in rows}
    for s in stages:
        assert got.get(s["id"]) == s["name"], f"stage {s['id']} {s['name']!r} not in FACTORY.md stage map (got {got.get(s['id'])!r})"


def test_caps_match_thresholds_file():
    th = yaml.safe_load((REPO / "policies/factory-thresholds.yaml").read_text())
    f = TEXT["FACTORY.md"]
    for key in ("review_max_rounds", "loop_max_iterations", "max_seconds", "max_cost_usd"):
        assert f"`{key}` {th[key]}" in f, f"FACTORY.md does not state {key} = {th[key]}"
    lim = TEXT["LIMITATIONS.md"]
    for key in ("mutation_threshold", "flake_runs", "waiver_max_days", "flag_expiry_days"):
        assert f"`{key}` {th[key]}" in lim, f"LIMITATIONS.md does not state {key} = {th[key]}"


def test_profiles_match_thresholds_file():
    th = yaml.safe_load((REPO / "policies/factory-thresholds.yaml").read_text())
    assert set(th["profiles"]) == {"lite", "standard", "strict"}
    assert th["profiles"]["lite"]["skip_lints"] == ["design_lint", "nfr_lint", "threat_lint"]
    assert th["profiles"]["strict"]["min_attestation"] == "audit"
    f = TEXT["FACTORY.md"]
    assert "`strict` if `risk_tier: high`" in f and "`lite` if `size: small` and `risk_tier: low`" in f


def test_approval_scopes_and_escalation_reasons_are_real():
    skill = (REPO / "skills/eos-approve/SKILL.md").read_text()
    for scope in ("ship", "adr:", "escalation:", "waiver:", "gate-change", "permission-change"):
        assert scope in skill
        assert scope in TEXT["FACTORY.md"]
    esc = (REPO / "scripts/factory/escalate.py").read_text()
    for reason in ("loop_cap", "repeat_failure", "no_progress", "wall_clock", "cost", "oscillation", "review_rounds", "manual"):
        assert reason in esc, reason
        assert reason in TEXT["FACTORY.md"], reason


def test_runner_subcommands_in_docs_exist():
    help_text = (REPO / "scripts/factory/run.py").read_text()
    for sub in re.findall(r"run\.py (init|status|enter|check|advance|resume|caps|escalate|resolve|walk)\b",
                          "\n".join(TEXT.values())):
        assert f'"{sub}"' in help_text or f"'{sub}'" in help_text, sub


def test_goldfish_agents_named_are_read_only_files():
    for agent in ("design-goldfish", "design-elephant", "code-goldfish", "plan-goldfish", "requirements-analyst",
                  "threat-modeler", "sre-reviewer"):
        f = REPO / ".claude/agents" / f"{agent}.md"
        assert f.is_file(), agent
        fm = f.read_text().split("---")[1]
        assert re.search(r"^tools:\s*Read, Grep, Glob\s*$", fm, re.M) or agent in ("threat-modeler", "sre-reviewer"), agent
    assert "memory: project" in (REPO / ".claude/agents/design-elephant.md").read_text()


@pytest.mark.parametrize("name", OWNED)
def test_style_no_exclamation_no_emoji(name):
    bad = []
    for n, line in prose_lines(TEXT[name]):
        stripped = re.sub(r"`[^`\n]*`", "", line)
        stripped = re.sub(r"\(https?://[^)]*\)", "", stripped)
        if "!" in stripped.replace("![", ""):
            bad.append(f"{name}:{n}: exclamation mark")
        if EMOJI.search(line):
            bad.append(f"{name}:{n}: emoji")
    assert not bad, "\n".join(bad)


def test_mermaid_block_is_present_and_nodes_defined():
    m = re.search(r"```mermaid\n(.*?)```", TEXT["FACTORY.md"], re.S)
    assert m, "no mermaid block in FACTORY.md"
    body = m.group(1)
    assert body.lstrip().startswith("flowchart")
    defined = set(re.findall(r"^\s*([a-z]+)\[", body, re.M))
    used = set()
    for a, b in re.findall(r"^\s*([a-z]+)\s*[-.]+>?\|?[^|\n]*\|?\s*>?\s*([a-z]+)\s*$", body, re.M):
        used.update((a, b))
    for a, b in re.findall(r"^\s*([a-z]+)\s+-{1,2}>(?:\|[^|]*\|)?\s*([a-z]+)\s*$", body, re.M):
        used.update((a, b))
    for a, b in re.findall(r"^\s*([a-z]+)\s+-\.->(?:\|[^|]*\|)?\s*([a-z]+)\s*$", body, re.M):
        used.update((a, b))
    assert used and used <= defined, f"undefined mermaid nodes: {used - defined}"


def test_limitations_names_live_and_external_gaps():
    t = TEXT["LIMITATIONS.md"]
    for needle in ("SubagentStop", "memory: project", "claude plugin eval", "format unverified", "gitleaks", "mutmut"):
        assert needle in t, needle
