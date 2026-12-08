# Testing and QA gate (stage 7)

Plugin skills: `/engineering-os:eos-build-loop` (runs the gate in a loop) and `/engineering-os:eos-validate` (runs this repo's or a project's validation layers). Scripts: `scripts/gate/run.sh`, `scripts/validate/all.sh`. Rule source: `.claude/rules/ai-code-qa-gate.md`, `.claude/rules/testing.md`, `policies/testing-policy.md`.

| | |
|---|---|
| Inputs | Diffs from stage 6. |
| Steps | Lint, unit and integration tests, secret scan; then mutation testing and a live walkthrough where the project warrants it. The tool's output is the verdict, not the agent's opinion. |
| Outputs | `gate-report.json` and tool output attached to the task. |
| Loop edges | Gate fails: back to stage 6, same task, evidence attached. Never loosen the gate or skip tests to get green. |
| Exit criteria | Gate exit code 0, then stage 8. No PR before this passes. |
| Limits | The scripted gate covers lint, tests and a basic secret scan for Python, Node and shell. Mutation testing and the live UI walkthrough are procedures in the rule file, not automated here. |

Factory stage detail (entry, exit commands, caps, escalation): [factory-stages](../factory-stages/README.md#stage-7-qa-gate). Index: [workflows](../README.md).
