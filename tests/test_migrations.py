import sys

import pathlib

from conftest import run, script, write

sys.path.insert(0, str(pathlib.Path(__file__).parent / "fixtures" / "ops"))
from gitkit import commit, git, tag  # noqa: E402


def lint(root, *extra):
    return run([sys.executable, script("validate/migrations.py"), "--root", root, "--today", "2026-06-01", *extra])


EXPAND = "-- phase: expand\n-- rollback: drop the column\n-- contract-by: 2026-09-01\nALTER TABLE t ADD COLUMN b text;\n"
CONTRACT = "-- phase: contract\n-- expands: 001_expand.sql\n-- rollback: re-add column\nALTER TABLE t DROP COLUMN a;\n"


def test_expand_contract_ok(tmp_path):
    write(tmp_path / "migrations" / "001_expand.sql", EXPAND)
    write(tmp_path / "migrations" / "002_contract.sql", CONTRACT)
    assert lint(tmp_path).returncode == 0


def test_drop_column_without_expand_phase(tmp_path):
    write(tmp_path / "migrations" / "001.sql", "-- rollback: n\nALTER TABLE t DROP COLUMN a;\n")
    p = lint(tmp_path)
    assert p.returncode == 1 and "MIG-R2" in p.out


def test_rename_in_expand_and_combined_contract(tmp_path):
    write(tmp_path / "migrations" / "001_expand.sql", EXPAND + "ALTER TABLE t RENAME COLUMN a TO c;\n")
    write(tmp_path / "migrations" / "002_contract.sql", CONTRACT + "ALTER TABLE t ADD COLUMN z int;\n")
    p = lint(tmp_path)
    assert p.returncode == 1 and "in a expand phase" in p.out and "contract file also contains expand" in p.out


def test_contract_without_expand_ref_and_missing_rollback(tmp_path):
    write(tmp_path / "migrations" / "002.sql", "-- phase: contract\nDROP TABLE x;\n")
    p = lint(tmp_path)
    assert "must name an existing expand" in p.out and "rollback" in p.out


def test_overdue_contract_and_backfill_verify(tmp_path):
    write(tmp_path / "migrations" / "001_expand.sql", EXPAND.replace("2026-09-01", "2026-05-01"))
    write(tmp_path / "migrations" / "002_mig.sql", "-- phase: migrate\n-- rollback: n\nUPDATE t SET b = a;\n")
    p = lint(tmp_path)
    assert "has passed" in p.out and "MIG-R4" in p.out


def test_applied_migration_edited_per_git_history(tmp_path):
    git(tmp_path, "init", "-q")
    f = tmp_path / "migrations" / "001_expand.sql"
    commit(tmp_path, "add", {"migrations/001_expand.sql": EXPAND})
    assert lint(tmp_path).returncode == 0
    commit(tmp_path, "edit", {"migrations/001_expand.sql": EXPAND + "-- tweak\n"})
    p = lint(tmp_path)
    assert p.returncode == 1 and "MIG-R5" in p.out


def test_applied_ref_and_dirty_tree(tmp_path):
    git(tmp_path, "init", "-q")
    commit(tmp_path, "add", {"migrations/001_expand.sql": EXPAND})
    tag(tmp_path, "v1.0.0", "2026-01-01T00:00:00+00:00")
    write(tmp_path / "migrations" / "001_expand.sql", EXPAND + "-- x\n")
    assert lint(tmp_path, "--applied-ref", "v1.0.0").returncode == 1
    assert lint(tmp_path).returncode == 1  # uncommitted edit of a tracked file
    (tmp_path / "migrations" / "001_expand.sql").unlink()
    assert "removed" in lint(tmp_path, "--applied-ref", "v1.0.0").out
