"""Workflow pages cover every stage in scripts/factory/stages.yaml (offline)."""
import pathlib
import re

import yaml

REPO = pathlib.Path(__file__).resolve().parents[1]
WF = REPO / "workflows"
STAGES = yaml.safe_load((REPO / "scripts/factory/stages.yaml").read_text())["stages"]
PAGES = {p: p.read_text() for p in WF.rglob("README.md")}
ALL = "\n".join(PAGES.values())
STAGE_PAGE = (WF / "factory-stages/README.md").read_text()
INDEX = (WF / "README.md").read_text()


def exit_strings(entry):
    """Yield strings that must appear verbatim in the stage page for one exit entry."""
    if "cmd" in entry:
        yield entry["cmd"]
    elif "exists" in entry:
        yield f"exists: {entry['exists']}"
    elif "contains" in entry:
        yield entry["contains"]["file"]
        yield entry["contains"]["pattern"]
    elif "json_prefix" in entry:
        j = entry["json_prefix"]
        yield j["file"]
        yield j["prefix"]
    elif "for_each_adr" in entry:
        yield entry["for_each_adr"]
    elif "branch" in entry:
        b = entry["branch"]
        yield f"exists: {b['exists']}".replace("exists: ", "")
        for e in b["then"] + b["else"]:
            yield from exit_strings(e)


def section(stage):
    m = re.search(rf"^## Stage {stage['id']}: {re.escape(stage['name'])}\n(.*?)(?=^## |\Z)", STAGE_PAGE, re.S | re.M)
    assert m, f"no section for stage {stage['id']} {stage['name']}"
    return m.group(1)


def test_twelve_stages():
    assert [s["id"] for s in STAGES] == list(range(1, 13))


def test_each_stage_has_section_and_required_headings():
    for s in STAGES:
        body = section(s)
        for h in ("Purpose", "Runs", "Entry", "Exit", "Artifacts", "Loop edges", "Escalation",
                  "Human approval", "Review points", "Failure modes"):
            assert f"**{h}.**" in body, f"stage {s['id']} missing {h}"


def test_exit_commands_and_runs_appear_in_section():
    for s in STAGES:
        body = section(s)
        for e in s["exit"]:
            for text in exit_strings(e):
                assert text in body, f"stage {s['id']}: {text!r} not in section"
        for r in s["runs"]:
            kind, _, name = r.partition(":")
            name = re.split(r"[ (]", name)[0].split("/")[-1] if kind in ("skill", "agent", "script") else name
            if kind == "human":
                assert name.split(" (")[0] in body or "human" in body.lower()
            else:
                assert name in body, f"stage {s['id']}: {r!r} not in section"


def test_index_stage_map_matches_yaml():
    rows = re.findall(r"^\| (\d+) \| ([^|]+?) \|", INDEX, re.M)
    assert [(int(n), name) for n, name in rows] == [(s["id"], s["name"]) for s in STAGES]
    for s in STAGES:
        for r in s["runs"]:
            kind, _, name = r.partition(":")
            if kind in ("skill", "agent"):
                assert re.split(r"[ (]", name)[0] in INDEX, r


def test_caps_documented():
    for term in ("review_max_rounds", "loop_max_iterations", "elephant", "goldfish"):
        assert term in STAGE_PAGE


def test_relative_links_resolve():
    for page, text in PAGES.items():
        for target in re.findall(r"\]\(([^)\s]+)\)", text):
            if re.match(r"[a-z]+:", target) or target.startswith("#"):
                continue
            path = target.split("#")[0]
            assert (page.parent / path).exists(), f"{page.relative_to(REPO)}: broken link {target}"
        for target in re.findall(r"\]\(([^)\s]*)#([^)\s]+)\)", text):
            f, anchor = target
            dest = page if not f else (page.parent / f)
            if dest.suffix == ".md" and dest.exists():
                heads = {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-")
                         for h in re.findall(r"^#+ (.+)$", dest.read_text(), re.M)}
                assert anchor in heads, f"{page.relative_to(REPO)}: bad anchor {f}#{anchor}"
