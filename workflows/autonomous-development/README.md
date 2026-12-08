# Autonomous development (stages 5-7, build loop)

Plugin skill: `/engineering-os:eos-build-loop`. Script: `scripts/loops/build-fix-loop.sh`. Pipeline position: stages 5 (task decomposition), 6 (implementation) and 7 (QA gate) in [`../end-to-end-development/README.md`](../end-to-end-development/README.md). Rule sources: `.claude/rules/agent-coordination.md`, the "Circuit breakers" section of the end-to-end README.

| | |
|---|---|
| Inputs | Accepted ADR and approved design doc. |
| Steps | 1. Split into tasks with owners, files and acceptance criteria; no two tasks write the same file. 2. Implement one task. 3. Run the gate through `build-fix-loop.sh`; on failure it prints a failure digest, you fix the code and run again. |
| Outputs | Task graph, diffs with evidence, audit events (jsonl, `docs/eos/audit/` when run by the skill) from the loop. |
| Loop caps | Default 5 iterations. Stops on a pass, the cap (exit 10), the same failure twice (exit 11) or no working-tree change between iterations (exit 12). After a stop, change approach or ask a human; do not rerun the same command. |
| Loop edges | Plan itself wrong: back to stage 2 with a new goldfish. Gate failure: stay in stage 6. |
| Exit criteria | Gate passes. Tests are never skipped, disabled or weakened to get there. |
| Limits | One orchestrating session; agents do not spawn agents (platform rule, see the end-to-end README). |

Factory stage detail (entry, exit commands, caps, escalation): [factory-stages](../factory-stages/README.md#stage-6-build). Index: [workflows](../README.md).
