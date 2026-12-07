#!/usr/bin/env python3
"""Lint skills/*/SKILL.md.

Rules: YAML frontmatter present; `name` equals the folder name; `description` >= 40 chars and
contains a trigger phrase ("use when", "use this", "trigger", "when the user", "when you", or a
quoted phrase); fewer than 500 lines; bundled files referenced via ${CLAUDE_SKILL_DIR}/... or
${CLAUDE_PLUGIN_ROOT}/... or relative markdown links exist; `allowed-tools` is a well-formed list
(space/comma separated or YAML list; names like Read, Bash(git status:*), mcp__server__tool).
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, parser  # noqa: E402

try:
    import yaml
except ImportError:  # pragma: no cover
    print("ERROR missing dependency (yaml); run: python3 -m pip install -r tests/requirements.txt")
    sys.exit(2)

TRIGGER = re.compile(r"(?i)use (this )?(skill )?when|use this|trigger|when the user|when you|[\"“'‘][^\"”'’]{3,}[\"”'’]")
TOOL = re.compile(r"^(?:[A-Z][A-Za-z]*|mcp__[A-Za-z0-9_\-]+)(?:\(.*\))?$")
SKILL_VAR = re.compile(r"\$\{CLAUDE_SKILL_DIR\}/([\w./@-]+)")
PLUGIN_VAR = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./@-]+)")
MDLINK = re.compile(r"(?<!\!)\[[^\]]*\]\(([^)\s]+)\)")


def split_tools(value):
    if isinstance(value, list):
        return [str(v) for v in value]
    out, depth, cur = [], 0, ""
    for ch in str(value):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if depth == 0 and (ch.isspace() or ch == ","):
            if cur:
                out.append(cur)
            cur = ""
        else:
            cur += ch
    if cur:
        out.append(cur)
    return out


class _UniqueKeyLoader(yaml.SafeLoader):
    """SafeLoader that rejects duplicate mapping keys (PyYAML silently keeps the last one)."""


def _no_dupes(loader, node, deep=False):
    seen = set()
    for k, _ in node.value:
        key = loader.construct_object(k, deep=deep)
        if key in seen:
            raise yaml.constructor.ConstructorError(None, None, f"duplicate key {key!r}", k.start_mark)
        seen.add(key)
    return loader.construct_mapping(node, deep)


_UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _no_dupes)


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n?", text, re.S)
    if not m:
        return None, text
    try:
        return yaml.load(m.group(1), Loader=_UniqueKeyLoader) or {}, text[m.end():]
    except yaml.YAMLError as e:
        return str(e).splitlines()[0] if "duplicate key" in str(e) else False, text


def strip_trailing(p):
    return p.rstrip(".,;:)")


def main():
    a = parser(__doc__).parse_args()
    root = pathlib.Path(a.root)
    r = Report("skills-lint")
    skills = root / "skills"
    if not skills.is_dir():
        r.error("skills/", "directory missing")
        return r.finish()
    dirs = sorted(d for d in skills.iterdir() if d.is_dir())
    if not dirs:
        r.error("skills/", "no skill folders")
    for d in dirs:
        where = f"skills/{d.name}/SKILL.md"
        f = d / "SKILL.md"
        if not f.is_file():
            r.error(where, "missing")
            continue
        text = f.read_text()
        n0 = len(r.errors)
        fm, body = frontmatter(text)
        if fm is None:
            r.error(where, "no YAML frontmatter")
            continue
        if isinstance(fm, str):
            r.error(where, f"frontmatter: {fm}")
            continue
        if fm is False or not isinstance(fm, dict):
            r.error(where, "frontmatter is not valid YAML mapping")
            continue
        if fm.get("name") != d.name:
            r.error(where, f"name '{fm.get('name')}' != folder '{d.name}'")
        desc = str(fm.get("description") or "")
        if len(desc) < 40:
            r.error(where, f"description too short ({len(desc)} < 40 chars)")
        elif not TRIGGER.search(desc + " " + str(fm.get("when_to_use") or "")):
            r.error(where, "description has no trigger phrase (e.g. 'Use when ...' or a quoted phrase)")
        if len(text.splitlines()) >= 500:
            r.error(where, f"{len(text.splitlines())} lines (limit < 500)")
        if "allowed-tools" in fm:
            tools = split_tools(fm["allowed-tools"])
            if not tools:
                r.error(where, "allowed-tools is empty")
            for t in tools:
                if not TOOL.match(t):
                    r.error(where, f"invalid allowed-tools entry: {t!r}")
        refs = [(d / strip_trailing(p)) for p in SKILL_VAR.findall(body)]
        refs += [(root / strip_trailing(p)) for p in PLUGIN_VAR.findall(body)]
        for link in MDLINK.findall(body):
            if re.match(r"^([a-zA-Z][a-zA-Z0-9+.-]*:|#)", link):
                continue
            refs.append(d / re.split(r"[#?]", link, maxsplit=1)[0])
        for ref in refs:
            if any(c in str(ref) for c in "*<>{}"):
                continue
            if not ref.exists():
                r.error(where, f"referenced file missing: {ref.relative_to(root) if ref.is_relative_to(root) else ref}")
        if len(r.errors) == n0:
            r.ok()
    return r.finish()


if __name__ == "__main__":
    sys.exit(main())
