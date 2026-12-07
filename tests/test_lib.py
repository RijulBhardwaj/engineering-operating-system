"""Offline tests for the shared validator libs (G-002)."""
import json
import pathlib
import subprocess
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts" / "validate"))

import _artifact as art  # noqa: E402
import _common as c  # noqa: E402
import _git as g  # noqa: E402
import _md as md  # noqa: E402


def git(r, *a):
    subprocess.run(["git", "-C", str(r), *a], check=True, capture_output=True)


# ---- _common -------------------------------------------------------------

def test_exit_constants():
    assert (c.EXIT_OK, c.EXIT_FAIL, c.EXIT_USAGE, c.EXIT_SKIPPED) == (0, 1, 2, 3)
    assert (c.EXIT_CAP_ITER, c.EXIT_REPEAT, c.EXIT_NO_PROGRESS) == (10, 11, 12)
    assert (c.EXIT_WALL, c.EXIT_COST, c.EXIT_OSCILLATION) == (13, 14, 15)


def test_parser_default_unchanged():
    ns = c.parser("x").parse_args([])
    assert ns.root == str(c.DEFAULT_ROOT)
    assert not hasattr(ns, "docs") and not hasattr(ns, "json")


def test_parser_project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    ns = c.parser("x", project=True).parse_args([])
    assert pathlib.Path(ns.root) == pathlib.Path.cwd()
    assert ns.docs == str(pathlib.Path.cwd() / "docs" / "eos") and ns.json is False
    ns = c.parser("x", project=True).parse_args(["--root", "/r", "--json"])
    assert ns.docs == "/r/docs/eos" and ns.json is True
    ns = c.parser("x", project=True).parse_args(["--root", "/r", "--docs", "/d"])
    assert ns.docs == "/d"


def test_report_text_backward_compatible(capsys):
    r = c.Report("t")
    r.ok(2)
    r.error("a.md", "bad")
    assert r.finish() == 1
    assert capsys.readouterr().out == "ERROR a.md: bad\nFAIL t: 1 error(s), 2 item(s) checked ok\n"
    r = c.Report("t")
    r.ok()
    assert r.finish() == 0
    assert capsys.readouterr().out == "PASS t: 1 item(s) checked\n"


def test_report_error_maps_to_finding_E():
    r = c.Report("t")
    r.error("a.md", "bad")
    assert r.findings == [{"id": "E", "severity": "error", "path": "a.md", "line": 0, "message": "bad"}]


def test_report_finding_text_and_warn(capsys):
    r = c.Report("t")
    r.finding("PRD-1", "error", "PRD.md", 7, "dup")
    r.finding("PRD-2", "warn", "PRD.md", 9, "meh")
    assert r.finish() == 1
    out = capsys.readouterr().out
    assert "ERROR PRD.md:7: [PRD-1] dup" in out and "WARN PRD.md:9: [PRD-2] meh" in out
    assert "1 error(s)" in out


def test_warn_only_passes(capsys):
    r = c.Report("t")
    r.finding("W", "warn", "p", 1, "m")
    assert r.finish() == 0
    assert "PASS t" in capsys.readouterr().out


def test_finding_bad_severity():
    with pytest.raises(ValueError):
        c.Report("t").finding("X", "fatal", "p", 1, "m")


def test_report_json(capsys):
    r = c.Report("prd_lint")
    r.finding("A", "error", "p", 3, "m")
    assert r.finish(json_out=True) == 1
    d = json.loads(capsys.readouterr().out)
    assert d == {"tool": "prd_lint", "status": "failed",
                 "findings": [{"id": "A", "severity": "error", "path": "p", "line": 3, "message": "m"}]}
    r = c.Report("prd_lint")
    assert r.finish(json_out=True) == 0
    assert json.loads(capsys.readouterr().out) == {"tool": "prd_lint", "status": "passed", "findings": []}


