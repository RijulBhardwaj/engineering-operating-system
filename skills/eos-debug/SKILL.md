---
name: eos-debug
description: Systematic debugging, root cause before any fix. Use when the user says "debug", "why is this failing", "this test is flaky", "it broke", "find the root cause", pastes a stack trace, or when the build loop hits the same failure twice. Reproduce, isolate, hypothesise, test the hypothesis, then fix with a regression test.
argument-hint: "[error message or failing test]"
allowed-tools: Read Write Edit Glob Grep Bash
---

# EOS debug: root cause first

Used whenever a failure's cause is not obvious, and always after `build-fix-loop.sh` exits 11 (same failure twice). Idea credit: the systematic-debugging skill in obra/superpowers (MIT); wording here is our own.

## Four phases (do not skip ahead)

1. **Reproduce.** Find the smallest command that shows the failure every time. Record it and its output. Flaky? Run it 10 times and record the pass rate; flakiness is a finding, not noise.
2. **Isolate.** Narrow the cause: read the full error and stack, check what changed (`git log -p`, `git diff`), bisect inputs or commits (`git bisect run <cmd>` when history is the suspect). Compare with a working case.
3. **Hypothesise and test.** Write ONE hypothesis: "X fails because Y." Design a check that would prove it wrong. Run it. If wrong, write the next hypothesis. Never change code to "see if it helps".
4. **Fix.** Write a failing test that captures the root cause (see `/engineering-os:eos-tdd`), make the smallest fix, run the full suite.

## Record

Append to `docs/eos/build-log.md`: symptom, reproduction command, root cause, evidence, fix, regression test name. For a production incident, also `/engineering-os:eos-ship` postmortem.

## Stop conditions

- Three failed hypotheses on the same symptom: stop and question the design or the environment; report what was ruled out to the user.
- The root cause is in the plan, not the code: go back to `/engineering-os:eos-spec`.
- Never silence the symptom (catch-all `except`, retry loop, skipped test) and call it fixed.

## Agents and policies

- Dispatch (plugin agents, as `engineering-os:<name>`): debugger (root cause), test-runner (reproduction runs). Only this main session dispatches; agents never spawn agents.
- Policies that apply, in `${CLAUDE_PLUGIN_ROOT}/policies/`: `delivery-loops`, `testing-policy`.
