# Commit Policy

## Rules

1. Conventional Commits: `type(scope): summary`. Types: feat, fix, docs, test, refactor, perf, build, ci, chore, security.
2. Atomic: one logical change per commit. A commit builds and passes tests on its own.
   Why: atomic commits can be reviewed, reverted and bisected.
3. Summary in the imperative, under 72 characters. The body says why, not what.
4. No "wip", "fix stuff" or "update" messages. No commits made only to show activity.
5. Reference the requirement (REQ-n), ADR or issue the change traces to when one exists.
6. Never commit secrets, generated files, build output or local config. Review the diff for them first.
7. Never use `--no-verify`, and never bypass a failing hook or check.
8. Commits by an AI agent carry the attribution trailer (see `ai-code-tagging.md`).
9. Branches: `feature/`, `fix/`, `infra/`, `docs/`, `security/`, `chore/`, `hotfix/` plus a name. No direct commits to main (see `branch-protection.md`).
10. Before `git checkout -b` with a name used before, check that no stale remote branch of that name exists.

## Checked by

- `scripts/hooks/guard_bash.py`: denies `--no-verify` and force-push; asks before push to main.
- Secret scan in `scripts/gate/run.sh`.
- Message format and atomicity: manual review.