def test_report_skip(capsys):
    r = c.Report("sast")
    r.skip("semgrep missing")
    assert r.finish() == 3
    cap = capsys.readouterr()
    assert cap.out == "" and "semgrep missing" in cap.err
    r = c.Report("sast")
    r.skip("semgrep missing")
    r.error("x", "ignored for status")
    assert r.finish(json_out=True) == 3
    cap = capsys.readouterr()
    d = json.loads(cap.out)
    assert d["status"] == "skipped" and d["reason"] == "semgrep missing"
    assert "semgrep missing" in cap.err


def test_load_thresholds(tmp_path):
    plugin = tmp_path / "plugin"
    (plugin / "policies").mkdir(parents=True)
    (plugin / "policies" / "factory-thresholds.yaml").write_text("flake_runs: 5\nmutation_threshold: 70\n")
    root = tmp_path / "proj"
    (root / "docs" / "eos").mkdir(parents=True)
    assert c.load_thresholds(root, plugin) == {"flake_runs": 5, "mutation_threshold": 70}
    (root / "project.yaml").write_text("thresholds: {flake_runs: 9}\n")
    assert c.load_thresholds(root, plugin) == {"flake_runs": 9, "mutation_threshold": 70}
    (root / "docs" / "eos" / "project.yaml").write_text("thresholds: {mutation_threshold: 80}\n")
    assert c.load_thresholds(root, plugin) == {"flake_runs": 5, "mutation_threshold": 80}


def test_load_thresholds_missing_files(tmp_path):
    assert c.load_thresholds(tmp_path, tmp_path / "none") == {}


def test_load_thresholds_default_plugin_root(tmp_path):
    assert isinstance(c.load_thresholds(tmp_path), dict)


# ---- _artifact -----------------------------------------------------------

