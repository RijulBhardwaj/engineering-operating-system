#!/usr/bin/env python3
"""Helpers for run.sh and gate steps (not a user-facing CLI).

  _gate.py config PROJECT_DIR OUT.json   merged gate config + thresholds + profile as JSON
  _gate.py report ...                    (called by run.sh) write gate-report.json
  _gate.py diff-hash --root DIR --base REF   print sha256 of the gate-change diff
  _gate.py diff --root DIR --base REF        print the gate-change diff (what approve.py hashes)
"""
import glob
import json
import os
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "validate"))
from _artifact import sha256_bytes, sha256_json
from _common import load_thresholds

PLUGIN = pathlib.Path(__file__).resolve().parents[2]
GATE_PATHSPECS = [".eos", ".github/workflows", "scripts/gate", "ruff.toml", ".ruff.toml", ".flake8",
                  ".pylintrc", "mypy.ini", ".shellcheckrc", ".pre-commit-config.yaml", ".gitleaks.toml",
                  ".eslintrc", ".eslintrc.json", ".eslintrc.js", ".eslintrc.yml", "eslint.config.js",
                  "eslint.config.mjs"]


def load_project(root):
    try:
        import yaml
    except ImportError:
        return {}
    for cand in (pathlib.Path(root) / "docs" / "eos" / "project.yaml", pathlib.Path(root) / "project.yaml"):
        if cand.is_file():
            data = yaml.safe_load(cand.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
    return {}


def profile_of(proj):
    if proj.get("risk_tier") == "high":
        return "strict"
    if proj.get("size") == "small" and proj.get("risk_tier") == "low":
        return "lite"
    return "standard"


def cmd_config(root, out):
    proj = load_project(root)
    try:
        thr = load_thresholds(root)
    except Exception:  # missing PyYAML etc.: no thresholds, steps fall back to their defaults
        thr = {}
    gate = proj.get("gate") if isinstance(proj.get("gate"), dict) else {}
    cfg = {"gate": gate, "thresholds": thr, "profile": proj.get("profile") or profile_of(proj),
           "risk_tier": proj.get("risk_tier")}
    pathlib.Path(out).write_text(json.dumps(cfg))


def gate_diff(root, base):
    args = ["git", "-C", str(root), "diff", "--no-color", "--no-ext-diff", "--no-renames", base, "--"]
    tracked = subprocess.run(args + GATE_PATHSPECS, capture_output=True)
    if tracked.returncode != 0:
        raise SystemExit(tracked.stderr.decode("utf-8", "replace"))
    out = tracked.stdout
    # untracked files under the gate pathspecs are changes too
    un = subprocess.run(["git", "-C", str(root), "ls-files", "--others", "--exclude-standard", "-z", "--"]
                        + GATE_PATHSPECS, capture_output=True).stdout.decode().split("\0")
    for f in sorted(x for x in un if x):
        out += b"untracked: " + f.encode() + b"\n" + (pathlib.Path(root) / f).read_bytes() + b"\n"
    return out


def cmd_report(a):
    d, report = a[0], a[1]
    e = os.environ
    cfg = json.load(open(e["CFG"]))
    steps = []
    for name_f in sorted(glob.glob(d + "/*.name")):
        b = name_f[:-5]

        def rd(ext, b=b):
            return open(b + ext).read()
        ex = rd(".exit")
        s = {"name": rd(".name"), "layer": rd(".layer") or None, "status": rd(".status"),
             "exit_code": int(ex) if ex else None, "reason": rd(".reason") or None,
             "output_tail": rd(".out").splitlines()}
        if rd(".advisory"):
            s["advisory"] = True
        steps.append(s)
    required = [x for x in (e.get("REQUIRED", "").split(",")) if x]
    names = [s["name"] for s in steps]
    rep = {"schema_version": 1, "project_dir": os.path.basename(e["DIR"]), "stacks": e["STACKS"].split(),
           "started_at": e["STARTED"], "overall": e["OVERALL"], "base_ref": e.get("BASE") or None,
           "config_hash": sha256_json({"gate": cfg["gate"], "steps": names}), "required_layers": required,
           "profile": cfg["profile"], "steps": steps}
    skipped = [s["name"] for s in steps if s["status"] == "skipped"]
    rep["complete"] = not skipped
    rep["skipped"] = skipped
    rep["source_fingerprint"] = e.get("FP") or None
    if e.get("UNMET"):
        rep["required_unmet"] = e["UNMET"].split("|")
    open(report, "w").write(json.dumps(rep, indent=2) + "\n")


def main(argv):
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    c = argv[1]
    if c == "config":
        cmd_config(argv[2], argv[3])
    elif c == "report":
        cmd_report(argv[2:])
    elif c in ("diff", "diff-hash"):
        root = argv[argv.index("--root") + 1] if "--root" in argv else "."
        base = argv[argv.index("--base") + 1]
        d = gate_diff(root, base)
        if c == "diff":
            sys.stdout.buffer.write(d)
        else:
            print(sha256_bytes(d))
    else:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
