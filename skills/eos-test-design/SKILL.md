---
name: eos-test-design
description: Design the tests for a task before the code is written. Use when the user says "what tests do we need", "write the tests first", "test design", "property test", "contract test", "flaky test", "quarantine this test", or when a task in features.json has no failing test yet. Covers requirement-to-test trace, red-first, assertion strength, property and contract tests, and the flake register.
argument-hint: "[task id]"
allowed-tools: Read Write Edit Glob Grep Bash(bash *) Bash(python3 *)
---

# EOS test design

Rules come from `policies/testing-policy.md` (TEST-R1 to R7) and `policies/flaky-test-policy.md` (FLAKY-R1 to R6). Values such as the mutation threshold and flake runs are proposals in `policies/factory-thresholds.yaml`.

## Procedure

1. Read the task row in `docs/eos/features.json` and the `REQ-n` or `NFR-n` it traces to in `docs/eos/PRD.md`. Every requirement needs at least one test that names its ID in the test name or docstring (TEST-R1). Check the trace with `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/validate/trace.py" --prd docs/eos/PRD.md --design docs/eos/design.md --test-plan docs/eos/test-plan.md --tasks docs/eos/features.json`; fix gaps by adding tests, not by editing the trace.
2. Write the failing test first. Run the task's `acceptance_cmd`: it must fail on the base and pass after the change (TEST-R2, enforced by the `40-red-green` gate step).
3. Assert outcomes, not implementation. Ask of each test: would a constant return or an empty body pass it? If yes, strengthen it (TEST-R3). Include at least one boundary case and one failure or abuse case per requirement.
4. Property tests where an invariant exists (round trips, ordering, idempotence, no crash on arbitrary input). Use a deterministic CI profile: fixed seed, no example database, so a failure reproduces (FLAKY-R1).
5. Contract tests where a consumer and provider are declared: pin the schema or response shape on both sides, and run it before deploy (TEST-R7).
6. Mutation: the gate step `50-mutation` scores the diff against `mutation_threshold`. For each surviving mutant, add or strengthen a test; if the mutant is equivalent, write why in `docs/eos/validation.md`. Never lower the threshold.
7. Flakes. A new or changed test is rerun by the `41-flake` step. An intermittent failure is quarantined, not retried to green (FLAKY-R2): add a line to the flake register (`docs/eos/flake-register.md`, a proposed path) with test ID, owner, date, linked issue and expiry of 14 days (a proposed value). A persistently failing test is a real failure and is never registered (FLAKY-R5). An expired entry means fix, delete with a reason, or waive.
8. Run the guard: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/gate/guard-tests.sh" --base <base> --features docs/eos/features.json --task <task-id>`. Exit 0 required. Then the gate through `/engineering-os:eos-build-loop`.

## Hard rules

- Never delete, skip, xfail, comment out or weaken a test, assertion, coverage or mutation threshold to get green. `guard-tests.sh` detects deleted tests, added skips, dropped assertion counts and growth of suppressions mechanically; a skip needs a linked issue (TEST-R4). Editing an existing test is allowed only for a task with `touches_tests: true`.
- Coverage is reported, never the sole gate (TEST-R7).
- No test depends on the network, the clock or ordering unless it controls them.

## Stop conditions

A requirement that cannot be tested as written: return it to `/engineering-os:eos-init` for a revised PRD, do not write a vacuous test. The same test failing the flake step after a fix attempt: escalate with `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/factory/escalate.py" --stage 6 --reason repeat_failure --detail "<test id>"`.
