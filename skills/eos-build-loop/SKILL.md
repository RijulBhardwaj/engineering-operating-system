---
name: eos-build-loop
description: Decompose the approved design into tasks, implement them, and iterate against the QA gate with a capped fix loop. Use when the user says "build it", "implement the plan", "start coding", "fix the failing tests", "run the QA gate", "make the tests pass", or when an Accepted ADR exists and no passing gate report does. Stages 5, 6 and 7. Never skips or disables tests.
argument-hint: "[gate command, default autodetected]"
allowed-tools: Read Write Edit Glob Grep Bash Agent
---

# EOS build loop: stages 5 to 7

## Artifacts you must write

| File | Content |
|---|---|
| `docs/eos/features.json` | task list (`schemas/features.schema.json`): id, reqs, files, acceptance_cmd, depends_on, max_iterations, passes; frozen after the lint passes except `passes` |
| `docs/eos/tasks.md` | human view of the same graph: owner persona, independent tasks, acceptance criteria |
| `docs/eos/progress.md` | from `${CLAUDE_PLUGIN_ROOT}/templates/technical-specification/progress-template.md`; one row per session or task, open escalations |
| `docs/eos/build-log.md` | per iteration: task, command, exit code, failure digest, what changed |
| `docs/eos/gate-report.json` | written by `scripts/gate/run.sh --report`; `"overall"` is `passed` or `failed` |

## Procedure

1. Preconditions. Require `docs/eos/design.md`, goldfish verdict `APPROVED` (check with `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/gate/verdict.py" check --artifact docs/eos/design.md --require goldfish`) and an `Accepted` ADR. If one is missing, name it and stop (send to `/engineering-os:eos-spec` or `/engineering-os:eos-adr`). Only a typo, one-line fix or mechanical rename skips this.
2. Stage 5, decompose. Write `docs/eos/features.json` and `docs/eos/tasks.md`. Two parallel tasks may not own the same file; a task traces to a `REQ-n` or `NFR-n`. Lint it: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/validate/tasks_lint.py" --features docs/eos/features.json --prd docs/eos/PRD.md`. Once the lint passes, commit the file; later runs pass `--frozen-from <that commit>` and only `passes` may change. Exit 0 is required to leave the stage; 1 means fix the file.
3. Setup. Write `init.sh` at the project root (install, build, fast gate) and start `docs/eos/progress.md`. A fresh session reads `progress.md` and `features.json`, runs `init.sh`, then picks the next task whose `depends_on` all have `passes: true`.
4. Stage 6, implement. For `team: multi-agent`, give each independent task its own git worktree (`git worktree add ../wt-<task-id> -b task/<task-id>`) and dispatch them in ONE message as parallel `Agent` calls, each given its task row, the design path and its persona file from `${CLAUDE_PLUGIN_ROOT}/.claude/agents/` (for example `backend-engineer.md`). For `solo-agent`, run tasks in sequence. Spawn depth is one: dispatched agents never spawn agents, only this session dispatches. Dependent tasks run after their dependencies merge. Tag AI-generated commits so reviewers focus on them.
5. Test-first. Tests for the task come before the code; use `/engineering-os:eos-test-design` for what to write. Run the task's `acceptance_cmd` red first, then green. The red-green gate step (`40-red-green`) checks this against the base.
6. Stage 7, run the gate through the loop, never by hand-rolled retries. Each invocation is ONE iteration; state persists between calls in `docs/eos/audit/`:
   `bash "${CLAUDE_PLUGIN_ROOT}/scripts/loops/build-fix-loop.sh" --cmd 'bash "${CLAUDE_PLUGIN_ROOT}/scripts/gate/run.sh" . --report docs/eos/gate-report.json --base <base>' --max <loop_max_iterations> --max-seconds <loop_max_seconds> --max-cost <max_cost_usd> --run-id "$EOS_RUN_ID" --audit-dir docs/eos/audit`
   Take the three caps from `policies/factory-thresholds.yaml` (`loop_max_iterations` 5, `loop_max_seconds` 1800, `max_cost_usd` 5), or from `thresholds:` in `docs/eos/project.yaml` when the project overrides them. The cost cap counts only audit events that carry `cost_usd` (today `scripts/goldfish/fresh-review.sh` records one); when none does, the loop warns that the cap is inactive. Add `--reset` on the first call of a new task. The cap is the task's `max_iterations` (default 5); a user may lower it, never raise it silently. With `--run-id`, exits 10 to 15 open an escalation by themselves. The failure digest is a line `EOS_FAILURE_DIGEST {json}` followed by the failing output tail.
