"""Wave 3A: spec-side templates fill to pass their lints, unfilled templates fail, skills wire the tools.

Templates are filled programmatically: every placeholder (`<...>` or `___`) outside HTML comments is
replaced by a plausible sample value. A template that gains a placeholder fails the fill helper until
this file is updated, so templates and lints cannot drift apart silently.
"""
import re
import shutil

import pytest

from conftest import REPO, run, script

T = REPO / "templates"
PRD_T = T / "PRD" / "prd-template.md"
ADR_T = T / "architecture-decision-record" / "adr-template.md"
DESIGN_T = T / "technical-specification" / "tech-spec-template.md"
PLAN_T = T / "test-plan" / "test-plan-template.md"
THREAT_T = T / "governance" / "THREAT-MODEL-template.md"
GOOD_SLO = REPO / "tests" / "fixtures" / "spec" / "good" / "slo.md"

_COMMENT = re.compile(r"<!--.*?-->", re.S)
_PLACE = re.compile(r"<[A-Za-z][^<>\n]*>|___")


def fill(text, values):
    """Replace placeholders outside HTML comments. values: {placeholder text: str or list consumed in order}."""
    values = {k: (list(v) if isinstance(v, list) else v) for k, v in values.items()}
    used = set()

    def sub(m):
        key = m.group(0)
        assert key in values, f"no sample value for placeholder {key!r}"
        v = values[key]
        used.add(key)
        if isinstance(v, list):
            assert v, f"sample list for {key!r} exhausted"
            return v.pop(0)
        return v
    out, pos = [], 0
    for c in _COMMENT.finditer(text):
        out.append(_PLACE.sub(sub, text[pos:c.start()]))
        out.append(c.group(0))
        pos = c.end()
    out.append(_PLACE.sub(sub, text[pos:]))
    for k, v in values.items():
        assert k in used, f"sample value for {k!r} is unused (template changed?)"
        assert not isinstance(v, list) or not v, f"sample list for {k!r} not fully consumed: {v}"
    return "".join(out)


PRD_VALUES = {
    "<feature or project name>": "Median helper",
    "<Who has the problem, what happens today, and the cost of leaving it. Two to four sentences.>":
        "Analysts using the stats module cannot compute a median, so they copy values into spreadsheets.",
    "<Named user groups and what each of them is trying to do.>": "Analysts who call the stats module from scripts.",
    "<Outcome the project must deliver.>": "Provide a median function in the stats module.",
    "<Something a reader might expect that this project will not do.>": "Weighted medians.",
    "<Must / Should / Could>": ["Must", "Must"],
    "<When trigger, the system shall response.>":
        "When a caller passes a non-empty list of numbers, the stats module shall return the median value.",
    "<If fault, then the system shall response.>":
        "If the list is empty, then the stats module shall raise a ValueError.",
    "<Observable pass or fail condition.>": ["median([1, 3, 2]) returns 2", "median([]) raises ValueError"],
    "<p95 latency or throughput target with unit>": "p95 <= 50 ms for a list of 10,000 values",
    "<availability or error-rate target with unit>": "0 uncaught exceptions across 1,000 fuzz cases",
    "<coverage or complexity target with unit>": "Line coverage >= 90 %",
    "<measurable security target with unit>": "0 high findings in the dependency scan",
    "<tool or test that measures it>": ["pytest benchmark", "property test", "coverage report", "dependency scanner"],
    "<TC-n or alert name>": ["TC-3", "TC-4", "TC-5", "TC-6"],
    "<Stack, deadline, budget, regulation, or integrations that are fixed.>": "Python standard library only.",
    "<Metric with a number, a unit and a time window.>":
        "100 % of analyst scripts in the sample set use median() instead of a spreadsheet within 30 days.",
    "<Question the requester still has to answer.>": "Should median() accept generators?",
    "<Person or role>": ["maintainer", "maintainer"],
    "<yes or no>": "no",
    "<Something treated as true without proof.>": "Inputs fit in memory.",
    "<unconfirmed or confirmed>": "confirmed",
    "<Domain term>": "Median",
    "<One-line definition used consistently in all documents.>": "The middle value of a sorted list.",
}

