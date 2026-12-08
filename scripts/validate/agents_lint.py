#!/usr/bin/env python3
"""Lint .claude/agents/*.md.

- Every agent file is listed in .claude-plugin/plugin.json `agents`, and every listed file exists.
- Frontmatter is checked only for files that have it; agents named in `legacy_agents`
  (policies/factory-thresholds.yaml, overridable by project.yaml thresholds) are exempt.
- `--require-readonly NAMES` (comma separated): the agent must have frontmatter whose `tools` is
  a subset of Read, Grep, Glob and must not set `permissionMode: bypassPermissions`.
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, load_thresholds, main, parser, rel  # noqa: E402
from _md import frontmatter  # noqa: E402

READONLY_TOOLS = {"Read", "Grep", "Glob"}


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
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    rep = Report("agents-lint")
    legacy = set(load_thresholds(root).get("legacy_agents") or [])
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
    return rep.finish(a.json)


if __name__ == "__main__":
    main(run)
