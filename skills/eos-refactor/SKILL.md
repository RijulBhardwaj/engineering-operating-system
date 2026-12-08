---
name: eos-refactor
description: Refactor safely, changing structure and not behaviour. Use when the user says "refactor this", "clean this up", "rename", "extract", "restructure", "split this module", or "move these files". Tests stay untouched, renames are separate commits, and the refactor-check and guard scripts must pass at every step.
argument-hint: "[scope]"
allowed-tools: Read Write Edit Glob Grep Bash
---

# EOS refactor

A refactor keeps behaviour and leaves tests alone. If behaviour or a test must change, this is not a refactor: use `/engineering-os:eos-build-loop` with a task whose `touches_tests` is true.

## Artifacts you must write

| File | Content |
|---|---|
| `docs/eos/refactor-plan.md` | from `${CLAUDE_PLUGIN_ROOT}/templates/technical-specification/refactor-plan.md`: goal, steps, pinning tests, rollback |

## Procedure

1. Establish the base: a clean tree and a green gate on unchanged code. `bash "${CLAUDE_PLUGIN_ROOT}/scripts/gate/run.sh" . --report docs/eos/gate-report.json --base <base>` must exit 0 before any change. If it does not, stop; fixing it is a build task.
2. Check the pinning tests. Where the code to be touched is not covered, add characterisation tests in a separate task first (see `/engineering-os:eos-test-design`), run them green on unchanged code, and commit them before the refactor starts.
3. Write `docs/eos/refactor-plan.md`. One small step per commit.
4. Execute step by step. A rename or move is its own commit with no content edit; the edit is the next commit. Do not touch files under test directories.
5. After every step run, in order: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/gate/refactor-check.sh" --base <base>` (fails on an edited test file, or a rename combined with an edit in one commit), `bash "${CLAUDE_PLUGIN_ROOT}/scripts/gate/guard-tests.sh" --base <base>` (fails on deleted, skipped or weakened tests and new suppressions), then the gate. All must exit 0; exit 3 means a base ref is missing and counts as not run, never as pass.
6. On a failure, revert the step (`git revert` or reset to the last green commit) and try a smaller step. Do not change a test to make a step pass. Run the gate through `bash "${CLAUDE_PLUGIN_ROOT}/scripts/loops/build-fix-loop.sh" --cmd 'bash "${CLAUDE_PLUGIN_ROOT}/scripts/gate/run.sh" . --report docs/eos/gate-report.json --base <base>' --max 5` so caps apply; exits 10 to 15 end the refactor.
7. Finish with `/engineering-os:eos-review`. Reviewers get the plan and the diff and check that no behaviour changed.

## Hard rules

- NEVER skip, delete, xfail, edit or weaken a test to get a refactor green. The mechanical guard and `refactor-check.sh` exist because this is the common failure; do not look for a way around them.
- No new features, no bug fixes and no dependency changes inside a refactor.
- Stop and report at a cap, a failing check you cannot explain, or a step that needs a test change. Escalate with `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/factory/escalate.py" --stage 6 --reason loop_cap --detail "<step and digest>"` and do not continue past it.