DESIGN_VALUES = {
    "<name>": "median helper",
    "<REQ and NFR ids this design covers, comma separated>": "REQ-1, REQ-2, NFR-1, NFR-2, NFR-3, NFR-4",
    "<ADR ids, or none yet>": "none yet",
    "<Diagram title>": "Median helper components",
    "<Component A>": "Stats module",
    "<Component B>": "Input validator",
    "<action label>": "validates input",
    # ___ fields in document order
    "___": [
        "Provide a median function with validated input.",                        # Goals
        "Weighted medians.",                                                      # Non-goals
        "Boxes are components; arrows are calls labelled with the action.",       # Legend
        "Computes the median (REQ-1, NFR-1, NFR-3).",                             # Stats module
        "Rejects empty lists (REQ-2, NFR-2, NFR-4).",                             # Input validator
        "The standard library statistics.median was chosen; a numpy dependency was rejected.",
        "Sample list", "Stats module", "no", "not stored",                        # data model row
        "N/A: a library function with no network interface.",                     # API contract
        "No trust boundary is crossed; inputs are type-checked.",                 # Security
        "Unit, property and perf tests in docs/eos/test-plan.md.",                # Testing
        "Ships as a new function in the next minor release.",                     # Rollout
        "Very large inputs are capped at 1,000,000 items.",                       # Risks
    ],
}

PLAN_VALUES = {
    "<feature>": "median helper",
    "<What this plan covers and which PRD it traces to.>": "The median function, traced to docs/eos/PRD.md.",
    "<Pick what is relevant: unit, integration, e2e, security, perf, property, accessibility. Say why the others are out.>":
        "Unit, property and perf; no network so no integration or e2e.",
    "<REQ or NFR id>": ["REQ-1", "REQ-2", "NFR-1, NFR-2", "NFR-3, NFR-4"],
    "<layer>": ["unit", "unit", "perf", "unit"],
    "<scenario>": ["median of [1, 3, 2]", "median of []", "10,000 values and 1,000 fuzz cases", "coverage and scan run"],
    "<expected result>": ["returns 2", "raises ValueError", "p95 <= 50 ms, 0 exceptions", ">= 90 % coverage, 0 high findings"],
    "<What is deliberately not tested, with the reason.>": "Weighted medians: a non-goal.",
}

ADR_VALUES = {
    "___": [
        "Use the standard library for the median",                               # title
        "maintainer", "reviewer", "median implementation", "REQ-1, NFR-1",      # Author Approver Topic Requirements
        "We need a median function for the stats module.",                       # Context
        "Which implementation computes the median within budget?",               # Problem
        "No new dependencies and p95 <= 50 ms for 10,000 values (NFR-1).",      # Drivers
        "statistics.median", "no dependency, tested", "slower than numpy",       # option 1 (chosen)
        "numpy.median", "fast", "new dependency", "adds a dependency for a small gain",
        "Dependency count, latency, maintenance.",                               # Evaluation criteria
        "Use statistics.median.",                                                # Decision
        "It meets the latency target without a dependency.",                     # Rationale
        "Slower than numpy on very large lists.",                                # Trade-offs
        "A future workload may need numpy; revisit then.",                       # Risks
        "no dependency to maintain.", "slower than numpy on very large lists.", # Consequences
        "A benchmark on 10,000 values met p95 <= 50 ms.",                        # Validation evidence
        "Benchmark test TC-3 runs in CI.",                                       # Confirmation
        "PRD REQ-1", "none",                                                     # Related
    ],
    "YYYY-MM-DD": "2026-12-01",
}


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def fill_adr(status="Proposed"):
    t = ADR_T.read_text(encoding="utf-8")
    t = t.replace("ADR-NNNN: ___", "ADR-0002: ___", 1).replace("**Status:** Proposed", f"**Status:** {status}", 1)
    t = t.replace("**Date:** YYYY-MM-DD", "**Date:** 2026-12-01")
    return fill(t, {"___": ADR_VALUES["___"]})


@pytest.fixture
def project(tmp_path):
    """tmp project with every template filled; docs under tmp_path/docs/eos."""
    d = tmp_path / "docs" / "eos"
    write(d / "PRD.md", fill(PRD_T.read_text(encoding="utf-8"), PRD_VALUES))
    write(d / "design.md", fill(DESIGN_T.read_text(encoding="utf-8"), DESIGN_VALUES))
    write(d / "test-plan.md", fill(PLAN_T.read_text(encoding="utf-8"), PLAN_VALUES))
    write(d / "adr" / "ADR-0002-use-stdlib.md", fill_adr("Accepted"))
    write(d / "threat-model.md", fill_threat())
    shutil.copy(GOOD_SLO, d / "slo.md")
    (tmp_path / "docs" / "eos" / "project.yaml").write_text("project_id: demo\nname: demo\nstatus: planned\n")
    return tmp_path, d


