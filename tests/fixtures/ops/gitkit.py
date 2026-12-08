"""Helpers that build temp git repositories with dated commits and tags (offline, no network)."""
import os
import subprocess


def git(repo, *args, date=None):
    env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}
    if date:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = date
    p = subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@example.com", "-c", "user.name=t",
                        "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *args],
                       capture_output=True, text=True, env=env)
    assert p.returncode == 0, p.stderr
    return p.stdout


def commit(repo, msg, files=None, date="2026-01-01T00:00:00+00:00"):
    for name, text in (files or {"f.txt": msg}).items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", msg, date=date)


def tag(repo, name, date):
    git(repo, "tag", "-a", "-m", name, name, date=date)
