---
name: eos-tdd
description: Test-first implementation, red then green then refactor, for one task or bug fix. Use when the user says "TDD", "write the test first", "test-driven", "add a regression test", or when eos-build-loop starts a task that has acceptance criteria. Every new behaviour starts with a failing test that traces to a REQ id.
argument-hint: "[task id or REQ id]"
allowed-tools: Read Write Edit Glob Grep Bash
---

# EOS TDD: red, green, refactor

Discipline used inside stage 6 (`/engineering-os:eos-build-loop`). Idea credit: the test-driven-development skill in obra/superpowers (MIT); wording here is our own.

## Procedure, per behaviour

1. **Pick one behaviour.** Take one acceptance criterion from `docs/eos/tasks.md` (an EARS line such as `WHEN <trigger> THE SYSTEM SHALL <response>`). Note its `REQ-n`.
2. **Red.** Write one test for that behaviour only. Put the `REQ-n` in the test name or a comment, so `scripts/validate/trace_tests.py` can see it. Run just that test. It must FAIL, and fail for the expected reason (assertion, not import error or typo). Paste the failing output into your notes. A test that passes before the code exists proves nothing: fix the test.
3. **Green.** Write the least code that makes it pass. Run the test, then the whole suite. Nothing else may break.
4. **Refactor.** Clean names and duplication with the suite green. Run the suite again.
5. Repeat for the next behaviour. Then hand back to the build loop's QA gate.

## Bug fixes

Reproduce first: a failing test that shows the bug (see `/engineering-os:eos-debug`), then the fix, then the test passes. The test stays as a regression guard.

## Never

- Write production code for a behaviour that has no failing test yet.
- Weaken, skip, mark `xfail`, or delete a test to get green. If a test is wrong, say why and change it in its own step.
- Claim a test "would fail" without running it. Show the output.

## Exceptions (say which one applies)

Generated code, pure configuration, throwaway spikes (deleted before merge), and UI layout tweaks checked by the live walkthrough instead.

## Agents and policies

- Dispatch (plugin agents, as `engineering-os:<name>`): test-engineer (writes the failing test), implementer (makes it pass). Only this main session dispatches; agents never spawn agents.
- Policies that apply, in `${CLAUDE_PLUGIN_ROOT}/policies/`: `testing-policy`.
