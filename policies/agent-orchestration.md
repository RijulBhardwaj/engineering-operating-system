# Agent Orchestration Policy

## Rules

1. One orchestrating session decomposes the work, dispatches agents and verifies results. Agents never spawn agents.
   Why: nested delegation hides cost, scope and failures from the one session accountable for them.
2. Use the minimum agent set the task needs. A one-line fix needs no specialists.
3. Run agents in parallel only when tasks are independent: disjoint files and no data dependency. Serialise anything that shares files. Two agents never write the same file at once.
4. Independent streams (frontend, backend, infra) get an interface contract first; the orchestrator dispatches every leaf agent itself.
5. Agents return evidence (command output, diff, test result), not assurance such as "looks done".
6. No agent approves its own work. Review is a separate pass by a different agent.
7. Plan review (goldfish) and code review use a fresh reviewer with no memory of the authoring session, and a new one each round.
8. A failed result goes back to the stage that owns the defect with the failure evidence attached (see `delivery-loops.md`).
9. The orchestrator runs the mechanical gate on the combined result before declaring done; per-task checks miss integration issues.
10. Agent specs state goal, paths, constraints, done criteria and report format with a line cap.
11. Agent tool scope follows `agent-permissions.md`; model choice follows `model-routing.md`.

## Checked by

- Rule 1: agent definitions omit the Agent tool (`agent-permissions.md`); `scripts/validate/agents_lint.py`.
- Rule 7: `scripts/goldfish/fresh-review.sh` and `scripts/loops/round-counter.sh`.
- Rule 9: `scripts/gate/run.sh` and `scripts/hooks/stop_gate.py`.
- Rules 2 to 6, 8: manual review at stage 8.
