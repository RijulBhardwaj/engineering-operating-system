---
name: skill-router
description: Picks the one skill, plugin or tool to use for a job from registry/skill-map.yaml. Use when starting any non-trivial task outside the EOS lifecycle stages, when the user asks "which skill should I use", "what do we have for this", "route this", or when two installed skills look like they do the same thing.
when_to_use: Before any non-trivial task that the eos router does not already cover. Also after a task, to log the job and outcome, and when no job fits, to add a gap.
allowed-tools: Read Grep Bash(git rev-parse*)
---

# Skill router

Look up the job in the map, use its one primary, and log what happened. This skill reads the map and writes one log line; it installs, enables or edits nothing else.

## Procedure

1. Find the map: `registry/skill-map.yaml` in the Engineering Operating System checkout (this plugin's own repo). If it is not reachable, say so and carry on without routing.
2. Name the job in a few words from the task itself. Match it to a `jobs[].id` or `jobs[].title`. EOS lifecycle work (spec, ADR, TDD, build loop, review, ship) goes to the `eos` router instead.
3. Use the job's `primary`. A reference like `example-skills:skill-creator` means the `skill-creator` skill from that entry.
4. Use a `fallback` only when the primary cannot do the task here (not installed, needs a sign-in that is not done, wrong platform). Say which fallback and why in one line.
5. Never run two skills for the same step. Anything in `never_stack` is off for this job.
6. If the primary's entry has `status: candidate` or `registered-not-authed`, it is not usable yet: use the fallback, or do the work without a skill, and say so. Never install or sign in to make it usable; that needs the user's yes.
7. If no job fits, do the work, then add a `gaps:` line (`job`, `note`, `since`) in a PR, not on the default branch.
8. After the task, append one line to `observability/skill-usage/usage.jsonl` in the checkout (create the file if the folder exists):
   `{"date": "YYYY-MM-DD", "job": "<job id or gap>", "used": "<entry or entry:feature>", "outcome": "done|fallback|failed"}`

## Rules

- The map is a pointer, not a permission. Installs, sign-ins and settings changes still follow `policies/skill-installation-policy.md` and the user's own instructions.
- `verified: pc-unverified` means the install state was not confirmed on the user's machine. If the skill is missing, use the fallback and note it.
- Keep the map and its vault page (`knowledge/wiki/claude-harness/skill-map.md`) in step; `scripts/validate/skill_map_lint.py` checks the map in CI.
