#!/usr/bin/env python3
"""Lint policies/*.md: rule IDs, required sections, unique IDs, and rule IDs cited by gate scripts.

Two layouts are accepted (see tests/test_policy_ids.py and tests/test_policies_security.py):
  A  rule lines `- **<PREFIX>-R<n>** text` in the Rules section
  B  a Rules table whose first cell is the ID
Checks: each policy has Scope and Rules sections and at least one rule ID; IDs are unique across
policies and their prefix is stable inside one file; every ID cited in scripts/{gate,hooks,factory,
release}/** is defined by some policy. README.md and DIGEST.md are indexes, not policies: they skip the
rule checks.
Portability checks (`--portability`, run by all.sh): the core policy set exists; a policy is 15-150 lines and DIGEST.md at most 80;
the repo README has a '## Prerequisites' heading; and no shipped generic file (policies/, skills/,
hooks/, .claude/agents/, scripts/hooks/, packaging/) contains an owner- or machine-specific string.
LICENSE, plugin.json `author` and owner records outside these folders are exempt by design.
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, main, parser, rel  # noqa: E402

ID_DEF = re.compile(r"^\s*(?:[-*]\s+\*\*|\|\s*)([A-Z]+(?:-[A-Z]+)*-R\d+)(?:\*\*|\s*\|)", re.M)
ID_ANY = re.compile(r"(?<![\w-])[A-Z]+(?:-[A-Z]+)*-R\d+(?![\w-])")
CITE_DIRS = ("gate", "hooks", "factory", "release")
CITE_EXT = (".py", ".sh", ".yaml", ".yml", ".json")
INDEXES = {"README.md", "DIGEST.md"}
REQUIRED = [
    "README.md", "DIGEST.md", "model-routing.md", "context-budget.md", "delivery-loops.md",
    "definition-of-done.md", "human-approval-points.md", "ai-code-tagging.md", "data-handling-policy.md",
    "agent-orchestration.md", "agent-permissions.md", "security-policy.md", "testing-policy.md",
    "dependency-policy.md", "documentation-policy.md", "commit-policy.md", "branch-protection.md",
    "data-retention.md", "skill-installation-policy.md", "requirements-policy.md", "design-review-policy.md",
    "secure-sdlc-policy.md", "incident-policy.md", "progressive-delivery.md",
]
FORBIDDEN = re.compile(r"(?i)rijul|DESKTOP-8569|SMNLT-161|12_Dimension|C:\\\\|AppData[\\/]|instagram|reddit\.com|r/vibecoding|per explicit user instruction")
SHIPPED = ["policies", "skills", "hooks", ".claude/agents", "scripts/hooks", "packaging"]


def portability(rep, root):
    pol = root / "policies"
    for name in REQUIRED:
        f = pol / name
        if not f.is_file():
            rep.finding("POL-MISSING", "error", f"policies/{name}", 0, "required policy missing")
    for f in sorted(pol.glob("*.md")):
        n = len(f.read_text(encoding="utf-8").splitlines())
        cap = 80 if f.name == "DIGEST.md" else 150
        if n < 15 or n > cap:
            rep.finding("POL-LENGTH", "error", rel(f, root), 0, f"{n} lines (allowed 15-{cap})")
    readme = root / "README.md"
    if not readme.is_file() or not re.search(r"(?m)^## Prerequisites\b", readme.read_text(encoding="utf-8")):
        rep.finding("POL-README", "error", "README.md", 0, "missing '## Prerequisites' section")
    for d in SHIPPED:
        base = root / d
        if not base.exists():
            continue
        for f in sorted(p for p in base.rglob("*") if p.is_file() and p.suffix in {".md", ".json", ".py", ".sh", ".yaml", ".yml"}):
            if f.name == "policies_lint.py" or "__pycache__" in f.parts:
                continue
            for i, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                m = FORBIDDEN.search(line)
                if m:
                    rep.finding("POL-OWNER-TEXT", "error", rel(f, root), i, f"owner/machine-specific text {m.group(0)!r} in a shipped generic file")


def sections(text):
    out, name = {}, None
    for line in text.splitlines():
        m = re.match(r"##\s+(.*\S)\s*$", line)
        if m:
            name = m.group(1).lower()
            out[name] = []
        elif name is not None:
            out[name].append(line)
    return {k: "\n".join(v) for k, v in out.items()}


def run():
    ap = parser("Lint policies/*.md (rule IDs, sections, cited IDs).", project=True)
    ap.add_argument("--portability", action="store_true", help="also check the core set, lengths, README and owner text (plugin repo)")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    rep = Report("policies-lint")
    pdir = root / "policies"
    files = sorted(f for f in pdir.glob("*.md") if f.name not in INDEXES) if pdir.is_dir() else []
    if not files:
        rep.error("policies", "no policies/*.md found")
        return rep.finish(a.json)
    defined = {}
    for p in files:
        name = rel(p, root)
        heads = sections(p.read_text(encoding="utf-8"))
        for req in ("scope", "rules"):
            if not any(h.startswith(req) for h in heads):
                rep.finding("POL-SECTION", "error", name, 0, f"missing '{req.title()}' section")
        rules = next((v for k, v in heads.items() if k.startswith("rules")), "")
        ids = ID_DEF.findall(rules)
        if not ids:
            rep.finding("POL-NO-IDS", "error", name, 0,
                        "no `<POLICY>-R<n>` rule ID in the Rules section")
        prefixes = {i.rsplit("-R", 1)[0] for i in ids}
        if len(prefixes) > 1:
            rep.finding("POL-PREFIX", "error", name, 0,
                        f"mixed rule ID prefixes {sorted(prefixes)}")
        for i in ids:
            if i in defined and defined[i] != name:
                rep.finding("POL-DUP-ID", "error", name, 0, f"{i} also defined in {defined[i]}")
            elif i in defined:
                rep.finding("POL-DUP-ID", "error", name, 0, f"{i} defined twice")
            defined.setdefault(i, name)
        rep.ok()
    scripts = root / "scripts"
    for d in CITE_DIRS:
        base = scripts / d
        if not base.is_dir():
            continue
        for f in sorted(base.rglob("*")):
            if not f.is_file() or f.suffix not in CITE_EXT or "__pycache__" in f.parts:
                continue
            for n, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                for cid in ID_ANY.findall(line):
                    if cid not in defined:
                        rep.finding("POL-UNKNOWN-ID", "error", rel(f, root), n,
                                    f"cites unknown policy rule {cid}")
                    else:
                        rep.ok()
    if a.portability:
        portability(rep, root)
    return rep.finish(a.json)


if __name__ == "__main__":
    main(run)
