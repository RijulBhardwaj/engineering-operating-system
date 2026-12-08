"""Git helpers (shell out to `git -C root`)."""
import subprocess


class GitError(RuntimeError):
    pass


def _git(root, *args):
    p = subprocess.run(["git", "-C", str(root), *args], capture_output=True)
    if p.returncode != 0:
        raise GitError(p.stderr.decode("utf-8", "replace").strip() or f"git {args[0]} failed")
    return p.stdout


def diff_files(base, root):
    """Paths changed between `base` and the working tree (renames reported as delete + add)."""
    out = _git(root, "diff", "--name-only", "--no-renames", "-z", base, "--")
    return [p for p in out.decode("utf-8").split("\0") if p]


def diff_text(base, root, paths=None):
    """Unified diff of the working tree against `base`, optionally limited to `paths`."""
    args = ["diff", "--no-color", "--no-ext-diff", "--no-renames", base, "--"]
    return _git(root, *args, *(paths or [])).decode("utf-8", "replace")


def head_commit(root):
    """Full SHA of HEAD, or None when the repository has no commits."""
    try:
        return _git(root, "rev-parse", "--verify", "HEAD").decode().strip()
    except GitError:
        return None
