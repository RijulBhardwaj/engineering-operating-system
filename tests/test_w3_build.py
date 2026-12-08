"""Wave 3B: build-side skills reference real scripts and real flags (G-049, G-050, G-058, G-059, G-061).

Every inline code span in the six skills that names a scripts/*.sh|py file is checked: the file must
exist and every --flag in the span must appear in the --help output of a script named in that span
(for scripts with subcommands, the help of each subcommand named in the span is added).
"""
import functools
import pathlib
import re
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILLS = ["eos", "eos-build-loop", "eos-review", "eos-validate", "eos-refactor", "eos-test-design"]
SPAN = re.compile(r"`([^`\n]+)`")
SCRIPT = re.compile(r"scripts/[\w./-]*\w\.(?:sh|py)")
FLAG = re.compile(r"(?<![\w-])--[a-z][\w-]*")
SUBS = {"write", "check", "render", "list", "init", "status", "enter", "advance", "resume", "caps",
        "escalate", "resolve", "walk"}
# Flags that belong to tools other than the named script inside the same span.
FOREIGN = {"--stat", "--no-verify"}


def text(skill):
    return (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")


def spans():
    out = []
    for s in SKILLS:
        for m in SPAN.finditer(text(s)):
            scripts = SCRIPT.findall(m.group(1))
            if scripts:
                out.append((s, m.group(1), scripts))
    return out


@functools.lru_cache(maxsize=None)
def helptext(script, sub=""):
    path = ROOT / script
    cmd = ["bash", str(path)] if script.endswith(".sh") else [sys.executable, str(path)]
    cmd += ([sub] if sub else []) + ["--help"]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=60, cwd=ROOT)
    return p.stdout + p.stderr


CASES = spans()


def test_cases_found():
    assert len(CASES) >= 25


@pytest.mark.parametrize("skill,span,scripts", CASES)
def test_script_exists_and_flags_in_help(skill, span, scripts):
    helps = []
    for sc in scripts:
        assert (ROOT / sc).is_file(), f"{skill}: {sc} does not exist"
        helps.append(helptext(sc))
        for word in re.findall(r"[a-z]+", span):
            if word in SUBS:
                helps.append(helptext(sc, word))
    blob = "\n".join(helps)
    for flag in set(FLAG.findall(span)) - FOREIGN:
        assert re.search(re.escape(flag) + r"(?![\w-])", blob), f"{skill}: {flag} not in --help of {scripts} (span: {span[:80]})"


@pytest.mark.parametrize("skill", SKILLS)
def test_other_referenced_paths_exist(skill):
    t = text(skill)
    for m in re.finditer(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]*\w)", t):
        assert (ROOT / m.group(1)).exists(), f"{skill}: missing {m.group(1)}"


def test_new_skills_exist():
    for s in ("eos-refactor", "eos-test-design"):
        assert (ROOT / "skills" / s / "SKILL.md").is_file()


def test_templates_exist():
    for p in ("templates/technical-specification/progress-template.md",
              "templates/technical-specification/refactor-plan.md",
              "templates/governance/goldfish-code-rubric.md"):
        assert (ROOT / p).is_file()


def test_build_loop_names_required_items():
    t = text("eos-build-loop")
    for needle in ("tasks_lint.py", "guard-tests.sh", "deps-check.sh", "--max-seconds", "run.py", "escalate.py",
                   "features.json", "progress", "init.sh", "git worktree", "build-fix-loop.sh"):
        assert needle in t, needle


def test_review_names_required_items():
    t = text("eos-review")
    for needle in ("findings_lint.py", "verdict.py", "code-goldfish", "design-elephant", "goldfish-code-rubric.md",
                   "--require goldfish,elephant", "surviving mutant", "escalate.py", "review_rounds"):
        assert needle in t, needle


def test_router_names_run_status():
    assert "run.py" in text("eos") and "status" in text("eos")


def test_iac_plan_review_section():
    t = text("eos-validate")
    assert re.search(r"^## iac-plan-review\s*$", t, re.M)
    sec = t.split("## iac-plan-review", 1)[1].split("\n## ", 1)[0]
    assert "terraform show -json" in sec and "cloud-engineer" in sec and "never run `apply`" in sec


@pytest.mark.parametrize("skill", ["eos-build-loop", "eos-refactor", "eos-test-design"])
def test_forbids_test_weakening_and_points_to_guard(skill):
    t = text(skill)
    assert re.search(r"(?i)never (skip|delete)", t)
    assert "weaken" in t
    assert "guard-tests.sh" in t


@pytest.mark.parametrize("skill", ["eos-build-loop", "eos-refactor", "eos-test-design", "eos-review"])
def test_escalates_instead_of_looping(skill):
    assert "scripts/factory/escalate.py" in text(skill)


def test_refactor_names_refactor_check():
    assert "refactor-check.sh" in text("eos-refactor")


def test_skills_lint_passes():
    p = subprocess.run([sys.executable, str(ROOT / "scripts/validate/skills_lint.py"), "--root", str(ROOT)],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stdout + p.stderr
