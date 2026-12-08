# Agent Orchestration Policy

Policy ID prefix: `ORCH`. Status: active. Version 2.

## Scope

Every multi-step task that dispatches agents. Agent tool scope follows `agent-permissions.md`; model choice follows `model-routing.md`.

## Rules

- **ORCH-R1** One orchestrating session decomposes the work, dispatches agents and verifies results. Agents never spawn agents; nested delegation hides cost, scope and failures from the one session accountable for them.
- **ORCH-R2** Use the minimum agent set the task needs. A one-line fix needs no specialists.
- **ORCH-R3** Run agents in parallel only when tasks are independent: disjoint files and no data dependency. Serialise anything that shares files. Two agents never write the same file at once.
- **ORCH-R4** Independent streams (frontend, backend, infra) get an interface contract first; the orchestrator dispatches every leaf agent itself.
- **ORCH-R5** Agents return evidence (command output, diff, test result), not assurance such as "looks done".
- **ORCH-R6** No agent approves its own work. Review is a separate pass by a different agent.
- **ORCH-R7** Plan review (goldfish) and code review use a fresh reviewer with no memory of the authoring session, and a new one each round (see `delivery-loops.md`, LOOP-R5).
- **ORCH-R8** A failed result goes back to the stage that owns the defect with the failure evidence attached (see `delivery-loops.md`, LOOP-R7).
- **ORCH-R9** The orchestrator runs the mechanical gate on the combined result before declaring done; per-task checks miss integration issues.
- **ORCH-R10** Agent specs state goal, paths, constraints, done criteria and report format with a line cap (see `context-budget.md`, CTX-R8).

## Rationale

One accountable session that dispatches and verifies keeps cost, scope and failures visible; nested agent-spawns-agent chains hide all three. Independent-only parallelism and evidence-based reports prevent write collisions and unverified "looks done" claims, and separating author from reviewer prevents self-approval.

## Enforcement

| Rule | Mechanism | Path | Status |
|---|---|---|---|
| ORCH-R1 | Agent definitions omit the Agent tool (AGENT-PERM-R13) | `scripts/validate/agents_lint.py` | existing |
| ORCH-R7 | Fresh-reviewer dispatch and round cap | `scripts/goldfish/fresh-review.sh`, `scripts/loops/spec-review-loop.sh` | existing |
| ORCH-R9 | Gate on the combined result | `scripts/gate/run.sh` | existing |
| ORCH-R9 | Stop hook, on by default: blocks finishing when the gate report is missing, failing or stale | `scripts/hooks/stop_gate.py` | existing |
| ORCH-R2 to R6, R8, R10 | Manual review at stage 8 | n/a | existing |

## Waivers

Through `docs/eos/security/waivers.jsonl` (`schemas/waiver.schema.json`), citing the rule ID, with owner, approver and expiry of at most 90 days; `scripts/gate/waiver-check.py` rejects expired records.
