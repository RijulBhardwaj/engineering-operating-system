---
name: eos-verify
description: Verification before claiming completion. Use before saying "done", "fixed", "works", "tests pass", "ready", before a commit or PR, or when the user asks "did you actually check?" or "prove it". Runs the real checks now and reports evidence, never assurance.
argument-hint: "[claim to verify]"
allowed-tools: Read Glob Grep Bash
---

# EOS verify: evidence before claims

A claim of success needs fresh evidence from this turn. Idea credit: the verification-before-completion skill in obra/superpowers (MIT); wording here is our own. The plugin's Stop hook enforces part of this for EOS projects (missing, failing or stale gate report); this skill covers every other claim.

## Procedure

1. Write the claim down exactly, for example "REQ-3 is implemented and tested".
2. Name the command that would prove it false. Examples: the failing test now passing, `bash "${CLAUDE_PLUGIN_ROOT}/scripts/gate/run.sh" . --report docs/eos/gate-report.json`, `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/validate/trace_tests.py" --root .`, a real CLI or HTTP call, a browser walkthrough for UI.
3. Run it now. Not from memory, not from an earlier turn if any file changed since.
4. Read the whole output. Count passes, failures, skips.
5. Report: claim, command, exit code, counts, and the relevant output lines. Then state the claim at the strength the evidence supports.

## Wording rules

- Skipped is not passed. Not run is not passed. "Should work" is not evidence.
- If a check could not run (no credentials, no network, tool missing), say "Unverified", the reason, and the command the user can run.
- A subagent's "done" is a claim too: check its diff or rerun its test before repeating it.

## Agents and policies

- Dispatch (plugin agents, as `engineering-os:<name>`): test-runner (re-runs the check), audit-evidence (collects the proof). Only this main session dispatches; agents never spawn agents.
- Policies that apply, in `${CLAUDE_PLUGIN_ROOT}/policies/`: `definition-of-done`.
