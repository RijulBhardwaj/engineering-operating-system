# Code review (stage 8, review council)

Plugin skill: `/engineering-os:eos-review`. Pipeline position: stage 8 in [`../end-to-end-development/README.md`](../end-to-end-development/README.md) (the "Review Council" section there is the detailed spec). Personas: `.claude/agents/code-reviewer.md`, `security-engineer.md`, `quality-gatekeeper.md`.

| | |
|---|---|
| Inputs | The diff plus stage 7 tool output (lint, tests, scans). |
| Steps | 1. Detect scope (languages, domains). 2. Run separate reviewers per concern (correctness, security, maintainability, ADR compliance), read-only, never the author. 3. Send each CONFIRMED-severity finding to a fresh adversarial verifier that can confirm or downgrade it. 4. Gatekeeper checks lifecycle evidence. 5. Write a findings table and a residual-risk statement. |
| Outputs | Findings table (severity, CONFIRMED or PLAUSIBLE, file, fix) and a ship / ship-with-conditions / do-not-ship verdict, written to the project's `docs/eos/`. |
| Loop edges | Logic or security bug: back to stage 6 (build). ADR violation: back to stage 4 (supersede the ADR or conform). No inline fixes by the reviewer. |
| Exit criteria | No open CONFIRMED CRITICAL/HIGH finding; PLAUSIBLE findings listed and dispositioned. |
| Limits | All reviewers share a model family, so a common blind spot can pass all of them. Not a substitute for human sign-off on irreversible changes. |

Extra dispatch prompts for each pass live in `.claude/rules/release-review-passes.md`.

Factory stage detail (entry, exit commands, caps, escalation): [factory-stages](../factory-stages/README.md#stage-8-review). Index: [workflows](../README.md).
