#!/usr/bin/env bash
# Build downloadable packages of Engineering OS into dist/ (or --out DIR).
#
# Usage: build.sh [--out DIR]
#   engineering-os-skill-<version>.zip   standalone Claude skill: upload in Claude (Settings > Capabilities >
#                                        Skills) or unzip into ~/.claude/skills/. One folder, engineering-os/,
#                                        with SKILL.md, references/ (stage guides, policies, agent briefs), scripts/.
#   engineering-os-plugin-<version>.zip  the Claude Code plugin (manifest, skills, agents, hooks, scripts,
#                                        policies, templates): unzip and `claude --plugin-dir <dir>`, or add as a
#                                        local marketplace.
# Version comes from .claude-plugin/plugin.json. Deterministic file order; no network. Exit 0 ok, 2 bad usage.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OUT="$ROOT/dist"
while [ $# -gt 0 ]; do
  case "$1" in
    --out) OUT="${2:?--out needs a value}"; shift 2;;
    -h|--help) sed -n '2,12p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0;;
    *) echo "unknown argument: $1" >&2; exit 2;;
  esac
done
PY="${EOS_PYTHON:-python3}"
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
exec "$PY" - "$ROOT" "$OUT" <<'PYEOF'
import json, pathlib, re, sys, zipfile

root, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
version = json.loads((root / ".claude-plugin/plugin.json").read_text())["version"]
SKIP = re.compile(r"(__pycache__|\.pyc$|\.pytest_cache|\.ruff_cache|\.DS_Store)")
EPOCH = (2026, 1, 1, 0, 0, 0)


def files(rel):
    p = root / rel
    if p.is_file():
        return [p]
    return sorted(f for f in p.rglob("*") if f.is_file() and not SKIP.search(str(f)))


def add(z, src, arc, data=None):
    info = zipfile.ZipInfo(arc, EPOCH)
    info.external_attr = (0o755 if src.suffix in {".sh", ".py"} else 0o644) << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    z.writestr(info, src.read_bytes() if data is None else data)


def for_skill(src):
    """Rewrite plugin paths in a reference file so they resolve inside the standalone skill folder."""
    t = src.read_text()
    t = t.replace("${CLAUDE_PLUGIN_ROOT}/.claude/agents/", "${CLAUDE_SKILL_DIR}/references/agents/")
    t = t.replace("${CLAUDE_PLUGIN_ROOT}/policies/", "${CLAUDE_SKILL_DIR}/references/policies/")
    t = t.replace("${CLAUDE_PLUGIN_ROOT}", "${CLAUDE_SKILL_DIR}")
    t = re.sub(r"/engineering-os:(eos[a-z-]*)", r"the \1 guide (references/stages/\1.md)", t)
    t = re.sub(r"`engineering-os:<name>`", "the brief in `references/agents/<name>.md`", t)
    return t.encode()


def script_for_skill(src):
    """Scripts keep working unchanged; only user-facing hints that name plugin paths/commands are rewritten."""
    t = src.read_text()
    t = t.replace('"/engineering-os:" + e["EOS_SKILL"]', '"references/stages/" + e["EOS_SKILL"] + ".md"')
    t = t.replace("run /engineering-os:$NEXT_SKILL", "follow references/stages/$NEXT_SKILL.md")
    t = t.replace("${CLAUDE_PLUGIN_ROOT}", "${CLAUDE_SKILL_DIR}")
    return t.encode()


SCRIPTS = ["scripts/eos-status.sh", "scripts/gate", "scripts/loops", "scripts/goldfish",
           "scripts/validate/trace.py", "scripts/validate/_common.py", "scripts/hooks"]

# 1. standalone skill
skill_zip = out / f"engineering-os-skill-{version}.zip"
with zipfile.ZipFile(skill_zip, "w") as z:
    base = "engineering-os/"
    add(z, root / "packaging/skill/SKILL.md", base + "SKILL.md")
    for f in sorted((root / "skills").glob("eos*/SKILL.md")):
        add(z, f, f"{base}references/stages/{f.parent.name}.md", for_skill(f))
    for f in files("policies"):
        add(z, f, base + "references/policies/" + f.name, for_skill(f))
    for f in files(".claude/agents"):
        add(z, f, base + "references/agents/" + f.name, for_skill(f))
    for f in files("templates"):
        add(z, f, base + str(f.relative_to(root)))
    for rel in SCRIPTS:
        for f in files(rel):
            add(z, f, base + str(f.relative_to(root)), script_for_skill(f))
    for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
        add(z, root / name, base + name)

# 2. Claude Code plugin
PLUGIN = [".claude-plugin", "skills", ".claude/agents", "hooks", "policies", "templates", "scripts/eos-status.sh",
          "scripts/gate", "scripts/loops", "scripts/goldfish", "scripts/hooks", "scripts/validate",
          "docs/CATALOG.md", "docs/STAGES.md", "registry/factory-catalog.yaml", "schemas",
          "README.md", "LICENSE", "THIRD_PARTY_NOTICES.md", "CHANGELOG.md"]
plugin_zip = out / f"engineering-os-plugin-{version}.zip"
with zipfile.ZipFile(plugin_zip, "w") as z:
    for rel in PLUGIN:
        for f in files(rel):
            add(z, f, "engineering-os/" + str(f.relative_to(root)))

for p in (skill_zip, plugin_zip):
    with zipfile.ZipFile(p) as z:
        print(f"{p.name}: {len(z.namelist())} files, {p.stat().st_size // 1024} KiB")
PYEOF
