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
import json, os, pathlib, re, sys, zipfile

root, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
version = json.loads((root / ".claude-plugin/plugin.json").read_text())["version"]
SKIP = re.compile(r"(__pycache__|\.pyc$|\.pytest_cache|\.ruff_cache|\.DS_Store)")
EPOCH = (2026, 1, 1, 0, 0, 0)


def files(rel):
    p = root / rel
    if p.is_file():
        return [p]
    return sorted(f for f in p.rglob("*") if f.is_file() and not SKIP.search(str(f)) and f.name not in REPO_ONLY)


class Bundle:
    """Collects entries, then writes them; markdown links to files left out of the zip become GitHub URLs."""

    def __init__(self, path, urls):
        self.path, self.urls, self.entries = path, urls, []

    def add(self, src, arc, data=None):
        self.entries.append((src, arc, src.read_bytes() if data is None else data))

    def write(self):
        names = {arc for _, arc, _ in self.entries}
        dirs = {str(pathlib.PurePosixPath(n).parent) for n in names}
        with zipfile.ZipFile(self.path, "w") as z:
            for src, arc, data in self.entries:
                if src.suffix == ".md":
                    data = absolutize(src, arc, data.decode(), names, dirs, self.urls).encode()
                info = zipfile.ZipInfo(arc, EPOCH)
                info.external_attr = (0o755 if src.suffix in {".sh", ".py"} else 0o644) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, data)


REPO_URL = "https://github.com/RijulBhardwaj/engineering-operating-system"
LINK = re.compile(r'(\[([^\]\n]*)\]\(|src=")([^)"#\s]+)(#[^)"\s]*)?(\))?')


def absolutize(src, arc, text, names, dirs, urls):
    """A relative link whose target is not in the zip but is in the repo becomes its GitHub URL (urls=True),
    or plain text naming the repository path (urls=False: the skill zip carries no owner-specific text)."""
    here = pathlib.PurePosixPath(arc).parent

    def fix(m):
        target = m.group(3)
        if re.match(r"[a-z]+:|/|\$|<", target):
            return m.group(0)
        inzip = os.path.normpath(str(here / target))
        if inzip in names or inzip in dirs:
            return m.group(0)
        repo_path = pathlib.Path(os.path.normpath(src.parent / target))
        if not repo_path.exists():
            return m.group(0)
        rel = repo_path.relative_to(root).as_posix()
        kind = "tree" if repo_path.is_dir() else "blob"
        if not urls:
            label = m.group(2) if m.group(2) is not None else rel
            return f"{label} (repository path `{rel}`, not in this zip)" if m.group(5) else m.group(0)
        url = f"{REPO_URL}/{kind}/main/{rel}" + ("?raw=true" if m.group(1) == 'src="' else "")
        return m.group(1) + url + (m.group(4) or "") + (m.group(5) or "")

    return LINK.sub(fix, text)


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


# Everything a user project runs. Repo-maintenance validators (this repo's own policies, counts, links,
# vendored folders) are left out: they check the engineering-os repository, not the user's project.
RUNTIME = ["scripts/eos-status.sh", "scripts/eos-resume.sh", "scripts/gate", "scripts/loops", "scripts/goldfish",
           "scripts/hooks", "scripts/factory", "scripts/release", "scripts/metrics", "scripts/validate", "schemas"]
REPO_ONLY = {"policies_lint.py", "counts.py", "links.py", "vendored.py", "check_registry.py", "skills_lint.py", "agents_lint.py", "all.sh"}
SCRIPTS = RUNTIME

# 1. standalone skill
skill_zip = out / f"engineering-os-skill-{version}.zip"
z = Bundle(skill_zip, urls=False)
base = "engineering-os/"
z.add(root / "packaging/skill/SKILL.md", base + "SKILL.md")
for f in sorted((root / "skills").glob("eos*/SKILL.md")):
    z.add(f, f"{base}references/stages/{f.parent.name}.md", for_skill(f))
for f in files("policies"):
    z.add(f, base + "references/policies/" + f.name, for_skill(f))
for f in files(".claude/agents"):
    z.add(f, base + "references/agents/" + f.name, for_skill(f))
for f in files("templates"):
    z.add(f, base + str(f.relative_to(root)))
for rel in SCRIPTS:
    for f in files(rel):
        z.add(f, base + str(f.relative_to(root)), script_for_skill(f))
for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
    z.add(root / name, base + name)
z.write()

# 2. Claude Code plugin
PLUGIN = [".claude-plugin", "skills", ".claude/agents", "hooks", "policies", "templates", *RUNTIME,
          "docs/CATALOG.md", "docs/STAGES.md", "registry/factory-catalog.yaml",
          "README.md", "LICENSE", "THIRD_PARTY_NOTICES.md", "CHANGELOG.md"]
plugin_zip = out / f"engineering-os-plugin-{version}.zip"
z = Bundle(plugin_zip, urls=True)
for rel in PLUGIN:
    for f in files(rel):
        z.add(f, "engineering-os/" + str(f.relative_to(root)))
z.write()

for p in (skill_zip, plugin_zip):
    with zipfile.ZipFile(p) as z:
        print(f"{p.name}: {len(z.namelist())} files, {p.stat().st_size // 1024} KiB")
PYEOF
