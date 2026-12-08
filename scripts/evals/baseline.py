#!/usr/bin/env python3
"""Validate evals/baseline.json: the recorded deterministic assertions of the offline eval layer.

Usage: baseline.py [--root DIR] [--file FILE] [--list] [--json]
  --file FILE   baseline to validate (default <root>/evals/baseline.json)
  --list        also print one line per assertion
Each assertion names an eval case, a fixture under evals/fixtures/, a command (tokens {root} = the
fixture project copy, {plugin} = the plugin checkout, {python}), the expected exit code and output
substrings. polarity "fires" means the guard must catch the planted problem; "control" means the
clean variant must pass. The `llm_behaviour` block records `claude plugin eval` results; it is
status "not_run" with no pass rates until someone runs the suite with a signed-in Claude.
Exit 0 valid, 1 findings, 2 usage.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _evals import CASE_RE, case_dirs, load_baseline  # noqa: E402
from _common import Report, parser  # noqa: E402

POLARITIES = ("fires", "control")
LLM_STATUS = ("not_run", "run")


def problems(data, evals_dir):
    """Yield (id, message) for every structural problem in a baseline document."""
    evals_dir = pathlib.Path(evals_dir)
    if not isinstance(data, dict):
        yield "BASE-SHAPE", "baseline is not a JSON object"
        return
    if data.get("schema_version") != 1:
        yield "BASE-VERSION", "schema_version must be 1"
    llm = data.get("llm_behaviour")
    if not isinstance(llm, dict) or llm.get("status") not in LLM_STATUS:
        yield "BASE-LLM", "llm_behaviour.status must be one of " + ", ".join(LLM_STATUS)
    elif llm["status"] == "not_run" and llm.get("pass_rates"):
        yield "BASE-LLM", "llm_behaviour is not_run but records pass rates"
    items = data.get("assertions")
    if not isinstance(items, list) or not items:
        yield "BASE-ASSERT", "assertions must be a non-empty list"
        return
    cases = {p.name for p in case_dirs(evals_dir)}
    seen = set()
    for i, a in enumerate(items):
        aid = a.get("id") if isinstance(a, dict) else None
        where = aid or f"#{i}"
        if not isinstance(a, dict):
            yield where, "assertion is not an object"
            continue
        if not isinstance(aid, str) or not aid:
            yield where, "id missing"
        elif aid in seen:
            yield where, "duplicate assertion id"
        seen.add(aid)
        if a.get("case") not in cases:
            yield where, f"case {a.get('case')!r} is not a directory under evals/"
        elif not CASE_RE.match(a["case"]):
            yield where, "case name malformed"
        fx = a.get("fixture")
        if not isinstance(fx, str) or not (evals_dir / "fixtures" / fx).is_dir():
            yield where, f"fixture {fx!r} not found under evals/fixtures/"
        elif not (evals_dir / "fixtures" / fx / "base").is_dir():
            yield where, f"fixture {fx!r} has no base/ directory"
        if a.get("polarity") not in POLARITIES:
            yield where, "polarity must be fires or control"
        cmd = a.get("cmd")
        if not (isinstance(cmd, list) and cmd and all(isinstance(t, str) for t in cmd)):
            yield where, "cmd must be a non-empty list of strings"
        if not isinstance(a.get("expect_exit"), int) or isinstance(a.get("expect_exit"), bool):
            yield where, "expect_exit must be an integer"
        if a.get("polarity") == "fires" and a.get("expect_exit") == 0:
            yield where, "a 'fires' assertion must expect a non-zero exit"
        if a.get("polarity") == "control" and isinstance(a.get("expect_exit"), int) and a["expect_exit"] != 0 \
                and not a.get("stdout_not_contains"):
            yield where, "a 'control' assertion must expect exit 0 or a stdout_not_contains check"
        for k in ("stdout_contains", "stdout_not_contains", "setup"):
            if k in a and not (isinstance(a[k], list) and all(isinstance(x, (str, list)) for x in a[k])):
                yield where, f"{k} must be a list"
        if a.get("polarity") == "fires" and not (a.get("stdout_contains") or a.get("expect_exit")):
            yield where, "a 'fires' assertion needs an expected exit"
        sf = a.get("stdin_file")
        if sf and isinstance(fx, str) and not (evals_dir / "fixtures" / fx / sf).is_file():
            yield where, f"stdin_file {sf!r} not found in fixture"


def main():
    p = parser("Validate evals/baseline.json.")
    p.add_argument("--file")
    p.add_argument("--list", action="store_true")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    root = pathlib.Path(a.root)
    f = pathlib.Path(a.file) if a.file else root / "evals" / "baseline.json"
    r = Report("baseline")
    try:
        data = load_baseline(f)
    except (OSError, ValueError) as e:
        r.error(str(f), f"cannot read baseline: {e}")
        return r.finish(a.json)
    for pid, msg in problems(data, root / "evals"):
        r.finding("BASE", "error", f.name, 0, f"{pid}: {msg}")
    r.ok(len(data.get("assertions", [])) if isinstance(data, dict) else 0)
    if a.list and isinstance(data, dict):
        for x in data.get("assertions", []):
            print(f"{x.get('id')}\t{x.get('case')}\t{x.get('polarity')}\t{x.get('fixture')}")
    return r.finish(a.json)


if __name__ == "__main__":
    sys.exit(main())
