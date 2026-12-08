# Progress: <project>

Append-only handoff file for the build stage. One entry per session or per task; a fresh session reads this file and `docs/eos/features.json` first, then runs `init.sh` (below) before touching code. Only `passes` in `features.json` changes during the build; everything else there is frozen after `tasks_lint.py` passes.

## init.sh

A script at the project root that brings a clean checkout to a runnable state and ends by running the fast gate. Keep it idempotent and offline-safe. Record its path and what it does:

- Path: `init.sh`
- Steps: <install dependencies, build, start fixtures>
- Last run: <date, exit code>

## Log

| When | Task ID | Worktree or branch | Action | Gate exit | Next step |
|---|---|---|---|---|---|
| <date> | <T-1> | <path or branch> | <what changed> | <0/1/10..15> | <what the next session does> |

## Open escalations

List any `ESC-n` from `docs/eos/escalations.jsonl` that is open, with the stage and reason. Do not continue the stage while one is open.

## Notes for the next session

<Facts that are not in git: flaky behaviour seen, commands that need a specific order, decisions pending a human.>
