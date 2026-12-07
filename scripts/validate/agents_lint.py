#!/usr/bin/env python3
"""Lint agent definitions in .claude/agents/*.md and their coverage of the factory catalog.

Each agent needs YAML frontmatter with: `name` (= file name), `description` (>= 40 chars with a
trigger such as "Use when"), `tools` (known tool names only; never `Agent`/`Task`: agents never
spawn agents), `model` (haiku | sonnet | opus | inherit). `.claude-plugin/plugin.json` `agents`
must list exactly these files. Every stage in registry/factory-catalog.yaml must name at least one
agent and only agents that exist; every eos_skills entry must exist under skills/.
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, parser
from skills_lint import frontmatter, split_tools

try:
    import yaml
except ImportError:  # pragma: no cover
    print("ERROR missing dependency (yaml)")
    sys.exit(2)

TOOLS = {"Read", "Write", "Edit", "Glob", "Grep", "Bash", "WebFetch", "WebSearch", "NotebookEdit",
         "TodoWrite", "Skill"}
MODELS = {"haiku", "sonnet", "opus", "inherit"}
TRIGGER = re.compile(r"(?i)use (it |this agent )?when|invoke when|when the user|dispatch(ed)? (when|for|at)")


def main():
    a = parser(__doc__).parse_args()
    root = pathlib.Path(a.root)
    r = Report("agents-lint")
    adir = root / ".claude" / "agents"
    files = sorted(adir.glob("*.md")) if adir.is_dir() else []
    if not files:
        r.error(".claude/agents/", "no agent files")
        return r.finish()
    names = set()
    for f in files:
        where = f"{f.relative_to(root)}"
        fm, _ = frontmatter(f.read_text())
        if not isinstance(fm, dict):
            r.error(where, "missing or invalid YAML frontmatter" + (f" ({fm})" if isinstance(fm, str) else ""))
            continue
        n0 = len(r.errors)
        if fm.get("name") != f.stem:
            r.error(where, f"name {fm.get('name')!r} != file name {f.stem!r}")
        desc = str(fm.get("description") or "")
        if len(desc) < 40 or not TRIGGER.search(desc):
            r.error(where, "description must be >= 40 chars and say when to use it ('Use when ...')")
        tools = split_tools(fm.get("tools") or "")
        if not tools:
            r.error(where, "tools missing (least privilege: list them)")
        for t in tools:
            base = t.split("(")[0]
            if base in {"Agent", "Task"}:
                r.error(where, "tools include Agent/Task: agents never spawn agents")
            elif base not in TOOLS and not base.startswith("mcp__"):
                r.error(where, f"unknown tool {t!r}")
        if re.search(r"review|verifier|auditor|gatekeeper", f.stem) and {t.split("(")[0] for t in tools} & {"Write", "Edit", "NotebookEdit"}:
            r.error(where, "reviewer/verifier/auditor agents must not have Write or Edit (no self-fixing)")
        if str(fm.get("model")) not in MODELS:
            r.error(where, f"model {fm.get('model')!r} not in {sorted(MODELS)}")
        names.add(f.stem)
        if len(r.errors) == n0:
            r.ok()
    pj = root / ".claude-plugin" / "plugin.json"
    if pj.is_file():
        listed = {pathlib.Path(p).stem for p in json.loads(pj.read_text()).get("agents", [])}
        on_disk = {f.stem for f in files}
        for m in sorted(on_disk - listed):
            r.error("plugin.json", f"agent {m} exists but is not listed in 'agents'")
        for m in sorted(listed - on_disk):
            r.error("plugin.json", f"agent {m} listed but file missing")
    cat = root / "registry" / "factory-catalog.yaml"
    if cat.is_file():
        data = yaml.safe_load(cat.read_text()) or {}
        skills = {d.name for d in (root / "skills").iterdir() if d.is_dir()} if (root / "skills").is_dir() else set()
        for st in data.get("stages", []):
            sid = st.get("id", "?")
            agents = st.get("eos_agents") or []
            if not agents:
                r.error(f"catalog:{sid}", "no eos_agents")
            for ag in agents:
                if ag not in names:
                    r.error(f"catalog:{sid}", f"agent {ag!r} does not exist")
            for sk in st.get("eos_skills") or []:
                if sk not in skills:
                    r.error(f"catalog:{sid}", f"skill {sk!r} does not exist")
            for ext in st.get("external") or []:
                if not isinstance(ext.get("licence_verified"), bool) or not ext.get("licence"):
                    r.error(f"catalog:{sid}", f"external {ext.get('name')!r} needs licence and licence_verified")
            r.ok()
    return r.finish()


if __name__ == "__main__":
    sys.exit(main())
