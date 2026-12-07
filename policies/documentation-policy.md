# Documentation Policy

## Rules

1. Docs describe the actual implementation. Never describe a planned feature as if it exists.
2. Update README, `CLAUDE.md` and other affected docs in the same change as the behaviour they describe, not in a follow-up.
   Why: follow-ups rarely land and stale docs mislead.
3. Every project has a `SETUP_AND_RUN.md` with the exact commands that were run to set up, run, test, deploy and verify it. No generic placeholders.
4. Significant architecture decisions get an ADR. Specs are version controlled and change before the code does.
5. Comments explain why, not what. Delete comments that restate the code or have gone stale.
6. Document config, environment variables (names only, never values) and rollback steps.
7. Link, do not copy: one source of truth per fact.
8. Docs contain no secrets and no real personal data (see `data-handling.md`).
9. Checkpoints and retros are filed under `docs/eos/` so later sessions need not re-derive them.

## Checked by

- Link validity: `scripts/validate/links.py`.
- Stage 10 gate: `SETUP_AND_RUN.md` present (see `definition-of-done.md`).
- Accuracy and same-change updates: manual review.
