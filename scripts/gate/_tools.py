#!/usr/bin/env python3
"""Logic for the tool-backed gate steps (steps.d/40..65). Called by the thin step scripts.

  _tools.py NAME   NAME in: redgreen flake mutation types sast sca history licence sbom
Environment: EOS_PROJECT_DIR, EOS_BASE_REF, EOS_THRESHOLDS, EOS_PYTHON, EOS_CMD_MUTATION, EOS_MUTATION_THRESHOLD.
Exit 0 passed, 1 failed, 3 skipped. A reason is printed as the last line and written to EOS_STEP_OUT.
Tool output formats for gitleaks, mutmut, pip-audit, osv-scanner, syft, pip-licenses and bandit are assumed
(see tests/fixtures/gate/README.md: format unverified).
"""
import datetime
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "validate"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _artifact import sha256_bytes
from _guard import TEST_RE, collect, names

ROOT = pathlib.Path(os.environ.get("EOS_PROJECT_DIR", ".")).resolve()
BASE = os.environ.get("EOS_BASE_REF", "")
PY = os.environ.get("EOS_PYTHON", "python3")
SECRET_PAT = re.compile(r"AKIA[0-9A-Z]{16}|-----BEGIN ([A-Z]+ )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{36,}"
                        r"|sk-[A-Za-z0-9_-]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}"
                        r"|((api|secret|access)[_-]?key|token|passwd|password)\s*[:=]\s*[\"'][A-Za-z0-9/+_.=-]{16,}[\"']", re.IGNORECASE)


def out(status, detail=""):
    p = os.environ.get("EOS_STEP_OUT")
    if p:
        json.dump({"status": status, "detail": detail}, open(p, "w"))
    if detail:
        print(detail)
    sys.exit({"passed": 0, "failed": 1, "skipped": 3}[status])


def have(tool):
    return shutil.which(tool) is not None


def thresholds():
    try:
        return json.load(open(os.environ["EOS_THRESHOLDS"]))
    except (KeyError, OSError, ValueError):
        return {}


def sh(cmd, cwd=None, shell=False, timeout=900):
    return subprocess.run(cmd, cwd=cwd or ROOT, shell=shell, capture_output=True, text=True, timeout=timeout)


def has_py_files():
    return any(ROOT.rglob("*.py")) if ROOT.is_dir() else False


# ---------- new tests (red-green, flake) ----------
def new_python_tests():
    """[(file, name)] of test functions added in python test files (tracked diff plus untracked)."""
    if not BASE:
        out("skipped", "no base ref (not a git repository root, or no origin/HEAD or HEAD~1)")
    try:
        files = collect(ROOT, BASE)
    except RuntimeError as e:
        out("skipped", f"git diff failed: {e}")
    res = []
    for path, info in sorted(files.items()):
        if path.endswith(".py") and TEST_RE.search(path) and not info["deleted"]:
            old = set(names(info["removed"]))
            res += [(path, n) for n in names(info["added"]) if n not in old and n.startswith("test")]
    return res


