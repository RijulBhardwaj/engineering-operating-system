#!/usr/bin/env python3
"""Lint alert rules in Prometheus rule-file layout (R-D stage 11; no promtool, heuristic checks only).

Usage: alerts.py [--root DIR] [--docs DIR] [--file F ...] [--json]
Default files: observability/alerts/*.y*ml, alerts/*.y*ml, <docs>/alerts/*.y*ml under --root.
No files = pass. Rule shape: groups[].rules[] with alert, expr, for, labels.severity, annotations.runbook_url.
Errors: invalid YAML; rule without alert name or expr; duplicate alert names; unbalanced brackets in expr;
page-level alert (severity page or critical) without a runbook_url (a URL, or a path that exists under root);
page-level alert whose expr only references resource metrics (cpu, memory, load, disk, filesystem) and no
symptom metric (error, latency, duration, request, 5xx, http, burn, slo, availability, up). Warnings: page alert
without `for`, rule without summary, ticket-level resource-only alert.
Exit: 0 pass, 1 findings, 2 usage.
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import EXIT_USAGE, Report, main, parser, rel  # noqa: E402

PAGE = {"page", "critical"}
RESOURCE = re.compile(r"cpu|memory|mem_|load\d|load_|disk|filesystem|swap", re.I)
SYMPTOM = re.compile(r"error|latency|duration|request|5xx|http|burn|slo|availab|\bup\b|success|fail", re.I)


def balanced(expr):
    stack, pairs = [], {")": "(", "]": "[", "}": "{"}
    for ch in expr:
        if ch in "([{":
            stack.append(ch)
        elif ch in pairs:
            if not stack or stack.pop() != pairs[ch]:
                return False
    return not stack


def lint(path, root, r):
    import yaml
    p = rel(path, root)
    try:
        data = yaml.safe_load(pathlib.Path(path).read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        r.finding("AL-YAML", "error", p, 0, f"invalid YAML: {str(e).splitlines()[0]}")
        return
    groups = data.get("groups") if isinstance(data, dict) else None
    if not isinstance(groups, list):
        r.finding("AL-SHAPE", "error", p, 0, "expected a top-level `groups:` list")
        return
    seen = set()
    for g in groups:
        for rule in (g or {}).get("rules") or []:
            if "alert" not in rule:
                continue  # recording rule
            name = rule.get("alert") or ""
            if not name:
                r.finding("AL-NAME", "error", p, 0, "alert rule without a name")
                continue
            if name in seen:
                r.finding("AL-DUP", "error", p, 0, f"duplicate alert name {name}")
            seen.add(name)
            expr = str(rule.get("expr") or "").strip()
            if not expr:
                r.finding("AL-EXPR", "error", p, 0, f"{name}: missing expr")
            elif not balanced(expr):
                r.finding("AL-EXPR", "error", p, 0, f"{name}: unbalanced brackets in expr")
            labels, ann = rule.get("labels") or {}, rule.get("annotations") or {}
            sev = str(labels.get("severity", "")).lower()
            page = sev in PAGE
            if page:
                rb = str(ann.get("runbook_url") or ann.get("runbook") or "").strip()
                if not rb:
                    r.finding("AL-RUNBOOK", "error", p, 0, f"{name}: page-level alert has no runbook_url")
                elif not rb.startswith(("http://", "https://")) and not (pathlib.Path(root) / rb).exists():
                    r.finding("AL-RUNBOOK", "error", p, 0, f"{name}: runbook path {rb} does not exist")
                if not rule.get("for"):
                    r.finding("AL-FOR", "warn", p, 0, f"{name}: page-level alert has no `for` duration")
            if expr and RESOURCE.search(expr) and not SYMPTOM.search(expr):
                r.finding("AL-CAUSE", "error" if page else "warn", p, 0,
                          f"{name}: {'page' if page else 'alert'} on resource metric only; page on user-visible symptoms")
            if not ann.get("summary"):
                r.finding("AL-SUMMARY", "warn", p, 0, f"{name}: no summary annotation")
            r.ok()


def run():
    p = parser(__doc__.splitlines()[0], project=True)
    p.add_argument("--file", action="append", help="rule file (repeatable)")
    a = p.parse_args()
    root = pathlib.Path(a.root)
    if a.file:
        files = [pathlib.Path(x) for x in a.file]
    else:
        files = []
        for d in (root / "observability" / "alerts", root / "alerts", pathlib.Path(a.docs) / "alerts"):
            files += sorted(list(d.glob("*.yml")) + list(d.glob("*.yaml")))
    r = Report("alerts")
    for f in files:
        if not f.is_file():
            print(f"alerts.py: {f} not found", file=sys.stderr)
            return EXIT_USAGE
        lint(f, root, r)
    return r.finish(a.json)


if __name__ == "__main__":
    main(run)
