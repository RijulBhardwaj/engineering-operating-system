# Migration plan: <title>

**Owner:** <owner>
**Target date:** <target_date>
**Contract-by:** <contract_by>

Policy: `policies/migration-safety.md`. The SQL below is linted by `python3 scripts/validate/migrations.py --root . --dir <migrations_dir>`.
Each phase is its own file; a destructive statement belongs only in the contract file.

## Summary and risk

<summary>

## Phases

| Phase | File | Deploy | Reversible by |
|---|---|---|---|
| expand | <expand_file> | before the application change | <expand_rollback> |
| migrate | <migrate_file> | after the expand deploy | <migrate_rollback> |
| contract | <contract_file> | after every reader and writer uses the new shape, by <contract_by> | forward fix only |

## Expand file

```sql
-- phase: expand
-- rollback: <expand_rollback>
-- contract-by: <contract_by>
ALTER TABLE <table> ADD COLUMN <new_column> <column_type>;
```

## Migrate file

```sql
-- phase: migrate
-- rollback: <migrate_rollback>
-- verify: <verify_query>
UPDATE <table> SET <new_column> = <backfill_expression> WHERE <new_column> IS NULL;
```

## Contract file

```sql
-- phase: contract
-- forward-fix: <contract_forward_fix>
-- expands: <expand_file>
ALTER TABLE <table> DROP COLUMN <old_column>;
```

## Verification and rollout

- Backfill verification: <verification_plan>
- Locking and duration estimate: <lock_estimate>
- Rollback if the migrate phase fails: <rollback_plan>
- Applied migrations are never edited; a correction is a new migration (MIG-R5).