THREAT_VALUES = {
    "<project>": "median helper",
    "___": [
        "Input lists are not personal data.", "None stored.", "None held.",             # assets
        "Not applicable to a local library call.", "Callers are trusted code.",
        "Not applicable.", "None.",                                                      # adversaries
        "N/A: no identities, the function is a local library call.",                   # STRIDE
        "Callers could pass crafted objects; inputs are type-checked.",
        "N/A: no state changes or user actions are recorded.",
        "N/A: the function stores and logs nothing.",
        "Very large lists; input size is capped at 1,000,000 items.",
        "N/A: runs with caller privileges, no privilege boundary.",
        "Crafted input objects", "Type check in validator (REQ-2)", "Done",           # threat row
    ],
}


def fill_threat():
    return fill(THREAT_T.read_text(encoding="utf-8"), THREAT_VALUES)


def lint(name, *args):
    return run([script(f"validate/{name}.py"), *args])


# ---------------------------------------------------------------- PRD
def test_prd_unfilled_fails():
    p = lint("prd_lint", "--root", REPO, "--prd", PRD_T)
    assert p.returncode == 1 and "[PRD-PLACEHOLDER]" in p.out


def test_prd_filled_passes_prd_and_nfr_lint(project):
    root, d = project
    p = lint("prd_lint", "--root", root, "--docs", d)
    assert p.returncode == 0, p.out
    p = lint("nfr_lint", "--root", root, "--docs", d)
    assert p.returncode == 0, p.out


def test_prd_template_has_new_sections():
    t = PRD_T.read_text(encoding="utf-8")
    for needle in ("## Assumptions", "## Glossary", "| Priority |", "Measurement method", "EARS", "### Non-goals"):
        assert needle in t, needle


def test_prd_filled_without_assumptions_fails(project):
    root, d = project
    t = (d / "PRD.md").read_text(encoding="utf-8")
    write(d / "PRD.md", t.replace("| Assumption | Owner | Status |", "| Item | Owner | Status |"))
    p = lint("prd_lint", "--root", root, "--docs", d)
    assert p.returncode == 1 and "[REQ-R4]" in p.out


# ---------------------------------------------------------------- ADR
def test_adr_unfilled_fails(tmp_path):
    f = write(tmp_path / "ADR-0002-x.md", ADR_T.read_text(encoding="utf-8"))
    p = lint("adr_lint", "--root", tmp_path, "--file", f)
    assert p.returncode == 1 and "[ADR-PLACEHOLDER]" in p.out


@pytest.mark.parametrize("status", ["Proposed", "Accepted"])
def test_adr_filled_passes(tmp_path, status):
    f = write(tmp_path / "ADR-0002-x.md", fill_adr(status))
    p = lint("adr_lint", "--root", tmp_path, "--file", f)
    assert p.returncode == 0, p.out


def test_adr_author_cannot_approve(tmp_path):
    t = fill_adr("Accepted").replace("**Approver:** reviewer", "**Approver:** maintainer")
    f = write(tmp_path / "ADR-0002-x.md", t)
    p = lint("adr_lint", "--root", tmp_path, "--file", f)
    assert p.returncode == 1 and "[ARCH-R4]" in p.out


# ---------------------------------------------------------------- design, test plan, trace
def test_design_unfilled_fails():
    p = lint("design_lint", "--root", REPO, "--file", DESIGN_T)
    assert p.returncode == 1 and "[DESIGN-PLACEHOLDER]" in p.out


def test_design_filled_passes_design_lint_and_trace(project):
    root, d = project
    p = lint("design_lint", "--root", root, "--docs", d)
    assert p.returncode == 0, p.out
    p = lint("trace", "--root", root, "--docs", d)
    assert p.returncode == 0, p.out


def test_test_plan_unfilled_fails_trace(project):
    root, d = project
    write(d / "test-plan.md", PLAN_T.read_text(encoding="utf-8"))
    p = lint("trace", "--root", root, "--docs", d)
    assert p.returncode == 1 and "[TRACE-TEST]" in p.out


def test_test_plan_missing_requirement_fails_trace(project):
    root, d = project
    t = (d / "test-plan.md").read_text(encoding="utf-8").replace("REQ-2", "REQ-1")
    write(d / "test-plan.md", t)
    p = lint("trace", "--root", root, "--docs", d)
    assert p.returncode == 1 and "REQ-2" in p.out


