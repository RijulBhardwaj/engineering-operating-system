#!/usr/bin/env python3
"""Implementation of deps-check.sh (see that file for usage)."""
import json
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "validate"))
from _common import Report, parser

LOCKS = ["poetry.lock", "uv.lock", "Pipfile.lock", "package-lock.json", "yarn.lock", "pnpm-lock.yaml"]
POPULAR = ["requests", "numpy", "pandas", "django", "flask", "urllib3", "boto3", "pytest", "scipy", "pillow",
           "cryptography", "pyyaml", "setuptools", "express", "react", "lodash", "axios", "webpack", "typescript"]
REQ_RE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")


def norm(n):
    return re.sub(r"[-_.]+", "-", n.strip().lower())


def git(root, *a):
    p = subprocess.run(["git", "-C", str(root), *a], capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode("utf-8", "replace").strip())
    return p.stdout.decode("utf-8", "replace")


def show(root, base, path):
    try:
        return git(root, "show", f"{base}:{path}")
    except RuntimeError:
        return ""


def names_from(path, text):
    out = set()
    base = path.rsplit("/", 1)[-1]
    if base.startswith("requirements") and base.endswith(".txt"):
        for ln in text.splitlines():
            ln = ln.split("#")[0]
            if ln.strip() and not ln.strip().startswith("-"):
                m = REQ_RE.match(ln)
                if m:
                    out.add(norm(m.group(1)))
    elif base == "package.json":
        try:
            d = json.loads(text or "{}")
        except ValueError:
            return out
        for k in ("dependencies", "devDependencies"):
            out |= {norm(x) for x in (d.get(k) or {})}
    elif base == "pyproject.toml":
        try:
            import tomllib
            d = tomllib.loads(text or "")
        except Exception:
            return out
        for ln in (d.get("project", {}).get("dependencies") or []):
            m = REQ_RE.match(ln)
            if m:
                out.add(norm(m.group(1)))
        for _g, items in (d.get("project", {}).get("optional-dependencies") or {}).items():
            for ln in items:
                m = REQ_RE.match(ln)
                if m:
                    out.add(norm(m.group(1)))
    return out


def dist(a, b):
    """Levenshtein distance capped at 2."""
    if abs(len(a) - len(b)) > 1:
        return 2
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def main():
    p = parser("Offline dependency check.", project=True)
    p.add_argument("--base")
    p.add_argument("--allowlist")
    a = p.parse_args()
    rep = Report("deps-check")
    root = pathlib.Path(a.root)
    if not a.base:
        rep.skip("no base ref (pass --base REF)")
        return rep.finish(a.json)
    try:
        changed = set(git(root, "diff", "--name-only", "--no-renames", a.base, "--").split("\n"))
        changed |= set(git(root, "ls-files", "--others", "--exclude-standard").split("\n"))
        changed.discard("")
        tracked = set(git(root, "ls-files").split("\n")) | changed
    except RuntimeError as e:
        rep.skip(f"git unavailable: {e}")
        return rep.finish(a.json)
    manifests = sorted(f for f in changed if re.search(r"(^|/)(requirements[^/]*\.txt|package\.json|pyproject\.toml)$", f)
                       and (root / f).is_file())
    lockfiles = [f for f in tracked if f.rsplit("/", 1)[-1] in LOCKS]
    pinned_reqs = any(re.match(r"requirements[^/]*\.txt$", f.rsplit("/", 1)[-1]) for f in tracked)
    if not manifests:
        rep.ok()
        return rep.finish(a.json)
    if not lockfiles and not pinned_reqs:
        rep.skip("no lockfile or requirements file found (SUPPLY-R1); dependency check not possible")
        return rep.finish(a.json)

    allow_path = pathlib.Path(a.allowlist) if a.allowlist else root / ".eos" / "dep-allowlist.txt"
    if not allow_path.is_absolute():
        allow_path = root / allow_path
    allow = set()
    if allow_path.is_file():
        for ln in allow_path.read_text().splitlines():
            ln = ln.split("#")[0].strip()
            if ln:
                allow.add(norm(ln))
    new_any = False
    for m in manifests:
        old = names_from(m, show(root, a.base, m))
        cur = names_from(m, (root / m).read_text(encoding="utf-8", errors="replace"))
        for n in sorted(cur - old):
            new_any = True
            rep.ok()
            if n not in allow:
                rep.finding("DEP-NOT-ALLOWED", "error", m, 0,
                            f"new dependency '{n}' is not on the allowlist ({allow_path.name})")
                for q in sorted(allow | set(POPULAR)):
                    if q != n and dist(n, q) == 1:
                        rep.finding("DEP-TYPOSQUAT", "error", m, 0, f"'{n}' is one edit from '{q}' (possible typosquat)")
                        break
    if new_any and lockfiles and not any(f in changed for f in lockfiles):
        rep.finding("DEP-LOCK-STALE", "error", ",".join(lockfiles), 0,
                    "dependencies were added but no lockfile changed in the diff")
    return rep.finish(a.json)


if __name__ == "__main__":
    sys.exit(main())