def test_crlf_and_lf_hash_equal(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.write_bytes(b"x\r\ny\r\n")
    b.write_bytes(b"x\ny\n")
    assert art.sha256_file(a) == art.sha256_file(b) == art.sha256_bytes(b"x\ny\n")


def test_normalize_only_crlf():
    assert art.normalize_bytes(b"a\r\nb\rc\n\r\r\n") == b"a\nb\rc\n\r\n"


def test_one_byte_changes_hash():
    assert art.sha256_bytes(b"abc") != art.sha256_bytes(b"abcd")
    assert art.sha256_bytes(b"") == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


def test_sha256_json_canonical():
    assert art.sha256_json({"b": 1, "a": [1, 2]}) == art.sha256_json({"a": [1, 2], "b": 1})
    assert art.sha256_json({"a": 1}) != art.sha256_json({"a": 2})
    import hashlib
    assert art.sha256_json({"b": "é", "a": 1}) == hashlib.sha256('{"a":1,"b":"é"}'.encode()).hexdigest()


# ---- _md -----------------------------------------------------------------

DOC = """---
name: x
tags: [a]
---
# Title

## Requirements
REQ-1 the system shall respond. NFR-2 latency. REQ-3 and REQ-1 again.

```
# not a heading REQ-99 fast
```

## Table
| ID | Text |
|----|------|
| REQ-1 | a \\| b |
| REQ-2 | c |

### Sub
text
## Next
"""


def test_headings():
    hs = md.headings(DOC)
    assert [(h.level, h.title) for h in hs] == [
        (1, "Title"), (2, "Requirements"), (2, "Table"), (3, "Sub"), (2, "Next")]
    assert hs[0].line == 5


def test_req_ids():
    assert md.req_ids(DOC) == ["REQ-1", "NFR-2", "REQ-3", "REQ-1", "REQ-99", "REQ-1", "REQ-2"]
    assert md.req_ids("REQ-1 REQ-2 REQ-3 XREQ-4 REQ-") == ["REQ-1", "REQ-2", "REQ-3"]


def test_tables():
    t = md.tables(DOC)
    assert len(t) == 1
    assert t[0]["header"] == ["ID", "Text"]
    assert t[0]["rows"] == [["REQ-1", "a | b"], ["REQ-2", "c"]]
    assert t[0]["line"] == 15


def test_tables_none_and_multiple():
    assert md.tables("a | b\nno separator\n") == []
    two = "|a|\n|-|\n|1|\n\ntext\n\n|b|c|\n|:-|-:|\n|2|3|\n"
    t = md.tables(two)
    assert [x["header"] for x in t] == [["a"], ["b", "c"]]
    assert t[1]["rows"] == [["2", "3"]]


def test_vague_terms():
    text = "The app is fast and Scalable, etc. It is user-friendly.\nAs needed, be secure.\nfastest, insecure ok\n"
    got = md.vague_terms(text)
    assert ("fast", 1) in got and ("scalable", 1) in got and ("etc", 1) in got
    assert ("user-friendly", 1) in got and ("as needed", 2) in got and ("secure", 2) in got
    assert not [x for x in got if x[1] == 3]


def test_vague_terms_skip_fences_and_custom():
    assert md.vague_terms("```\nfast\n```\n") == []
    assert md.vague_terms("TBD here", terms=("TBD",)) == [("TBD", 1)]


def test_frontmatter():
    d, body = md.frontmatter(DOC)
    assert d == {"name": "x", "tags": ["a"]} and body.startswith("# Title")
    assert md.frontmatter("# no fm\n") == ({}, "# no fm\n")
    with pytest.raises(ValueError):
        md.frontmatter("---\nname: x\n")
    with pytest.raises(ValueError):
        md.frontmatter("---\n- a\n---\nbody")
    assert md.frontmatter("---\r\na: 1\r\n---\r\nb\r\n")[0] == {"a": 1}


def test_section():
    assert md.section(DOC, "requirements").startswith("REQ-1 the system")
    assert "# not a heading" in md.section(DOC, "Requirements")
    tbl = md.section(DOC, "Table")
    assert "### Sub" in tbl and "## Next" not in tbl
    assert md.section(DOC, "Missing") is None
    assert md.section("## Last\nend\n", "Last") == "end"


# ---- _git ----------------------------------------------------------------

def test_head_commit_empty_and_after(git_repo):
    assert g.head_commit(git_repo) is None
    (git_repo / "a.txt").write_text("1\n")
    git(git_repo, "add", ".")
    git(git_repo, "commit", "-qm", "c1")
    sha = g.head_commit(git_repo)
    assert len(sha) == 40 and sha == subprocess.run(
        ["git", "-C", str(git_repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def test_diff_files_and_text(git_repo):
    (git_repo / "a.txt").write_text("1\n")
    (git_repo / "b.txt").write_text("1\n")
    git(git_repo, "add", ".")
    git(git_repo, "commit", "-qm", "c1")
    base = g.head_commit(git_repo)
    (git_repo / "a.txt").write_text("2\n")
    (git_repo / "sub").mkdir()
    (git_repo / "sub" / "c.txt").write_text("new\n")
    git(git_repo, "add", ".")
    git(git_repo, "commit", "-qm", "c2")
    assert sorted(g.diff_files(base, git_repo)) == ["a.txt", "sub/c.txt"]
    full = g.diff_text(base, git_repo)
    assert "+2" in full and "+new" in full
    only = g.diff_text(base, git_repo, paths=["sub"])
    assert "+new" in only and "a.txt" not in only
    assert g.diff_files("HEAD", git_repo) == []
    assert g.diff_text("HEAD", git_repo) == ""


def test_diff_includes_worktree_changes(git_repo):
    (git_repo / "a.txt").write_text("1\n")
    git(git_repo, "add", ".")
    git(git_repo, "commit", "-qm", "c1")
    (git_repo / "a.txt").write_text("changed\n")
    assert g.diff_files("HEAD", git_repo) == ["a.txt"]


def test_git_errors(git_repo, tmp_path):
    with pytest.raises(g.GitError):
        g.diff_files("nonexistent-ref", git_repo)
    assert g.head_commit(tmp_path / "missing-dir") is None