7. After each iteration and before the next, run the mechanical guard: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/gate/guard-tests.sh" --base <base> --features docs/eos/features.json --task <task-id>`. Exit 1 means a test was deleted, skipped, xfailed or weakened, a suppression grew, a linter config changed, or a file outside the task was touched: revert that change and fix the code instead. Exit 3 (no base ref) is not a pass; fix the base. When a task adds dependencies run `bash "${CLAUDE_PLUGIN_ROOT}/scripts/gate/deps-check.sh" --base <base>` too.
8. On exit 1 from the loop (gate failed, may continue): read the digest, fix the CODE, call the loop again. Do not edit `docs/eos/` between iterations (that would look like progress); write the `build-log.md` rows when the loop ends. When the task passes, set its `passes` to true.
9. Act on the loop's exit code:

| Exit | Meaning | Action |
|---|---|---|
| 0 | gate passed | run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/validate/trace_tests.py" --root .` (every `REQ-n` reaches a task and a test file); write `build-log.md` now (until it exists, `eos-status` shows stage 7 passed but stage 6 still open), mark `passes`, proceed to `/engineering-os:eos-review` |
| 1 | gate failed, cap not reached | fix the code and call the loop again |
| 10 | iteration cap | escalate (below), stop |
| 11 | same failure fingerprint twice | one materially different approach is allowed once; a second 11 on the task is `repeat_failure`: escalate |
| 12 | no working-tree change | escalate `no_progress`, stop |
| 13 | wall-clock cap | escalate `wall_clock`, stop |
| 14 | cost cap | escalate `cost`, stop |
| 15 | oscillation (a fingerprint seen before) | escalate `oscillation`, stop |
| 2 | bad usage | fix the command; the gate did not run |

## Escalation

Never keep looping past a cap. Without `--run-id`, or when the loop did not open it, run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/factory/escalate.py" --stage 7 --reason loop_cap --detail "<task id, last digest, what was tried>"` (reasons: loop_cap, repeat_failure, no_progress, wall_clock, cost, oscillation, review_rounds, manual). Then stop and report to the user. Only a human approval resolves it (`escalate.py resolve --id ESC-n`); `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/factory/run.py" status` shows open escalations, and `advance` refuses while one is open. In a factory run, record each iteration with `run.py caps --add-iteration` and move on with `run.py advance`.

## Hard rules

- NEVER skip, delete, `xfail`, `.skip`, comment out, or weaken a test, assertion, lint rule, mutation threshold or secret scan to get green. `guard-tests.sh` detects this mechanically and the gate runs it as the `guard` layer; do not look for a way around it. If a test is genuinely wrong, say so, explain, and get user approval first (a task with `touches_tests: true` is the recorded form of that approval).
- Never loosen the gate configuration.
- Never open a PR while the gate is failing.
- You may run the tools and report their output; you do not issue the review verdict. That is `/engineering-os:eos-review`, a separate dispatch.
- Report evidence (exit code, counts), not assurance.

## Stop conditions

Exit 10 to 15; a missing precondition; a needed change outside the task's `files[]`; a secret found in the diff (stop and report, do not commit).

## Agents and policies

- Dispatch (plugin agents, as `engineering-os:<name>`): task-planner (stage 5), implementer or a stack specialist (backend-engineer, frontend-engineer, data-engineer, ai-ml-engineer) per task, test-engineer, debugger on a failure whose cause is not obvious (`/engineering-os:eos-debug`), test-runner to run and summarise. Test-first per task: `/engineering-os:eos-test-design` decides what to test, `/engineering-os:eos-tdd` runs the red-green cycle. Only this main session dispatches.
- Policies that apply, in `${CLAUDE_PLUGIN_ROOT}/policies/`: `delivery-loops` (build/fix cap 5), `testing-policy`, `flaky-test-policy`, `ai-code-tagging`, `model-routing`.
