import json

from conftest import REPO, run, script, write

L = script("validate/policies_lint.py")
A = "# P\n\n## Scope\nx\n\n## Rules\n\n- **{p}-R1** do it.\n"
B = "# P\n\n## Scope\nx\n\n## Rules\n\n| ID | Rule | Enforcement | Basis | Waiver |\n|---|---|---|---|---|\n| {p}-R1 | do it | manual (owner: x) | proposal | no |\n"


def test_real_repo_passes():
    p = run([L, "--root", REPO])
    assert p.returncode == 0, p.out


def test_both_layouts_pass(tmp_path):
    write(tmp_path / "policies" / "a.md", A.format(p="AA"))
    write(tmp_path / "policies" / "b.md", B.format(p="BB"))
    assert run([L, "--root", tmp_path]).returncode == 0


def test_missing_ids_fails(tmp_path):
    write(tmp_path / "policies" / "a.md", "# P\n\n## Scope\nx\n\n## Rules\n\nBe good.\n")
    p = run([L, "--root", tmp_path])
    assert p.returncode == 1 and "POL-NO-IDS" in p.out


def test_missing_sections_and_no_policies(tmp_path):
    write(tmp_path / "policies" / "a.md", "# P\n\n- **AA-R1** x\n")
    assert "POL-SECTION" in run([L, "--root", tmp_path]).out
    assert run([L, "--root", tmp_path / "empty"]).returncode == 1


def test_duplicate_id_across_files(tmp_path):
    write(tmp_path / "policies" / "a.md", A.format(p="AA"))
    write(tmp_path / "policies" / "b.md", A.format(p="AA"))
    p = run([L, "--root", tmp_path])
    assert p.returncode == 1 and "POL-DUP-ID" in p.out


def test_gate_step_citing_unknown_id(tmp_path):
    write(tmp_path / "policies" / "a.md", A.format(p="AA"))
    write(tmp_path / "scripts" / "gate" / "s.sh", "# enforces AA-R1\n")
    assert run([L, "--root", tmp_path]).returncode == 0
    write(tmp_path / "scripts" / "gate" / "s.sh", "# enforces AA-R7\n")
    p = run([L, "--root", tmp_path, "--json"])
    assert p.returncode == 1
    assert json.loads(p.stdout)["findings"][0]["id"] == "POL-UNKNOWN-ID"
