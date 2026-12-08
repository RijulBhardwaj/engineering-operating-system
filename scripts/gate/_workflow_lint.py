#!/usr/bin/env python3
"""Implementation of workflow-lint.sh (see that file for usage)."""
import datetime
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "validate"))
from _common import EXIT_USAGE, Report, parser

SHA_RE = re.compile(r"^[0-9a-f]{40}$")
INJECT_RE = re.compile(r"\$\{\{\s*(github\.event\.(pull_request\.(title|body|head\.(ref|label|repo\.[a-z_.]+))"
                       r"|issue\.(title|body)|comment\.body|review\.body|review_comment\.body"
                       r"|head_commit\.(message|author\.(name|email))|commits\[[^\]]*\]\.message"
                       r"|pages\[[^\]]*\]\.page_name|discussion\.(title|body))|github\.head_ref)\s*\}\}")


def line_of(text, needle):
    for i, ln in enumerate(text.splitlines(), 1):
        if needle in ln:
            return i
    return 0


def triggers(doc):
    on = doc.get("on", doc.get(True))  # PyYAML parses a bare `on` key as boolean True
    if isinstance(on, str):
        return {on}
    if isinstance(on, list):
        return set(on)
    return set(on or {})


def main():
    p = parser("Lint GitHub workflows.")
    p.add_argument("--waivers")
    p.add_argument("--today")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    rep = Report("workflow-lint")
    try:
        import yaml
    except ImportError:
        rep.skip("PyYAML not installed")
        return rep.finish(a.json)
    root = pathlib.Path(a.root)
    try:
        today = datetime.date.fromisoformat(a.today) if a.today else datetime.date.today()
    except ValueError:
        return EXIT_USAGE
    wpath = pathlib.Path(a.waivers) if a.waivers else None
    if wpath is None:
        for c in (root / ".eos" / "waivers.jsonl", root / "docs" / "eos" / "security" / "waivers.jsonl"):
            if c.is_file():
                wpath = c
                break
    waivers = []
    if wpath is not None and wpath.is_file():
        for ln in wpath.read_text().splitlines():
            try:
                w = json.loads(ln)
                if datetime.date.fromisoformat(w["expires"]) >= today:
                    waivers.append(w)
            except (ValueError, KeyError, TypeError):
                continue

    def add(rule, path, line, msg):
        if rule != "CI-R3" and any(w.get("rule") == rule and (w.get("scope") in ("*", "all") or str(w.get("scope", "")) in path)
                                   for w in waivers):
            return
        rep.finding(rule, "error", path, line, msg)

    wdir = root / ".github" / "workflows"
    for f in sorted(list(wdir.glob("*.yml")) + list(wdir.glob("*.yaml"))) if wdir.is_dir() else []:
        rel = str(f.relative_to(root))
        text = f.read_text(encoding="utf-8")
        try:
            doc = yaml.safe_load(text) or {}
        except yaml.YAMLError as e:
            rep.finding("E", "error", rel, 0, f"invalid YAML: {e}")
            continue
        rep.ok()
        jobs = doc.get("jobs") or {}
        if "permissions" not in doc and not all(isinstance(j, dict) and "permissions" in j for j in jobs.values()):
            add("CI-R1", rel, 1, "no top-level `permissions:` (and not every job sets its own)")
        trig = triggers(doc)
        for jname, job in jobs.items():
            for step in (job.get("steps") or []) if isinstance(job, dict) else []:
                uses = step.get("uses")
                if isinstance(uses, str) and not uses.startswith(("./", "docker://")):
                    ref = uses.split("@", 1)[1] if "@" in uses else ""
                    if not SHA_RE.match(ref):
                        add("CI-R2", rel, line_of(text, uses), f"action not pinned to a full commit SHA: {uses}")
                    if "pull_request_target" in trig and uses.startswith("actions/checkout"):
                        w = step.get("with") or {}
                        if re.search(r"pull_request\.head|head_ref", str(w.get("ref", ""))) or \
                                re.search(r"pull_request\.head", str(w.get("repository", ""))):
                            add("CI-R3", rel, line_of(text, uses), "pull_request_target job checks out pull request code")
                run = step.get("run")
                if isinstance(run, str):
                    m = INJECT_RE.search(run)
                    if m:
                        add("CI-R3", rel, line_of(text, m.group(0)), f"event field interpolated in `run:` (injection): {m.group(0)}")
    return rep.finish(a.json)


if __name__ == "__main__":
    sys.exit(main())
