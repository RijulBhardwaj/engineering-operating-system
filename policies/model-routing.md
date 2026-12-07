# Model Routing Policy

Use the cheapest model tier that can do the step correctly. Cost is cut by routing, never by skipping a gate or shortening a test.

## Tiers

1. **Small/fast tier (haiku)**: search, reading files, summarising logs, mechanical edits, running tests and scripts and reporting results.
2. **Mid tier (sonnet)**: implementation, debugging, writing tests and docs, first-pass code review.
3. **Most capable tier (opus)**: architecture decisions, goldfish plan review, adversarial verification, security judgement, final ship verdict.

Why: the expensive tier adds value only where judgement is hard; everywhere else it just burns budget.

## Rules

1. Route each delegable step to its tier before starting it.
2. Escalate one tier only after the cheaper tier failed, and attach the failure evidence (command output, diff, error) to the escalation.
   Why: escalating on a hunch hides prompts that were simply too vague.
3. Never escalate by retrying the same prompt on a bigger model; fix the spec first.
4. Every agent definition sets `model:` in its frontmatter. An agent with no `model:` is a defect.
5. Plan reviewers, adversarial verifiers, security reviewers and the final ship verdict use the most capable tier. First-pass code review (code-reviewer, performance and dependency reviewers) may run on the mid tier because the adversarial verifier re-checks every CONFIRMED finding. Every reviewer is a different session from the author.
6. Set effort to match the task: low for lookups and mechanical work, medium for normal implementation, high for architecture, security and adversarial review. Do not run high effort by default.
7. A trivial change (typo, one-line fix) gets the smallest tier that can do it and skips specialist agents.
8. Record any tier override and its reason in the stage artifact under `docs/eos/`.

## Anti-patterns

- Using the most capable tier to read files or run tests.
- Downgrading a security or plan-review step to save cost.
- Escalating without evidence of failure.

## Checked by

- Agent frontmatter `model:` field: `scripts/validate/agents_lint.py` (model must be haiku, sonnet, opus or inherit).
- Tier choice and escalation evidence: manual review at stage 8.
