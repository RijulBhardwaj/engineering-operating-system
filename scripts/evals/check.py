#!/usr/bin/env python3
"""Structural check of every eval case (offline, no LLM). Does not judge whether a grader is a good test.

Usage: check.py [--root DIR] [--evals DIR] [--json]
Checks: each case dir is NN-name with a unique NN; prompt.md has front matter (max_turns,
timeout_seconds, allowed_tools, runs) and a body; graders/*.md exist, each of a known type with the
fields that type needs (regex: valid pattern, llm: non-empty rubric body, tool_used, file_exists);
each case has at least one mechanical grader; scripts/ paths named in prompts and graders exist;
evals/README.md indexes exactly the case dirs; baseline.json is valid, every fixture is used by an
assertion, every case numbered 08 or higher has a 'fires' assertion, and every script a baseline
command names exists. Exit 0 pass, 1 findings, 2 usage.
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _evals import CASE_RE, GRADER_TYPES, case_dirs, load_baseline, split_front_matter  # noqa: E402
from baseline import problems  # noqa: E402
from _common import Report, parser  # noqa: E402

SCRIPT_REF = re.compile(r"scripts/[A-Za-z0-9_./-]+\.(?:sh|py)")
PROMPT_KEYS = {"max_turns": int, "timeout_seconds": int, "allowed_tools": list, "runs": int}
NEW_FROM = 8  # cases numbered below this predate the offline layer; they may lack a baseline assertion


def isint(v):
    return isinstance(v, int) and not isinstance(v, bool)


def check_grader(meta, body, rep, where):
    t = meta.get("type")
    if t not in GRADER_TYPES:
        rep.finding("GRADER-TYPE", "error", where, 0, f"unknown grader type {t!r}")
        return None
    err = lambda m: rep.finding("GRADER-FIELD", "error", where, 0, m)
    if t == "regex":
        if meta.get("target") not in ("last_message", "files"):
            err("regex needs target: last_message or files")
        if meta.get("match", "contains") not in ("contains", "not_contains"):
            err("regex match must be contains or not_contains")
        pat = body.strip()
        if not pat:
            err("regex pattern (body) is empty")
        else:
            try:
                re.compile(pat, re.I if "i" in str(meta.get("flags", "")) else 0)
            except re.error as e:
                err(f"regex does not compile: {e}")
    elif t == "llm":
        if not body.strip():
            err("llm grader has no rubric text")
        if "focus" not in meta:
            err("llm grader needs focus")
    elif t == "tool_used":
        if not isinstance(meta.get("tool"), str):
            err("tool_used needs tool")
        for k in ("min", "max"):
            if k in meta and not isint(meta[k]):
                err(f"tool_used {k} must be an integer")
        if isint(meta.get("min")) and isint(meta.get("max")) and meta["min"] > meta["max"]:
            err("tool_used min exceeds max")
        if "input_match" in meta:
            try:
                re.compile(str(meta["input_match"]))
            except re.error as e:
                err(f"input_match does not compile: {e}")
    elif t == "file_exists":
        if not isinstance(meta.get("path"), str) or not isinstance(meta.get("exists"), bool):
            err("file_exists needs path and boolean exists")
    return GRADER_TYPES[t]


def main():
    p = parser("Structural check of eval cases.")
    p.add_argument("--evals")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    root = pathlib.Path(a.root)
    ev = pathlib.Path(a.evals) if a.evals else root / "evals"
    r = Report("evals-check")
    cases = case_dirs(ev)
    if not cases:
        r.error(str(ev), "no eval cases found")
        return r.finish(a.json)
    nums = {}
    for c in cases:
        rel = f"evals/{c.name}"
        m = CASE_RE.match(c.name)
        if not m:
            r.finding("CASE-NAME", "error", rel, 0, "case dir must be NN-kebab-name")
            continue
        if m.group(1) in nums:
            r.finding("CASE-ID", "error", rel, 0, f"number {m.group(1)} already used by {nums[m.group(1)]}")
        nums[m.group(1)] = c.name
        texts = []
        pf = c / "prompt.md"
        if not pf.is_file():
            r.finding("PROMPT", "error", rel, 0, "prompt.md missing")
        else:
            try:
                meta, body = split_front_matter(pf.read_text(encoding="utf-8"))
                for k, typ in PROMPT_KEYS.items():
                    ok = isint(meta.get(k)) if typ is int else isinstance(meta.get(k), typ)
                    if not ok:
                        r.finding("PROMPT", "error", f"{rel}/prompt.md", 0, f"front matter {k} missing or wrong type")
                if not body.strip():
                    r.finding("PROMPT", "error", f"{rel}/prompt.md", 0, "prompt body is empty")
                texts.append((f"{rel}/prompt.md", body))
                r.ok()
            except ValueError as e:
                r.finding("PROMPT", "error", f"{rel}/prompt.md", 0, str(e))
        gdir = c / "graders"
        graders = sorted(gdir.glob("*.md")) if gdir.is_dir() else []
        if not graders:
            r.finding("GRADERS", "error", rel, 0, "no graders/*.md")
        kinds = []
        for g in graders:
            w = f"{rel}/graders/{g.name}"
            try:
                meta, body = split_front_matter(g.read_text(encoding="utf-8"))
            except ValueError as e:
                r.finding("GRADER-FM", "error", w, 0, str(e))
                continue
            kinds.append(check_grader(meta, body, r, w))
            texts.append((w, body + " " + str(meta.get("input_match", "")) + " " + str(meta.get("path", ""))))
            r.ok()
        if graders and "mechanical" not in kinds:
            r.finding("GRADERS", "error", rel, 0, "no mechanical grader (regex, tool_used or file_exists)")
        for w, t in texts:
            for ref in SCRIPT_REF.findall(t):
                if not (root / ref).is_file():
                    r.finding("SCRIPT-REF", "error", w, 0, f"{ref} does not exist")
    # README index
    rd = ev / "README.md"
    if not rd.is_file():
        r.finding("README", "error", "evals/README.md", 0, "missing")
    else:
        rows = set(re.findall(r"^\|\s*(\d{2})\s*\|", rd.read_text(encoding="utf-8"), re.M))
        if rows != set(nums):
            r.finding("README", "error", "evals/README.md", 0,
                      f"index rows {sorted(rows)} differ from case numbers {sorted(nums)}")
    # baseline cross-checks
    bf = ev / "baseline.json"
    try:
        data = load_baseline(bf)
    except (OSError, ValueError) as e:
        r.finding("BASELINE", "error", "evals/baseline.json", 0, f"cannot read: {e}")
        return r.finish(a.json)
    for pid, msg in problems(data, ev):
        r.finding("BASELINE", "error", "evals/baseline.json", 0, f"{pid}: {msg}")
    items = [x for x in data.get("assertions", []) if isinstance(x, dict)]
    used = {x.get("fixture") for x in items}
    fx = ev / "fixtures"
    for d in sorted(fx.iterdir()) if fx.is_dir() else []:
        if d.is_dir() and d.name not in used:
            r.finding("FIXTURE", "error", f"evals/fixtures/{d.name}", 0, "fixture not used by any baseline assertion")
    fires = {x.get("case") for x in items if x.get("polarity") == "fires"}
    for num, name in nums.items():
        if int(num) >= NEW_FROM and name not in fires:
            r.finding("COVERAGE", "error", f"evals/{name}", 0, "no baseline assertion with polarity 'fires'")
    for x in items:
        for tok in x.get("cmd", []) + [t for s in x.get("setup", []) if isinstance(s, list) for t in s]:
            if isinstance(tok, str) and tok.startswith("{plugin}/") and not (root / tok[len("{plugin}/"):]).is_file():
                r.finding("SCRIPT-REF", "error", "evals/baseline.json", 0, f"{x.get('id')}: {tok} does not exist")
    r.ok(len(items))
    return r.finish(a.json)


if __name__ == "__main__":
    sys.exit(main())
