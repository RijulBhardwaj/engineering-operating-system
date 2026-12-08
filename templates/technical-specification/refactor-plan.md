# Refactor plan: <name>

A refactor changes structure and keeps behaviour. Tests are the fixed point: this plan may not list a test edit. If a test must change, the work is not a refactor; stop and use the build loop with a new task.

## Goal and non-goals

- Goal: <the structural change, in one sentence>
- Non-goals: <behaviour changes, new features, test changes>

## Scope

| Step | Files moved or edited | Kind (rename, move, extract, inline, rewrite) | Commit message |
|---|---|---|---|
| 1 | <path> | <kind> | <message> |

Rule: a rename or move is its own commit with no content edit. An edit is a separate commit. `scripts/gate/refactor-check.sh` fails a commit that does both.

## Characterisation tests

List the existing tests that pin current behaviour for each step. If coverage of the touched code is missing, add the characterisation tests in a separate task before the refactor starts, and run them green against the unchanged code.

| Step | Pinning tests | Status before |
|---|---|---|
| 1 | <test ids> | <green> |

## Verification per step

- `bash scripts/gate/run.sh . --report docs/eos/gate-report.json --base <base>` exits 0 after every step.
- `bash scripts/gate/refactor-check.sh --base <base>` exits 0.
- `bash scripts/gate/guard-tests.sh --base <base>` exits 0.

## Rollback

<How to revert each step: one revert per commit.>
