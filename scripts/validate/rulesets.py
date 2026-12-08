#!/usr/bin/env python3
"""Check the branch ruleset as code (.github/rulesets/main.json).

Offline (default): JSON parses; target branch, enforcement active, no bypass actors; rules include
pull_request, non_fast_forward and deletion; required_status_checks is non-empty and names the
minimum checks of BRANCH-R2 (shellcheck, yaml-lint, secret-scan).
--live: compare with the repository's ruleset of the same name via `gh api` (exit 3 without gh or
when the API call fails, never counted as passed).
"""
import json
import pathlib
import shutil
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, main, parser, rel  # noqa: E402

REQUIRED_RULES = ("pull_request", "non_fast_forward", "deletion")
MIN_CHECKS = ("shellcheck", "yaml-lint", "secret-scan")


def contexts(rs):
    out = []
    for r in rs.get("rules", []):
        if r.get("type") == "required_status_checks":
            out += [c.get("context") for c in r.get("parameters", {}).get("required_status_checks", [])]
    return out


def offline(rs, where, rep):
    if rs.get("target") != "branch":
        rep.finding("RULESET-TARGET", "error", where, 0, "target must be 'branch'")
    if rs.get("enforcement") != "active":
        rep.finding("RULESET-ENFORCEMENT", "error", where, 0, "enforcement must be 'active'")
    if rs.get("bypass_actors"):
        rep.finding("RULESET-BYPASS", "error", where, 0, "bypass_actors must be empty (BRANCH-R4)")
    inc = rs.get("conditions", {}).get("ref_name", {}).get("include", [])
    if not inc:
        rep.finding("RULESET-REF", "error", where, 0, "conditions.ref_name.include is empty")
    types = {r.get("type") for r in rs.get("rules", [])}
    for t in REQUIRED_RULES:
        if t not in types:
            rep.finding("RULESET-RULE", "error", where, 0, f"missing rule type {t}")
    ctx = contexts(rs)
    if not ctx:
        rep.finding("RULESET-CHECKS", "error", where, 0, "required_status_checks is missing or empty")
    for c in MIN_CHECKS:
        if ctx and c not in ctx:
            rep.finding("RULESET-CHECKS", "error", where, 0, f"required check {c} missing (BRANCH-R2)")
    rep.ok()


def live(rs, root, where, rep):
    gh = shutil.which("gh")
    if gh is None:
        rep.skip("gh not installed; --live needs the GitHub CLI")
        return

    def api(path):
        p = subprocess.run([gh, "api", path], cwd=root, capture_output=True, text=True)
        if p.returncode != 0:
            raise RuntimeError(p.stderr.strip() or f"gh api {path} failed")
        return json.loads(p.stdout)
    try:
        listing = api("repos/{owner}/{repo}/rulesets")
        match = next((r for r in listing if r.get("name") == rs.get("name")), None)
        if match is None:
            rep.finding("RULESET-LIVE-MISSING", "error", where, 0, f"no live ruleset named {rs.get('name')!r}")
            return
        remote = api(f"repos/{{owner}}/{{repo}}/rulesets/{match['id']}")
    except (RuntimeError, ValueError) as e:
        rep.skip(f"gh api failed: {e}")
        return
    if remote.get("enforcement") != rs.get("enforcement"):
        rep.finding("RULESET-LIVE-DRIFT", "error", where, 0,
                    f"enforcement live={remote.get('enforcement')!r} file={rs.get('enforcement')!r}")
    lt, ft = {r.get("type") for r in remote.get("rules", [])}, {r.get("type") for r in rs.get("rules", [])}
    if lt != ft:
        rep.finding("RULESET-LIVE-DRIFT", "error", where, 0, f"rule types differ: live-only {sorted(lt - ft)}, file-only {sorted(ft - lt)}")
    lc, fc = set(contexts(remote)), set(contexts(rs))
    if lc != fc:
        rep.finding("RULESET-LIVE-DRIFT", "error", where, 0, f"required checks differ: live-only {sorted(lc - fc)}, file-only {sorted(fc - lc)}")
    rep.ok()


def run():
    ap = parser("Check .github/rulesets/main.json.", project=True)
    ap.add_argument("--live", action="store_true", help="compare with the live ruleset via gh api")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    rep = Report("rulesets")
    f = root / ".github" / "rulesets" / "main.json"
    where = rel(f, root)
    if not f.is_file():
        rep.error(where, "ruleset file not found")
        return rep.finish(a.json)
    try:
        rs = json.loads(f.read_text(encoding="utf-8"))
    except ValueError as e:
        rep.error(where, f"invalid JSON: {e}")
        return rep.finish(a.json)
    offline(rs, where, rep)
    if a.live:
        live(rs, root, where, rep)
    return rep.finish(a.json)


if __name__ == "__main__":
    main(run)
