#!/usr/bin/env python3
"""Lint the generic policy set and the plugin's portability.

Fails when: a required policy file is missing; a policy is under 15 or over 150 lines;
policies/DIGEST.md is over 80 lines; README.md lacks a '## Prerequisites' heading; or a shipped
generic file (policies/, skills/, hooks/, .claude/agents/, scripts/hooks/) contains an
owner- or machine-specific string. LICENSE, plugin.json `author`, and owner records outside these
folders are exempt: the owner's name is public there by design.
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, parser

REQUIRED = [
    "README.md", "DIGEST.md", "model-routing.md", "context-budget.md", "delivery-loops.md",
    "definition-of-done.md", "human-approval-points.md", "ai-code-tagging.md", "data-handling.md",
    "agent-orchestration.md", "agent-permissions.md", "security-policy.md", "testing-policy.md",
    "dependency-policy.md", "documentation-policy.md", "commit-policy.md", "branch-protection.md",
    "data-retention.md", "skill-installation-policy.md",
]
FORBIDDEN = re.compile(r"(?i)rijul|DESKTOP-8569|SMNLT-161|12_Dimension|C:\\\\|AppData[\\/]|instagram|reddit\.com|r/vibecoding|per explicit user instruction")
SHIPPED = ["policies", "skills", "hooks", ".claude/agents", "scripts/hooks", "packaging"]


def main():
    a = parser(__doc__).parse_args()
    root = pathlib.Path(a.root)
    r = Report("policies-lint")
    pol = root / "policies"
    for name in REQUIRED:
        f = pol / name
        if not f.is_file():
            r.error(f"policies/{name}", "missing")
            continue
        n = len(f.read_text().splitlines())
        cap = 80 if name == "DIGEST.md" else 150
        if n < 15 or n > cap:
            r.error(f"policies/{name}", f"{n} lines (allowed 15-{cap})")
        else:
            r.ok()
    readme = root / "README.md"
    if not readme.is_file() or not re.search(r"(?m)^## Prerequisites\b", readme.read_text()):
        r.error("README.md", "missing '## Prerequisites' section")
    for d in SHIPPED:
        base = root / d
        if not base.exists():
            continue
        for f in sorted(p for p in base.rglob("*") if p.is_file() and p.suffix in {".md", ".json", ".py", ".sh", ".yaml", ".yml"}):
            if f.name == "policies_lint.py":
                continue
            for i, line in enumerate(f.read_text(errors="replace").splitlines(), 1):
                m = FORBIDDEN.search(line)
                if m:
                    r.error(f"{f.relative_to(root)}:{i}", f"owner/machine-specific text {m.group(0)!r} in a shipped generic file")
    return r.finish()


if __name__ == "__main__":
    sys.exit(main())
