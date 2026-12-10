# Model Routing Policy

Policy ID prefix: `ROUTE`. Status: active. Version 2.

## Scope

Every delegable step run by an orchestrating session or an agent. Cost is cut by routing, never by skipping a gate or shortening a test.

## Rules

- **ROUTE-R1** Route each delegable step to its tier (below) before starting it.
- **ROUTE-R2** Escalate one tier only after the cheaper tier failed, and attach the failure evidence (command output, diff, error) to the escalation. Escalating on a hunch hides prompts that were simply too vague.
- **ROUTE-R3** Never escalate by retrying the same prompt on a bigger model; fix the spec first (see `delivery-loops.md`, LOOP-R1).
- **ROUTE-R4** Every agent definition sets `model:` in its frontmatter. An agent with no `model:` is a defect.
- **ROUTE-R5** Plan reviewers, adversarial verifiers, security reviewers and the final ship verdict use the most capable tier. First-pass code review (code reviewer, performance and dependency reviewers) may run on the mid tier because the adversarial verifier re-checks every CONFIRMED finding. Every reviewer is a different session from the author.
- **ROUTE-R6** Effort matches the task: low for lookups and mechanical work, medium for normal implementation, high for architecture, security and adversarial review. High effort is not the default.
- **ROUTE-R7** A trivial change (typo, one-line fix) gets the smallest tier that can do it and skips specialist agents.
- **ROUTE-R8** Any tier override and its reason is recorded in the stage artifact under `docs/eos/`.
- **ROUTE-R9** Do not use the most capable tier to read files or run tests, and do not downgrade a security or plan-review step to save cost.

## Tiers

| Tier | Model class | Use for |
|---|---|---|
| Small and fast | haiku | Search, reading files, summarising logs, mechanical edits, running tests and scripts and reporting results |
| Mid | sonnet | Implementation, debugging, writing tests and docs, first-pass code review |
| Most capable | opus | Architecture decisions, goldfish plan review (PRD, plan, design goldfish and design elephant, plus `scripts/goldfish/fresh-review.sh`), threat-model review, adversarial verification, security judgement, final ship verdict |

The expensive tier adds value only where judgement is hard; everywhere else it burns budget.

## Rationale

The most capable tier adds value only where judgement is hard; using it to read files or run tests burns budget with no quality gain. Escalating on evidence rather than by retrying a vaguer prompt on a bigger model fixes the real cause, and protecting security and plan-review steps from downgrade keeps cost control from eroding correctness.

## Enforcement

| Rule | Mechanism | Path | Status |
|---|---|---|---|
| ROUTE-R4 | Agent frontmatter `model:` must be haiku, sonnet, opus or inherit | `scripts/validate/agents_lint.py` | existing |
| ROUTE-R1, R2, R5, R8 | Tier choice and escalation evidence, reviewed at stage 8 | `docs/eos/` stage artifacts | existing |
| ROUTE-R6 | Every agent sets `effort:` (low for haiku lookup/test agents, high for architecture, security, plan review and the ship verdict, medium otherwise); `--strict` rejects a value outside low, medium, high, xhigh, max | `.claude/agents/*.md`, `scripts/validate/agents_lint.py` | existing |
| ROUTE-R3, R7, R9 | Manual review | n/a | existing |

## Waivers

Through `docs/eos/security/waivers.jsonl` (`schemas/waiver.schema.json`), citing the rule ID, with owner, approver and expiry of at most 90 days; `scripts/gate/waiver-check.py` rejects expired records.
