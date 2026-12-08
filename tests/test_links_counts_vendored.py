import json

from conftest import REPO, run, script, write

LINKS = script("validate/links.py")
COUNTS = script("validate/counts.py")
VENDORED = script("validate/vendored.py")


# ---- links ----
def test_links_real_repo():
    p = run([LINKS])
    assert p.returncode == 0, p.out


def test_links_good_and_broken(tmp_path):
    write(tmp_path / "a.md", "[ok](b.md) ![img](img.png) [dir](sub/)\n")
    write(tmp_path / "b.md", "x")
    write(tmp_path / "img.png", "x")
    (tmp_path / "sub").mkdir()
    assert run([LINKS, "--root", tmp_path]).returncode == 0
    write(tmp_path / "a.md", "[bad](missing.md)\n")
    p = run([LINKS, "--root", tmp_path])
    assert p.returncode == 1 and "a.md:1" in p.out and "missing.md" in p.out


def test_broken_image_fails(tmp_path):
    write(tmp_path / "a.md", "![x](nope.png)\n")
    assert run([LINKS, "--root", tmp_path]).returncode == 1


def test_links_ignores_external_anchor_and_code(tmp_path):
    write(tmp_path / "a.md", "[w](https://example.com/x) [m](mailto:a@b.c) [h](#top)\n"
          "`[c](inline-missing.md)`\n```\n[f](fenced-missing.md)\n```\n")
    assert run([LINKS, "--root", tmp_path]).returncode == 0


def test_links_anchor_is_stripped(tmp_path):
    write(tmp_path / "a.md", "[s](b.md#section)\n")
    write(tmp_path / "b.md", "x")
    assert run([LINKS, "--root", tmp_path]).returncode == 0


# ---- counts ----
def test_counts_real_repo_in_sync():
    p = run([COUNTS, "--check"])
    assert p.returncode == 0, p.out


def test_counts_write_then_check(root):
    assert run([COUNTS, "--check", "--root", root]).returncode == 1  # COUNTS.md missing, README stale
    assert run([COUNTS, "--root", root]).returncode == 0
    assert (root / "docs/generated/COUNTS.md").is_file()
    assert "| Skills (`skills/`) | 1 |" in (root / "README.md").read_text()
    assert run([COUNTS, "--check", "--root", root]).returncode == 0


def test_counts_detects_drift(root):
    run([COUNTS, "--root", root])
    write(root / "skills/second/SKILL.md", "---\nname: second\n---\n")
    p = run([COUNTS, "--check", "--root", root])
    assert p.returncode == 1 and "drift" in p.out
    run([COUNTS, "--root", root])
    assert run([COUNTS, "--check", "--root", root]).returncode == 0


def test_counts_hand_edited_readme_drifts(root):
    run([COUNTS, "--root", root])
    txt = (root / "README.md").read_text().replace("| Skills (`skills/`) | 1 |", "| Skills (`skills/`) | 99 |")
    (root / "README.md").write_text(txt)
    assert run([COUNTS, "--check", "--root", root]).returncode == 1


def test_counts_requires_markers(root):
    (root / "README.md").write_text("# no markers\n")
    p = run([COUNTS, "--check", "--root", root])
    assert p.returncode == 1 and "markers" in p.out


def test_counts_preserves_text_outside_markers(root):
    (root / "README.md").write_text("before\n<!-- counts:start -->\nold\n<!-- counts:end -->\nafter\n")
    run([COUNTS, "--root", root])
    t = (root / "README.md").read_text()
    assert t.startswith("before\n") and t.endswith("after\n") and "old" not in t


# ---- vendored ----
def test_vendored_real_repo():
    p = run([VENDORED])
    assert p.returncode == 0, p.out


def test_vendored_license_file_passes(tmp_path):
    write(tmp_path / "harness/skills/a/LICENSE", "MIT")
    assert run([VENDORED, "--root", tmp_path]).returncode == 0


def test_vendored_missing_license_fails(tmp_path):
    write(tmp_path / "harness/skills/a/SKILL.md", "x")
    p = run([VENDORED, "--root", tmp_path])
    assert p.returncode == 1 and "harness/skills/a" in p.out


def test_vendored_notice_entry_passes(tmp_path):
    write(tmp_path / "harness/skills/a/SKILL.md", "x")
    write(tmp_path / "THIRD_PARTY_NOTICES.md", "| `harness/skills/a/` | upstream | CC BY-SA 4.0 |\n")
    assert run([VENDORED, "--root", tmp_path]).returncode == 0


def test_validate_all_real_repo_text_and_json():
    p = run([script("validate/all.sh")])
    assert p.returncode == 0, p.out
    for layer in ("schemas", "skills-lint", "links", "counts", "vendored", "shell"):
        assert f"{layer}" in p.out
    j = run([script("validate/all.sh"), "--json"])
    data = json.loads(j.stdout)
    assert data["ok"] is True and {x["layer"] for x in data["layers"]} >= {"schemas", "counts"}


def test_validate_all_fails_on_broken_root(root):
    write(root / "a.md", "[x](gone.md)\n")
    run([COUNTS, "--root", root])
    p = run([script("validate/all.sh"), "--root", root])
    assert p.returncode == 1 and "links" in p.out and "FAIL" in p.out
    data = json.loads(run([script("validate/all.sh"), "--root", root, "--json"]).stdout)
    assert data["ok"] is False
    assert {x["layer"]: x["status"] for x in data["layers"]}["links"] == "FAIL"