def pytest_run(cwd, ids, extra=()):
    p = sh([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rA", *extra, *ids], cwd=cwd)
    res = {}
    for ln in p.stdout.splitlines():
        m = re.match(r"(PASSED|FAILED|ERROR)\s+(\S+)", ln)
        if m:
            res[m.group(2)] = m.group(1)
    return p, res


def need_pytest():
    if sh([PY, "-c", "import pytest"]).returncode != 0:
        out("skipped", f"pytest not importable with {PY}")


def redgreen():
    tests = new_python_tests()
    if not tests:
        out("passed", "no new python tests in the diff")
    need_pytest()
    ids = [f"{f}::{n}" for f, n in tests]
    with tempfile.TemporaryDirectory() as td:
        tar = subprocess.run(["git", "-C", str(ROOT), "archive", BASE], capture_output=True)
        if tar.returncode != 0:
            out("skipped", "git archive of the base ref failed")
        subprocess.run(["tar", "-x", "-C", td], input=tar.stdout, check=True)
        for f in {f for f, _ in tests}:
            dest = pathlib.Path(td) / f
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / f, dest)
        bad = []
        for i in ids:
            p, res = pytest_run(td, [i])
            if p.returncode == 0:
                bad.append(i)
    if bad:
        out("failed", f"not red: {len(bad)} new test(s) pass on base {BASE}: " + ", ".join(bad[:5]))
    _p, res = pytest_run(ROOT, ids)
    notgreen = [i for i in ids if res.get(i) != "PASSED"]
    if notgreen:
        out("failed", "not green on the working tree: " + ", ".join(notgreen[:5]))
    out("passed", f"{len(ids)} new test(s) fail on base and pass now")


def flake():
    tests = new_python_tests()
    if not tests:
        out("passed", "no new python tests in the diff")
    need_pytest()
    n = int(thresholds().get("flake_runs", 5))
    ids = [f"{f}::{t}" for f, t in tests]
    seen = {i: [] for i in ids}
    for _ in range(n):
        _p, res = pytest_run(ROOT, ids)
        for i in ids:
            seen[i].append(res.get(i, "MISSING"))
    flaky = [i for i, r in seen.items() if len(set(r)) > 1]
    broken = [i for i, r in seen.items() if set(r) == {"FAILED"} or set(r) == {"ERROR"} or set(r) == {"MISSING"}]
    if flaky:
        out("failed", f"flaky over {n} runs: " + ", ".join(flaky[:5]))
    if broken:
        out("failed", f"fails on every one of {n} runs: " + ", ".join(broken[:5]))
    out("passed", f"{len(ids)} new test(s) stable over {n} runs")


# ---------- mutation ----------
def parse_mutation(text):
    k = re.search(r"killed\D{0,3}(\d+)", text, re.IGNORECASE)
    s = re.search(r"survived\D{0,3}(\d+)", text, re.IGNORECASE)
    if k and s:
        return int(k.group(1)), int(s.group(1))
    e = re.search(r"🎉\s*(\d+).*?🙁\s*(\d+)", text)
    return (int(e.group(1)), int(e.group(2))) if e else None


def mutation():
    cmd = os.environ.get("EOS_CMD_MUTATION") or ("mutmut run" if have("mutmut") else "")
    if not cmd:
        out("skipped", "mutation tool not installed (mutmut) and gate.commands.mutation not set")
    first = cmd.split()[0]
    if not have(first):
        out("skipped", f"mutation command not found: {first}")
    if BASE:
        try:
            src = [f for f, i in collect(ROOT, BASE).items() if f.endswith(".py") and not TEST_RE.search(f) and not i["deleted"]]
        except RuntimeError:
            src = None
        if src is not None and not src:
            out("passed", "no changed source files to mutate (diff-scoped)")
    p = sh(cmd, shell=True)
    text = p.stdout + "\n" + p.stderr
    r = parse_mutation(text)
    if r is None:
        out("failed", f"could not parse mutation output of `{cmd}` (exit {p.returncode})")
    killed, survived = r
    total = killed + survived
    score = 100.0 * killed / total if total else 0.0
    thr = float(os.environ.get("EOS_MUTATION_THRESHOLD") or thresholds().get("mutation_threshold", 70))
    msg = f"mutation score {score:.0f}% ({killed} killed, {survived} survived), threshold {thr:g}%"
    out("passed" if total and score >= thr else "failed", msg)


# ---------- types / sast ----------
def types():
    cfg = [c for c in ("mypy.ini", ".mypy.ini") if (ROOT / c).is_file()]
    for f, pat in (("setup.cfg", r"^\[mypy"), ("pyproject.toml", r"^\[tool\.mypy")):
        if (ROOT / f).is_file() and re.search(pat, (ROOT / f).read_text(errors="replace"), re.MULTILINE):
            cfg.append(f)
    if cfg:
        if not have("mypy"):
            out("skipped", "mypy not installed")
        p = sh(["mypy", "."])
        print(p.stdout[-2000:])
        out("passed" if p.returncode == 0 else "failed", (p.stdout.strip().splitlines() or [""])[-1])
    if (ROOT / "tsconfig.json").is_file():
        if not have("tsc"):
            out("skipped", "tsc not installed")
        p = sh(["tsc", "--noEmit"])
        print(p.stdout[-2000:])
        out("passed" if p.returncode == 0 else "failed", "tsc --noEmit")
    out("skipped", "no type checker configured (mypy config or tsconfig.json)")


def sast():
    cfg = os.environ.get("EOS_SEMGREP_CONFIG") or next((c for c in (".semgrep.yml", ".semgrep") if (ROOT / c).exists()), "")
    if cfg and have("semgrep"):
        # Local rules only: no registry download, no metrics.
        p = sh(["semgrep", "scan", "--config", cfg, "--metrics=off", "--error", "--quiet"])
        print((p.stdout + p.stderr)[-2000:])
        out("passed" if p.returncode == 0 else "failed", f"semgrep, config {cfg}")
    if not has_py_files():
        out("skipped", "no local semgrep config with semgrep installed, and no python files for bandit")
    if not have("bandit"):
        out("skipped", "bandit not installed")
    p = sh(["bandit", "-r", ".", "-q", "-f", "json", "-x", "./.venv,./node_modules,./tests,./test"])
    try:
        res = json.loads(p.stdout)["results"]
    except (ValueError, KeyError):
        out("failed", f"could not parse bandit output (exit {p.returncode})")
    high = [r for r in res if str(r.get("issue_severity", "")).upper() == "HIGH"]
    for r in high[:10]:
        print(f"{r.get('filename')}:{r.get('line_number')} {r.get('test_id')} {r.get('issue_text')}")
    out("failed" if high else "passed", f"{len(high)} high-severity finding(s), {len(res)} total")


# ---------- SCA ----------
def waived_ids():
    ids, today = set(), datetime.date.today()
    for c in (ROOT / "docs/eos/security/waivers.jsonl", ROOT / ".eos/waivers.jsonl"):
        if c.is_file():
            for ln in c.read_text().splitlines():
                try:
                    w = json.loads(ln)
                    if datetime.date.fromisoformat(w["expires"]) >= today:
                        ids |= set(re.findall(r"[A-Z]+-\d{4}-\d+|GHSA-[\w-]+|CVE-\d+-\d+", w.get("scope", "")))
                except (ValueError, KeyError):
                    pass
    return ids


def sca():
    reqs = sorted(str(p.relative_to(ROOT)) for p in ROOT.glob("requirements*.txt"))
    locks = [f for f in ("package-lock.json", "poetry.lock", "uv.lock", "Pipfile.lock", "pnpm-lock.yaml", "yarn.lock")
             if (ROOT / f).is_file()]
    if not reqs and not locks:
        out("skipped", "no requirements*.txt or lockfile to scan (the ambient environment is never audited)")
    vulns = []
    ran = False
    if have("osv-scanner"):
        ran = True
        args = ["osv-scanner", "--format", "json"] + [x for f in reqs + locks for x in ("--lockfile", f)]
        p = sh(args)
        try:
            for r in json.loads(p.stdout).get("results", []):
                for pk in r.get("packages", []):
                    vulns += [(pk["package"]["name"], v["id"]) for v in pk.get("vulnerabilities", [])]
        except (ValueError, KeyError):
            out("failed", f"could not parse osv-scanner output (exit {p.returncode})")
    elif reqs and have("pip-audit"):
        ran = True
        for rq in reqs:
            p = sh(["pip-audit", "-r", rq, "--no-deps", "--disable-pip", "-f", "json"], timeout=300)
            try:
                d = json.loads(p.stdout)
            except ValueError:
                msg = (p.stderr or p.stdout)[-300:]
                if re.search(r"connection|resolve|network|timed? ?out|proxy|ssl", msg, re.IGNORECASE):
                    out("skipped", "vulnerability database unreachable (offline); SCA not performed")
                out("failed", f"could not parse pip-audit output for {rq}: {msg.strip()[-120:]}")
            for dep in (d.get("dependencies", d) if isinstance(d, dict) else d):
                vulns += [(dep["name"], v["id"]) for v in dep.get("vulns", [])]
    if not ran and "package-lock.json" in locks and have("npm"):
        ran = True
        p = sh(["npm", "audit", "--json", "--audit-level=high"], timeout=300)
        try:
            for name, v in (json.loads(p.stdout).get("vulnerabilities") or {}).items():
                if v.get("severity") in ("high", "critical"):
                    vulns += [(name, f"npm-{v.get('severity')}")]
        except ValueError:
            msg = (p.stderr or p.stdout)[-300:]
            if re.search(r"connection|resolve|network|timed? ?out|proxy|ssl|ENOTFOUND|EAI_AGAIN", msg, re.IGNORECASE):
                out("skipped", "npm registry unreachable (offline); SCA not performed")
            out("failed", f"could not parse npm audit output: {msg.strip()[-120:]}")
    if not ran:
        out("skipped", "no SCA tool installed (osv-scanner, pip-audit, npm) for the files present")
    waived = waived_ids()
    live = [(n, i) for n, i in vulns if i not in waived]
    for n, i in live[:10]:
        print(f"{n}: {i}")
    out("failed" if live else "passed", f"{len(live)} vulnerabilit(y/ies) without a waiver ({len(vulns) - len(live)} waived)")


# ---------- history secrets ----------
def history():
    if sh(["git", "rev-parse", "--is-inside-work-tree"]).returncode != 0:
        out("skipped", "not a git repository")
    if sh(["git", "rev-parse", "--verify", "-q", "HEAD"]).returncode != 0:
        out("passed", "no commits to scan")
    if have("gitleaks"):
        p = sh(["gitleaks", "detect", "--source", ".", "--no-banner", "--redact"])
        print(p.stdout[-1500:] + p.stderr[-500:])
        out("passed" if p.returncode == 0 else "failed", "gitleaks over full history (exit %d)" % p.returncode)
    p = subprocess.Popen(["git", "-C", str(ROOT), "log", "--all", "-p", "-U0", "--no-color", "--format=commit %h"],
                         stdout=subprocess.PIPE, text=True, errors="replace")
    commit, hits = "", []
    for ln in p.stdout:
        if ln.startswith("commit "):
            commit = ln.split()[1]
        elif ln.startswith("+") and not ln.startswith("+++") and SECRET_PAT.search(ln):
            hits.append((commit, SECRET_PAT.sub("<redacted>", ln[1:].strip())[:100]))
    p.wait()
    for c, t in hits[:10]:
        print(f"commit {c}: {t}")
    out("failed" if hits else "passed", f"regex fallback over history (gitleaks not installed): {len(hits)} possible secret(s)")


# ---------- licence ----------
DEFAULT_LICENCES = ["MIT", "BSD", "Apache", "ISC", "PSF", "Python Software Foundation", "MPL-2.0", "Unlicense", "0BSD", "CC0"]


def licence():
    if not (list(ROOT.glob("requirements*.txt")) or (ROOT / "pyproject.toml").is_file()):
        out("skipped", "no python dependency manifest; no other licence tool supported")
    if not have("pip-licenses"):
        out("skipped", "pip-licenses not installed")
    allow = list(DEFAULT_LICENCES)
    af = ROOT / ".eos" / "licence-allowlist.txt"
    if af.is_file():
        allow = [ln.split("#")[0].strip() for ln in af.read_text().splitlines() if ln.split("#")[0].strip()]
    p = sh(["pip-licenses", "--format=json"])
    try:
        pk = json.loads(p.stdout)
    except ValueError:
        out("failed", f"could not parse pip-licenses output (exit {p.returncode})")
    bad = []
    for x in pk:
        lic = str(x.get("License", "UNKNOWN"))
        if lic.upper() in ("UNKNOWN", "") or not any(a.lower() in lic.lower() for a in allow):
            bad.append(f"{x.get('Name')} ({lic})")
    for b in bad[:10]:
        print(b)
    out("failed" if bad else "passed", f"{len(bad)} package(s) with a licence not on the allowlist (of {len(pk)})")


# ---------- sbom ----------
def sbom():
    if not have("syft"):
        out("skipped", "syft not installed")
    p = sh(["syft", "dir:.", "-o", "cyclonedx-json", "-q"])
    try:
        doc = json.loads(p.stdout)
        comps = doc.get("components", [])
    except ValueError:
        out("failed", f"could not parse syft output (exit {p.returncode})")
    if not comps:
        out("failed", "SBOM has zero components")
    h = sha256_bytes(p.stdout.encode())
    d = ROOT / "docs" / "eos" / "security"
    if (ROOT / "docs" / "eos").is_dir():
        d.mkdir(parents=True, exist_ok=True)
        (d / "sbom.cdx.json").write_text(p.stdout)
    out("passed", f"CycloneDX SBOM with {len(comps)} component(s), sha256 {h}")


if __name__ == "__main__":
    fn = {"redgreen": redgreen, "flake": flake, "mutation": mutation, "types": types, "sast": sast, "sca": sca,
          "history": history, "licence": licence, "sbom": sbom}.get(sys.argv[1] if len(sys.argv) > 1 else "")
    if fn is None:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    fn()
