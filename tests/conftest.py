import json
import os
import pathlib
import shutil
import subprocess
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
SAMPLE = REPO / "examples" / "sample-app"
PY = sys.executable
ENV = {**os.environ, "EOS_PYTHON": PY}


def run(args, cwd=None, env=None, input=None, timeout=120):
    """Run a command, return CompletedProcess with combined output in .out"""
    p = subprocess.run([str(a) for a in args], cwd=cwd, env={**ENV, **(env or {})}, input=input,
                       capture_output=True, text=True, timeout=timeout)
    p.out = p.stdout + p.stderr
    return p


def script(rel):
    return str(REPO / "scripts" / rel)


@pytest.fixture
def sample(tmp_path):
    """A fresh copy of examples/sample-app (never touches the original)."""
    dest = tmp_path / "sample"
    shutil.copytree(SAMPLE, dest, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    return dest


@pytest.fixture
def root(tmp_path):
    """A minimal valid project root: schemas copied, one skill, README with counts markers."""
    r = tmp_path / "root"
    shutil.copytree(REPO / "schemas", r / "schemas")
    (r / "skills" / "demo").mkdir(parents=True)
    (r / "skills" / "demo" / "SKILL.md").write_text(
        "---\nname: demo\ndescription: Demo skill. Use when the user asks to demo the validators here.\n---\n# Demo\n")
    (r / "README.md").write_text("# T\n\n<!-- counts:start -->\nx\n<!-- counts:end -->\n")
    return r


def write(path, text):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def jsonl(path):
    return [json.loads(line) for line in pathlib.Path(path).read_text().splitlines() if line.strip()]


@pytest.fixture
def git_repo(tmp_path):
    """An empty git repository with a local identity (no commits yet)."""
    r = tmp_path / "gitrepo"
    r.mkdir()
    for a in (["init", "-q"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"],
              ["config", "commit.gpgsign", "false"]):
        subprocess.run(["git", "-C", str(r), *a], check=True, capture_output=True)
    return r
