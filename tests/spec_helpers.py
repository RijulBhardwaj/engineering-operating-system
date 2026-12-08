"""Helpers for the spec lint tests: copy the good fixture set and mutate one file."""
import json
import pathlib
import shutil

from conftest import REPO, run, script

GOOD = REPO / "tests" / "fixtures" / "spec" / "good"


def project(tmp_path, **edits):
    """Copy the good fixtures into tmp_path/docs and apply {relative path: (old, new)} edits."""
    d = tmp_path / "docs"
    shutil.copytree(GOOD, d)
    for rel_path, pairs in edits.items():
        f = d / rel_path
        text = f.read_text()
        for old, new in ([pairs] if isinstance(pairs, tuple) else pairs):
            assert old in text, f"fixture edit target not found in {rel_path}: {old!r}"
            text = text.replace(old, new, 1)
        f.write_text(text)
    return d


def lint(tool, tmp_path, *extra, **edits):
    d = project(tmp_path, **edits)
    return run([script(f"validate/{tool}.py"), "--root", tmp_path, "--docs", d, *extra])


def fails(p, ident, fragment=None):
    assert p.returncode == 1, p.out
    assert f"[{ident}]" in p.out, p.out
    if fragment:
        assert fragment in p.out, p.out


def json_result(p):
    return json.loads(p.stdout)
