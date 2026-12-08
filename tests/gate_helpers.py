"""Helpers for the gate tests: temp git repos, fake tools on PATH, direct step runs."""
import json
import pathlib
import stat
import subprocess

from conftest import REPO, run, write

STEPS = REPO / "scripts" / "gate" / "steps.d"
GATE = REPO / "scripts" / "gate"
CANNED = REPO / "tests" / "fixtures" / "gate" / "canned"
SAFE_PATH = "/usr/bin:/bin"  # EOS_PYTHON is absolute (conftest), so external tools in /usr/local/bin stay absent


def git(repo, *args):
    p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    return p.stdout.strip()


def init_repo(path, files):
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q")
    git(path, "config", "user.email", "t@example.com")
    git(path, "config", "user.name", "t")
    git(path, "config", "commit.gpgsign", "false")
    for name, text in files.items():
        write(path / name, text)
    commit(path, "base")
    return path


def commit(repo, msg="c"):
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", msg)
    return git(repo, "rev-parse", "HEAD")


def fake_tool(bindir, name, body):
    bindir.mkdir(parents=True, exist_ok=True)
    f = bindir / name
    f.write_text("#!/bin/sh\n" + body + "\n")
    f.chmod(f.stat().st_mode | stat.S_IEXEC)
    return bindir


def step(name, proj, base="", path=None, env=None):
    out = pathlib.Path(proj) / ".step-out.json"
    e = {"EOS_PROJECT_DIR": str(proj), "EOS_BASE_REF": base, "EOS_STEP_OUT": str(out), "EOS_PLUGIN_DIR": str(REPO),
         "PATH": path or SAFE_PATH, **(env or {})}
    p = run(["bash", STEPS / name], cwd=proj, env=e)
    p.detail = json.loads(out.read_text())["detail"] if out.exists() else ""
    if out.exists():
        out.unlink()
    return p
