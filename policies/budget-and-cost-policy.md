# Budget and Cost Policy

Rule ID prefix: `BUDGET`. Status: proposal v1. Caps are values in `factory-thresholds.yaml` and may be overridden per project in `project.yaml` (`budget:`).

## Purpose

Bound token, time and loop consumption so a stuck or looping agent stops instead of running on (OWASP LLM10, unbounded consumption).

## Scope

Factory runs, build and review loops, and any autonomous agent session in a project that adopts this plugin.

## Rules

| ID | Rule | Enforcement | Basis | Waiver |
|---|---|---|---|---|
| BUDGET-R1 | Each run has a wall-clock cap (`max_seconds`, and `loop_max_seconds` per task build-fix loop) and a cost cap (`max_cost_usd`); exceeding either stops the run. | `scripts/loops/build-fix-loop.sh`, `scripts/factory/run.py` | R-C s4 gate 12 (S4) | yes |
| BUDGET-R2 | Loops are capped: build iterations by `loop_max_iterations`, review rounds by `review_max_rounds`. | `scripts/loops/build-fix-loop.sh`, `scripts/loops/spec-review-loop.sh`, `scripts/gate/verdict.py` | R-C s4 gate 12 | yes |
| BUDGET-R3 | Reaching a cap opens an escalation to a human; the agent does not raise the cap or retry past it. | `scripts/factory/escalate.py` | R-C s5 (unbounded loops) | no |
| BUDGET-R4 | Caps are enforced by script or hook, not by prompt text. | `scripts/loops/build-fix-loop.sh`, `scripts/factory/run.py caps`, `scripts/hooks/stop_gate_rerun.py` (opt-in) | R-C s5 (unbounded loops) | no |
| BUDGET-R5 | Cost is attributed from `cost_usd` and `tokens` on audit events carrying the run id; the model id is recorded per event. Only a caller that passes `--cost-usd` records cost (today `scripts/goldfish/fresh-review.sh`, from the CLI's `total_cost_usd`); work done inside an interactive session records none, so the cost cap covers only what is recorded, and `build-fix-loop.sh` warns when nothing is. | `scripts/hooks/audit_event.py` | R-C s9 (audit schema extension) | no |
| BUDGET-R6 | Only a human raises a cap, by editing `project.yaml` or the thresholds file through review; the warn level is `budget_warn_fraction` of the cap (proposal), at which work wraps up. | manual (owner: engineering-lead) | proposal | no |

## Rationale

See [R-C security and governance](../docs/research/R-C-security-governance.md) section 4 gate 12 (caps enforced by hook, basis LLM10), section 5 (unbounded loops and cost: cap enforced by hook, not prompt) and section 9 item 9. The numeric defaults (3 rounds, 5 iterations, 3600 s, 5 USD) come from the factory interface contract and are proposals. The default `stop_gate.py` hook checks gate freshness; the capped re-run variant `stop_gate_rerun.py` is opt-in.

## Exceptions

Waivers per [exceptions-and-waivers-policy.md](exceptions-and-waivers-policy.md) may raise a cap for a named run or scope for a limited time; BUDGET-R3 to R6 cannot be waived.
