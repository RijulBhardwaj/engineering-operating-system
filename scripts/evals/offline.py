#!/usr/bin/env python3
"""Run the deterministic assertions of evals/baseline.json against evals/fixtures/ (no LLM, no network).

Usage: offline.py [--root DIR] [--plugin DIR] [--fixtures DIR] [--baseline FILE] [--only ID] [--json]
  --root DIR      repository root holding evals/ (default: this repo)
  --plugin DIR    plugin checkout whose scripts are exercised (default: --root); point it at a
                  mutated copy to prove an assertion fails when a guard is disabled
  --fixtures DIR  default <root>/evals/fixtures      --baseline FILE  default <root>/evals/baseline.json
  --only ID       run one assertion
For each assertion: copy fixtures/<name>/base into a temp dir, git init and commit it, run the
`setup` commands, overlay fixtures/<name>/change, then run `cmd` in that directory. Tokens {root},
{plugin}, {python} are substituted. The assertion passes when the exit code equals expect_exit and
every stdout_contains / stdout_not_contains substring check holds (stdout and stderr combined).
This proves the mechanical guards fire. It does NOT show that Claude behaves; that needs
`claude plugin eval` (see evals/README.md). Exit 0 all pass, 1 any fail, 2 usage or bad baseline.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _evals import load_baseline  # noqa: E402
from baseline import problems  # noqa: E402
from _common import parser  # noqa: E402

GIT = ["git", "-c", "user.email=eval@example.com", "-c", "user.name=eval", "-c", "commit.gpgsign=false"]


def sub(tok, ctx):
    for k, v in ctx.items():
        tok = tok.replace("{" + k + "}", v)
    return tok


def overlay(src, dst):
    for p in sorted(pathlib.Path(src).rglob("*")):
        if p.is_file():
            t = pathlib.Path(dst) / p.relative_to(src)
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, t)  # not copy2: equal mtime and size would hide the edit from git


def run_one(a, plugin, fixtures, timeout=90):
    """Return (ok, detail, exit_code, output)."""
    fx = pathlib.Path(fixtures) / a["fixture"]
    with tempfile.TemporaryDirectory(prefix="eos-eval-") as tmp:
        root = pathlib.Path(tmp) / "project"
        root.mkdir()
        overlay(fx / "base", root)
        ctx = {"root": str(root), "plugin": str(plugin), "python": sys.executable}
        env = {**os.environ, "EOS_PYTHON": sys.executable, "CLAUDE_PROJECT_DIR": str(root),
               "EOS_AUDIT_DIR": str(pathlib.Path(tmp) / "audit")}
        env.update({k: sub(v, ctx) for k, v in (a.get("env") or {}).items()})
        for c in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "base"]):
            subprocess.run(GIT + ["-C", str(root)] + c, capture_output=True, check=True, env=env)
        for s in a.get("setup") or []:
            argv = [sub(t, ctx) for t in s] if isinstance(s, list) else ["bash", "-c", sub(s, ctx)]
            p = subprocess.run(argv, cwd=root, env=env, capture_output=True, text=True, timeout=timeout)
            if p.returncode != 0:
                return False, f"setup failed ({p.returncode}): {(p.stdout + p.stderr).strip()[-200:]}", None, ""
        if (fx / "change").is_dir():
            overlay(fx / "change", root)
        stdin = (fx / a["stdin_file"]).read_text(encoding="utf-8") if a.get("stdin_file") else ""
        argv = [sub(t, ctx) for t in a["cmd"]]
        try:
            p = subprocess.run(argv, cwd=root, env=env, input=stdin, capture_output=True, text=True, timeout=timeout)
        except (OSError, subprocess.TimeoutExpired) as e:
            return False, f"command did not run: {e}", None, ""
    out = p.stdout + p.stderr
    why = []
    if p.returncode != a["expect_exit"]:
        why.append(f"exit {p.returncode}, expected {a['expect_exit']}")
    for s in a.get("stdout_contains") or []:
        if s not in out:
            why.append(f"output lacks {s!r}")
    for s in a.get("stdout_not_contains") or []:
        if s in out:
            why.append(f"output contains {s!r}")
    return not why, "; ".join(why), p.returncode, out


def main():
    p = parser("Run the offline eval assertions.")
    p.add_argument("--plugin")
    p.add_argument("--fixtures")
    p.add_argument("--baseline")
    p.add_argument("--only")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    root = pathlib.Path(a.root)
    plugin = pathlib.Path(a.plugin) if a.plugin else root
    fixtures = pathlib.Path(a.fixtures) if a.fixtures else root / "evals" / "fixtures"
    bfile = pathlib.Path(a.baseline) if a.baseline else root / "evals" / "baseline.json"
    try:
        data = load_baseline(bfile)
    except (OSError, ValueError) as e:
        print(f"ERROR cannot read baseline {bfile}: {e}", file=sys.stderr)
        return 2
    bad = list(problems(data, root / "evals"))
    if bad:
        for pid, msg in bad:
            print(f"ERROR baseline {pid}: {msg}", file=sys.stderr)
        return 2
    items = [x for x in data["assertions"] if not a.only or x["id"] == a.only]
    if a.only and not items:
        print(f"ERROR no assertion {a.only}", file=sys.stderr)
        return 2
    results = []
    for x in items:
        ok, detail, code, out = run_one(x, plugin, fixtures)
        results.append({"id": x["id"], "case": x["case"], "polarity": x["polarity"], "passed": ok,
                        "detail": detail, "exit": code})
        if not a.json:
            print(f"{'PASS' if ok else 'FAIL'} {x['id']} ({x['case']}, {x['polarity']})" + ("" if ok else f": {detail}"))
    failed = [r for r in results if not r["passed"]]
    if a.json:
        print(json.dumps({"tool": "evals-offline", "status": "failed" if failed else "passed",
                          "passed": len(results) - len(failed), "failed": len(failed), "results": results}, indent=2))
    else:
        print(f"{'FAIL' if failed else 'PASS'} evals-offline: {len(results) - len(failed)}/{len(results)} assertions hold")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
