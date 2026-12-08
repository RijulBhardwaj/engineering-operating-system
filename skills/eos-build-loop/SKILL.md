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
| `docs/eos/tasks.md` | task graph: ID, traces to `REQ-n`, owner persona, files touched, dependencies, acceptance criteria |
| `docs/eos/build-log.md` | per iteration: task, command, exit code, failure digest, what changed |
| `docs/eos/gate-report.json` | gate output written by `scripts/gate/run.sh --report`; `"overall"` is `passed` or `failed` |

## Procedure

1. Preconditions. Require `docs/eos/design.md`, goldfish verdict `APPROVED`, and an `Accepted` ADR in `docs/eos/adr/`. If one is missing, name it and stop (send to `/engineering-os:eos-spec` or `/engineering-os:eos-adr`). Only a typo, one-line fix or mechanical rename skips this.
2. Stage 5, decompose. Write `docs/eos/tasks.md`. Two tasks may not own the same file; if they would, re-decompose or return to the ADR. Mark which tasks are independent. Task identity is the `REQ-n` it traces to, not the task node.
3. Stage 6, implement. Each task runs test-first (`/engineering-os:eos-tdd`): a failing test naming its `REQ-n`, then the code. For `team: multi-agent`, dispatch independent tasks in ONE message as parallel `Agent` calls, each given its task row, the design path and its persona file from `${CLAUDE_PLUGIN_ROOT}/.claude/agents/` (for example `backend-engineer.md`). For `solo-agent`, run tasks in sequence. Dispatched agents never spawn agents. Dependent tasks run after their dependencies. Tag AI-generated commits so reviewers focus on them.
4. Stage 7, run the gate through the loop, never by hand-rolling retries. Each invocation is ONE iteration; the loop keeps its state between calls in `docs/eos/audit/`:
   `bash "${CLAUDE_PLUGIN_ROOT}/scripts/loops/build-fix-loop.sh" --cmd 'bash "${CLAUDE_PLUGIN_ROOT}/scripts/gate/run.sh" . --report docs/eos/gate-report.json' --max 5 --audit-dir docs/eos/audit`
   Add `--reset` on the first call of a new task. Run `--help` on both scripts if a flag is unclear. The default cap is 5; a user may lower it, never raise it silently. The failure digest is a line `EOS_FAILURE_DIGEST {json}` followed by the failing output tail.
5. On exit 1 (gate failed, loop may continue): read the digest, fix the CODE, then call the loop again. Do not edit anything under `docs/eos/` between iterations (that would look like progress); write the `docs/eos/build-log.md` entries when the loop ends, one row per iteration taken from the digests.
6. Act on the loop's exit code:

| Exit | Meaning | Action |
|---|---|---|
| 0 | gate passed | write `build-log.md` now (until it exists, `eos-status` shows stage 7 passed but stage 6 still open), then proceed to `/engineering-os:eos-review` |
| 1 | gate failed, cap not reached | fix the code and call the loop again |
| 10 | iteration cap reached | stop, report digest and what was tried, ask the user |
| 11 | same failure fingerprint twice | circuit breaker: switch to a materially different approach, or escalate. Do not retry identically |
| 12 | no working-tree change since the last failed iteration | stop, you are not making progress; report |
| 2 | bad usage | fix the command, it did not run the gate |

7. Before calling the build done, run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/validate/trace.py" --root .`: every `REQ-n` must reach a task and a test. Exit 11 from the loop means debug before retrying: `/engineering-os:eos-debug`.
8. A third failure on the same requirement means stop correcting in place: choose a different approach or return to the design. If the plan itself is wrong, go to `/engineering-os:eos-spec` for a new design and a new goldfish.

## Hard rules

- NEVER skip, delete, `xfail`, `.skip`, comment out, or weaken a test, assertion, lint rule or secret scan to get green. If a test is genuinely wrong, say so, explain, and get user approval before changing it.
- Never loosen the gate configuration.
- Never open a PR while the gate is failing.
- You may run the tools and report their output; you do not issue the review verdict. That is `/engineering-os:eos-review`, a separate dispatch.
- Report evidence (exit code, counts), not assurance.

## Stop conditions

Exit 10, 11 or 12; a missing precondition; a needed change outside the task's file ownership; a secret found in the diff (stop and report, do not commit).

## Agents and policies

- Dispatch (plugin agents, as `engineering-os:<name>`): task-planner (stage 5), implementer or a stack specialist (backend-engineer, frontend-engineer, data-engineer, ai-ml-engineer) per task, test-engineer, test-runner (cheap gate runs and log summaries). Only this main session dispatches; agents never spawn agents.
- Policies that apply, in `${CLAUDE_PLUGIN_ROOT}/policies/`: `delivery-loops` (build/fix cap 5), `testing-policy`, `ai-code-tagging`, `model-routing`.
