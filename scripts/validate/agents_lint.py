#!/usr/bin/env python3
"""Lint .claude/agents/*.md.

- Every agent file is listed in .claude-plugin/plugin.json `agents`, and every listed file exists.
- Frontmatter is checked only for files that have it; agents named in `legacy_agents`
  (policies/factory-thresholds.yaml, overridable by project.yaml thresholds) are exempt.
- `--require-readonly NAMES` (comma separated): the agent must have frontmatter whose `tools` is
  a subset of Read, Grep, Glob and must not set `permissionMode: bypassPermissions`.
- `--strict` (used by all.sh on this repo; no legacy exemption): every agent needs `description`
  >= 40 chars with a trigger ("Use when ..."), pinned known `tools` without Agent/Task (agents never
  spawn agents), `model` in haiku|sonnet|opus|inherit, `effort` (if set) in low|medium|high|xhigh|max
  (Claude Code ignores unknown values silently, so a typo would go unnoticed), and reviewer/verifier/auditor/goldfish agents
  never get Write or Edit. Every stage in registry/factory-catalog.yaml names existing agents and
  skills, and each external entry records its licence.
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, load_thresholds, main, parser, rel  # noqa: E402
from _md import frontmatter  # noqa: E402

READONLY_TOOLS = {"Read", "Grep", "Glob"}
KNOWN_TOOLS = {"Read", "Write", "Edit", "Glob", "Grep", "Bash", "WebFetch", "WebSearch", "NotebookEdit",
               "TodoWrite", "Skill"}
MODELS = {"haiku", "sonnet", "opus", "inherit"}
EFFORTS = {"low", "medium", "high", "xhigh", "max"}
TRIGGER = re.compile(r"(?i)use (it |this agent )?(when|at|for|after|before)|invoke when|when the user|dispatch(ed)? (when|for|at)")
NO_WRITE = re.compile(r"review|verifier|auditor|gatekeeper|goldfish|elephant|modeler")


def strict_checks(rep, where, name, fm):
    desc = str(fm.get("description") or "")
    if len(desc) < 40 or not TRIGGER.search(desc):
        rep.finding("AGENT-TRIGGER", "error", where, 0, "description must be >= 40 chars and say when to use it ('Use when ...')")
    tools = tool_list(fm.get("tools")) or []
    if not tools:
        rep.finding("AGENT-TOOLS", "error", where, 0, "tools missing (least privilege: list them)")
    bases = {t.split("(")[0] for t in tools}
    if bases & {"Agent", "Task"}:
        rep.finding("AGENT-SPAWN", "error", where, 0, "tools include Agent/Task: agents never spawn agents")
    for t in sorted(bases - KNOWN_TOOLS - {"Agent", "Task"}):
        if not t.startswith("mcp__"):
            rep.finding("AGENT-TOOLS", "error", where, 0, f"unknown tool {t!r}")
    if NO_WRITE.search(name) and bases & {"Write", "Edit", "NotebookEdit"}:
        rep.finding("AGENT-SELF-FIX", "error", where, 0, "reviewer agents must not have Write or Edit (no self-fixing)")
    if str(fm.get("model")) not in MODELS:
        rep.finding("AGENT-MODEL", "error", where, 0, f"model {fm.get('model')!r} not in {sorted(MODELS)}")
    if "effort" in fm and str(fm.get("effort")) not in EFFORTS:
        rep.finding("AGENT-EFFORT", "error", where, 0, f"effort {fm.get('effort')!r} not in {sorted(EFFORTS)}")


def catalog_checks(rep, root, names):
    cat = root / "registry" / "factory-catalog.yaml"
    if not cat.is_file():
        return
    import yaml
    data = yaml.safe_load(cat.read_text(encoding="utf-8")) or {}
    skills = {d.name for d in (root / "skills").iterdir() if d.is_dir()} if (root / "skills").is_dir() else set()
    for st in data.get("stages", []):
        sid = f"catalog:{st.get('id', '?')}"
        if not st.get("eos_agents"):
            rep.finding("CATALOG-AGENTS", "error", sid, 0, "no eos_agents")
        for ag in st.get("eos_agents") or []:
            if ag not in names:
                rep.finding("CATALOG-AGENTS", "error", sid, 0, f"agent {ag!r} does not exist")
        for sk in st.get("eos_skills") or []:
            if sk not in skills:
                rep.finding("CATALOG-SKILLS", "error", sid, 0, f"skill {sk!r} does not exist")
        for ext in st.get("external") or []:
            if not isinstance(ext.get("licence_verified"), bool) or not ext.get("licence"):
                rep.finding("CATALOG-LICENCE", "error", sid, 0, f"external {ext.get('name')!r} needs licence and licence_verified")
        rep.ok()


def tool_list(v):
    if v is None:
        return None
    if isinstance(v, str):
        return [t.strip() for t in v.split(",") if t.strip()]
    if isinstance(v, list):
        return [str(t).strip() for t in v]
    return None


def listed_agents(root, rep):
    pj = root / ".claude-plugin" / "plugin.json"
    if not pj.is_file():
        rep.error(rel(pj, root), "plugin.json not found; cannot check agent listing")
        return None
    try:
        agents = json.loads(pj.read_text(encoding="utf-8")).get("agents", [])
    except ValueError as e:
        rep.error(rel(pj, root), f"invalid JSON: {e}")
        return None
    if isinstance(agents, str):
        agents = [agents]
    return {str(pathlib.PurePosixPath(a.removeprefix("./"))) for a in agents}


def run():
    ap = parser("Lint .claude/agents/*.md.", project=True)
    ap.add_argument("--require-readonly", default="", help="comma separated agent names that must be read-only")
    ap.add_argument("--strict", action="store_true", help="quality rules for every agent and the factory catalog")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    rep = Report("agents-lint")
    legacy = set() if a.strict else set(load_thresholds(root).get("legacy_agents") or [])
    adir = root / ".claude" / "agents"
    files = sorted(adir.glob("*.md")) if adir.is_dir() else []
    listed = listed_agents(root, rep)
    required = {n.strip() for n in a.require_readonly.split(",") if n.strip()}
    seen = set()
    for f in files:
        name, where = f.stem, rel(f, root)
        seen.add(name)
        if listed is not None and where not in listed:
            rep.finding("AGENT-UNLISTED", "error", where, 0, "not listed in .claude-plugin/plugin.json agents")
        try:
            fm, _ = frontmatter(f.read_text(encoding="utf-8"))
        except ValueError as e:
            rep.finding("AGENT-FRONTMATTER", "error", where, 0, str(e))
            continue
        if name in legacy and name not in required:
            rep.ok()
            continue
        if a.strict and not fm:
            rep.finding("AGENT-FRONTMATTER", "error", where, 0, "missing YAML frontmatter")
            continue
        if a.strict:
            strict_checks(rep, where, name, fm)
        if fm:
            if fm.get("name") != name:
                rep.finding("AGENT-NAME", "error", where, 0, f"frontmatter name {fm.get('name')!r} != file name {name!r}")
            if not isinstance(fm.get("description"), str) or not fm["description"].strip():
                rep.finding("AGENT-DESC", "error", where, 0, "frontmatter needs a non-empty description")
            tools = tool_list(fm.get("tools"))
            if "tools" in fm and tools is None:
                rep.finding("AGENT-TOOLS", "error", where, 0, "tools must be a string or list")
            mt = fm.get("maxTurns")
            if "maxTurns" in fm and (not isinstance(mt, int) or isinstance(mt, bool) or mt < 1):
                rep.finding("AGENT-MAXTURNS", "error", where, 0, "maxTurns must be a positive integer")
            if fm.get("permissionMode") == "bypassPermissions":
                rep.finding("AGENT-BYPASS", "error", where, 0, "permissionMode is bypassPermissions")
        if name in required:
            if not fm:
                rep.finding("AGENT-READONLY", "error", where, 0, "read-only agent needs frontmatter with tools")
            else:
                tools = tool_list(fm.get("tools"))
                if tools is None:
                    rep.finding("AGENT-READONLY", "error", where, 0, "read-only agent must pin `tools`")
                else:
                    extra = sorted(set(tools) - READONLY_TOOLS)
                    if extra:
                        rep.finding("AGENT-READONLY", "error", where, 0,
                                    f"read-only agent has non-read tools: {', '.join(extra)}")
        rep.ok()
    for n in sorted(required - seen):
        rep.finding("AGENT-MISSING", "error", f".claude/agents/{n}.md", 0, "required read-only agent not found")
    if listed is not None:
        for l in sorted(listed):
            if l.startswith(".claude/agents/") and not (root / l).is_file():
                rep.finding("AGENT-LISTED-MISSING", "error", l, 0, "listed in plugin.json but file missing")
    if a.strict:
        catalog_checks(rep, root, seen)
    return rep.finish(a.json)


if __name__ == "__main__":
    main(run)
