# Migration safety policy

Policy ID prefix: `MIG`. Status: proposal. Version 1.

## Scope

Applies to database schema and data migrations, in any engine. Lock behaviour is engine specific and was not researched; each project records engine notes in its migration plan.

## Rules

- **MIG-R1** Schema changes follow expand, migrate, contract. Each phase is a separate release; no migration combines expand and contract.
- **MIG-R2** A destructive statement (`DROP`, `RENAME`, type narrowing, `NOT NULL` on existing data) is allowed only in a contract phase, after the old column or table has no remaining readers or writers.
- **MIG-R3** The previous application version must pass its tests against the new schema.
- **MIG-R4** A backfill is idempotent and has a verification query. The migration is run on production-shaped data before release, not only on a development database.
- **MIG-R5** An applied migration is never edited. A correction is a new migration.
- **MIG-R6** Each migration has a rollback or forward-fix note. Every open expand phase has a contract ticket with a date.
- **MIG-R7** A new schema respects `policies/data-retention.md` and the ADR that introduced it.
- **MIG-R8** An agent does not run a migration against a production database. Production runs follow `policies/progressive-delivery.md` and need a human approval record.

## Enforcement

| Rule | Mechanism | Path | Status |
|---|---|---|---|
| MIG-R1, R2, R5 | Migration lint (destructive statements, edit after applied by git history) | `scripts/validate/migrations.py` | planned (G-054) |
| MIG-R3, R4, R6 | Migration plan template | `templates/migration/migration-plan-template.md` | planned (G-054) |
| MIG-R7 | Data retention policy | `policies/data-retention.md` | existing |
| MIG-R8 | Approval check at ship | `scripts/gate/approvals-check.py` | planned (G-007) |
| MIG-R1..R6 | Data engineer persona | `.claude/agents/data-engineer.md` | existing |

## Rationale

Parallel change (expand, migrate, contract) keeps each phase independently releasable, and skipping the contract phase leaves a worse state than before (R-D, Database migrations, S16). Smaller self-contained releases make rollback cheaper (S14). Destructive single-step renames, development-only testing, forgotten contract phases and edits to applied migrations are the listed agent failure modes (R-D, Database migrations). Data and schema changes in one transaction raise lock concerns that the research did not cover.

## Waivers

Through `docs/eos/security/waivers.jsonl` (`schemas/waiver.schema.json`), citing the rule ID, with owner, approver and expiry of at most 90 days; checked by `scripts/gate/waiver-check.py`. MIG-R5 and MIG-R8 are not waivable.