def test_design_template_names_required_sections():
    t = DESIGN_T.read_text(encoding="utf-8")
    for needle in ("## Goals and non-goals", "## Alternatives considered", "```mermaid", "Legend:",
                   "| Entity | Owner | PII | Retention |"):
        assert needle in t, needle


# ---------------------------------------------------------------- threat model
def test_threat_unfilled_fails():
    p = lint("threat_lint", "--root", REPO, "--file", THREAT_T)
    assert p.returncode == 1
    assert "[THREAT-STRIDE]" in p.out and "[THREAT-TABLE]" in p.out


def test_threat_filled_passes(project):
    root, d = project
    p = lint("threat_lint", "--root", root, "--docs", d)
    assert p.returncode == 0, p.out


def test_threat_accepted_risk_needs_reason(project):
    root, d = project
    t = (d / "threat-model.md").read_text(encoding="utf-8").replace("| Done |", "| Accepted risk | |")
    write(d / "threat-model.md", t)
    p = lint("threat_lint", "--root", root, "--docs", d)
    assert p.returncode == 1 and "[THREAT-ACCEPTED]" in p.out


# ---------------------------------------------------------------- whole spec set through the gate
def test_filled_set_passes_design_gate_standard(project):
    root, d = project
    p = run([script("gate/design-gate.sh"), "--profile", "standard", "--no-verdict", "--root", root, "--docs", d])
    assert p.returncode == 0, p.out


def test_filled_set_passes_design_gate_lite(project):
    root, d = project
    p = run([script("gate/design-gate.sh"), "--profile", "lite", "--no-verdict", "--root", root, "--docs", d])
    assert p.returncode == 0, p.out


def test_unfilled_prd_fails_design_gate(project):
    root, d = project
    write(d / "PRD.md", PRD_T.read_text(encoding="utf-8"))
    p = run([script("gate/design-gate.sh"), "--profile", "lite", "--no-verdict", "--root", root, "--docs", d])
    assert p.returncode == 1 and "prd_lint" in p.out


def test_template_links_resolve():
    p = run([script("validate/links.py"), "--root", REPO])
    assert p.returncode == 0, p.out


# ---------------------------------------------------------------- skills
SKILLS = REPO / "skills"


def skill(name):
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


def test_skills_lint_passes():
    p = run([script("validate/skills_lint.py"), "--root", REPO])
    # other builders' skills may be in flight; ours must not be listed
    for name in ("eos-init", "eos-spec", "eos-adr", "eos-threat-model"):
        assert f"skills/{name}/SKILL.md" not in p.out, p.out


@pytest.mark.parametrize("name,needles", [
    ("eos-init", ["prd_lint.py", "nfr_lint.py", "verdict.py", "design-gate.sh", "requirements-analyst", "risk_tier"]),
    ("eos-spec", ["design-gate.sh", "prd_lint.py", "verdict.py", "verdict.py render", "design-goldfish", "design-elephant",
                  "spec-review-loop.sh", "nfr_lint.py", "docs/eos/slo.md", "eos-threat-model", "--role elephant"]),
    ("eos-adr", ["design-gate.sh", "adr_lint.py", "verdict.py", "design-goldfish", "eos-approve"]),
    ("eos-threat-model", ["threat_lint.py", "threat-modeler", "THREAT-MODEL-template.md", "design-gate.sh"]),
])
def test_skill_names_required_tools(name, needles):
    body = skill(name)
    for n in needles:
        assert n in body, f"{name} does not mention {n}"


@pytest.mark.parametrize("name", ["eos-init", "eos-spec", "eos-adr", "eos-threat-model"])
def test_skill_asks_clarifying_questions_and_references_exist(name):
    body = skill(name)
    assert "AskUserQuestion" in body and "specific question" in body.lower()
    for m in re.finditer(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", body):
        path = m.group(1).rstrip(".,")
        assert (REPO / path).exists(), f"{name} references missing {path}"
    for agent in re.findall(r"`((?:design-goldfish|design-elephant|requirements-analyst|threat-modeler|software-architect))`", body):
        assert (REPO / ".claude" / "agents" / f"{agent}.md").is_file(), agent


def test_eos_spec_no_longer_uses_general_purpose_or_hand_written_review():
    body = skill("eos-spec")
    assert "general-purpose" not in body
    assert "never hand-edited" in body
    assert "## Round" not in body


def test_skill_artifacts_under_docs_eos():
    for name in ("eos-init", "eos-spec", "eos-adr", "eos-threat-model"):
        assert "docs/eos/" in skill(name)
