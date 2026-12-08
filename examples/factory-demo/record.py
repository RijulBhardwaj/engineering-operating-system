#!/usr/bin/env python3
"""Re-record the real outputs of the demo walk (maintainers only; the tests never run this).

Runs `scripts/factory/run.py walk --walk examples/factory-demo/walk.json --dry-run` in a temp dir,
then replaces, from that run:
  recorded/outputs/   verdicts/, approvals.jsonl, gate-report.json, run-state.json, walk-result.json,
                      ship-check.txt, walk-transcript.txt
  project/            the post-ship tree (sample app + docs/eos + audit events), without .git and without the
                      walk's .gitignore (it would hide observability/, which holds the verdict audit events)
Authored inputs (PRD, design, replies, ...) are never touched. Timestamps, run id and commit shas
differ on every run, so tests compare structure, not bytes.

Usage: python3 examples/factory-demo/record.py
"""
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[1]
PY = sys.executable
SKIP = shutil.ignore_patterns(".git", ".gitignore", "__pycache__", ".pytest_cache", ".ruff_cache", "walk-result.json")


def sh(argv, cwd=None):
    p = subprocess.run(argv, cwd=cwd, capture_output=True, text=True)
    return p.returncode, (p.stdout + p.stderr)


def main():
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="eos-demo-record-"))
    wd = tmp / "workdir"
    try:
        walk_cmd = [PY, "scripts/factory/run.py", "walk", "--walk", "examples/factory-demo/walk.json", "--dry-run",
                    "--workdir", str(wd), "--keep"]
        rc, walk_out = sh(walk_cmd, REPO)
        if rc != 0:
            print(walk_out)
            return 1
        # walk-result.json is the walk's own output; move it aside so the `approved` check sees only project files
        walk_result = tmp / "walk-result.json"
        shutil.move(str(wd / "walk-result.json"), walk_result)
        ship_cmd = ["bash", "scripts/release/ship-check.sh", "--root", str(wd), "--commit", "approved"]
        rc2, ship_out = sh(ship_cmd, REPO)
        vlist = []
        for art in ("PRD.md", "design.md", "review-findings.md"):
            _, o = sh([PY, "scripts/gate/verdict.py", "list", "--root", str(wd), "--artifact", f"docs/eos/{art}"], REPO)
            vlist.append(f"$ verdict.py list --artifact docs/eos/{art}\n{o.rstrip()}\n")
        transcript = ("$ python3 scripts/factory/run.py walk --walk examples/factory-demo/walk.json --dry-run --keep\n"
                      + walk_out.rstrip() + "\n\n$ bash scripts/release/ship-check.sh --root <workdir> --commit approved\n"
                      + ship_out.rstrip() + f"\n(exit {rc2})\n\n" + "\n".join(vlist))
        transcript = transcript.replace(str(wd), "<workdir>")
        transcript = re.sub(r"run-\d{8}T\d{6}-[0-9a-f]{6}", "run-<id>", transcript)
        out = HERE / "recorded" / "outputs"
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        d = wd / "docs" / "eos"
        shutil.copytree(d / "verdicts", out / "verdicts")
        for f in ("run-state.json", "gate-report.json"):
            shutil.copy2(d / f, out / f)
        shutil.copy2(d / "security" / "approvals.jsonl", out / "approvals.jsonl")
        shutil.copy2(walk_result, out / "walk-result.json")
        (out / "ship-check.txt").write_text(ship_out.replace(str(wd), "<workdir>"), encoding="utf-8")
        (out / "walk-transcript.txt").write_text(transcript, encoding="utf-8")
        proj = HERE / "project"
        shutil.rmtree(proj, ignore_errors=True)
        shutil.copytree(wd, proj, ignore=SKIP)
        print(f"recorded from {wd}; ship-check exit {rc2}")
        return 0 if rc2 == 0 else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
