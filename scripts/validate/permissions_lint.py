#!/usr/bin/env python3
"""Lint permission configs: .claude/settings*.json and hooks/*.json (those that exist).

Errors: allow rule `Bash(*)` / bare `Bash` / `*`, wildcard MCP allow (`mcp__*`, `mcp__server__*`),
defaultMode or permissionMode `bypassPermissions`, skipDangerousModePermissionPrompt true,
invalid JSON. An absent config is not an error.
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, main, parser, rel  # noqa: E402

BASH_ALL = re.compile(r"^Bash(\(\s*(\*|:\*|\*:\*)?\s*\))?$")
ALLOW_KEYS = ("allow", "allowedTools")
MODE_KEYS = ("defaultMode", "permissionMode")


def check_rule(rule, where, rep):
    r = rule.strip()
    if r == "*" or BASH_ALL.match(r):
        rep.finding("PERM-BASH-ALL", "error", where, 0, f"allow rule {rule!r} grants every shell command")
    elif r.startswith("mcp__") and "*" in r:
        rep.finding("PERM-MCP-WILDCARD", "error", where, 0, f"wildcard MCP allow rule {rule!r}")


def walk(node, where, rep, key=None):
    if isinstance(node, dict):
        for k, v in node.items():
            if k in MODE_KEYS and v == "bypassPermissions":
                rep.finding("PERM-BYPASS", "error", where, 0, f"{k} is bypassPermissions")
            if k == "skipDangerousModePermissionPrompt" and v is True:
                rep.finding("PERM-BYPASS", "error", where, 0, f"{k} is true")
            walk(v, where, rep, k)
    elif isinstance(node, list):
        for v in node:
            if key in ALLOW_KEYS and isinstance(v, str):
                check_rule(v, where, rep)
            else:
                walk(v, where, rep, None)


def run():
    ap = parser("Lint .claude/settings*.json and hooks/*.json permissions.", project=True)
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    rep = Report("permissions-lint")
    files = sorted((root / ".claude").glob("settings*.json")) + sorted((root / "hooks").glob("*.json"))
    for f in files:
        where = rel(f, root)
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (ValueError, OSError) as e:
            rep.finding("PERM-JSON", "error", where, 0, f"invalid JSON: {e}")
            continue
        walk(data, where, rep)
        rep.ok()
    return rep.finish(a.json)


if __name__ == "__main__":
    main(run)
