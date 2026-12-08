---
name: engineering-os
description: Run software work through a 12-stage AI software factory - requirements, design with a cold plan review, ADR, test-first build, QA gate, review council, ship, monitor, retro. Use when the user wants to build a feature or project the proper way, write a PRD or spec, review a plan before coding, decide an architecture, run a QA gate or code review, get something ready to ship, or asks which stage a project is in.
---

# Engineering OS (standalone skill)

A staged, auditable delivery process. Each stage writes one artifact under the project's `docs/eos/`, so progress is visible in files, never claimed in chat. This is the single-skill build of the `engineering-os` Claude Code plugin. The plugin adds what a skill cannot: enforcement hooks (Bash guard, Stop gate) and 30 dispatchable agents. Install the plugin in Claude Code when you can; use this skill anywhere else.

`${CLAUDE_SKILL_DIR}` below means this skill's own folder (Claude Code fills it in; elsewhere, use the folder this SKILL.md was loaded from). Run scripts from the user's project directory, by their full path in this folder.

## First: find the stage

If the project has files, run `bash "${CLAUDE_SKILL_DIR}/scripts/eos-status.sh" <project-dir>` (or list `docs/eos/`) and match against this table. The current stage is the first row whose artifact is missing.

| # | Stage | Done when this exists in `docs/eos/` | Guide |
|---|---|---|---|
| 1 | Requirements | `PRD.md` with `REQ-n` ids in EARS form, `project.yaml` | [stages/eos-init.md](references/stages/eos-init.md) |
| 2 | Plan | `design.md`, `test-plan.md` | [stages/eos-spec.md](references/stages/eos-spec.md) |
| 3 | Goldfish review | `goldfish-review.md` with `VERDICT: APPROVED` | [stages/eos-spec.md](references/stages/eos-spec.md) |
| 4 | Architecture | `adr/ADR-*.md` with `Status: Accepted` | [stages/eos-adr.md](references/stages/eos-adr.md) |
| 5 | Tasks | `tasks.md`; `python3 "${CLAUDE_SKILL_DIR}/scripts/validate/trace.py" --root .` passes | [stages/eos-build-loop.md](references/stages/eos-build-loop.md) |
| 6-7 | Build + QA gate | `build-log.md`, `gate-report.json` with `"overall": "passed"` | [stages/eos-build-loop.md](references/stages/eos-build-loop.md), [stages/eos-tdd.md](references/stages/eos-tdd.md) |
| 8 | Review council | `review-findings.md` with a verdict | [stages/eos-review.md](references/stages/eos-review.md) |
| 9 | Infra, perf, supply chain | `validation.md` | [stages/eos-validate.md](references/stages/eos-validate.md) |
| 10 | Ship | `SETUP_AND_RUN.md`, `ship-report.md` | [stages/eos-ship.md](references/stages/eos-ship.md) |
| 11 | Monitor | `postmortem.md` or "no incident" in `ship-report.md` | [stages/eos-ship.md](references/stages/eos-ship.md) |
| 12 | Retro | `retro.md` | [stages/eos-ship.md](references/stages/eos-ship.md) |

Read only the guide for the current stage. Any time: [debug](references/stages/eos-debug.md) (root cause first), [verify](references/stages/eos-verify.md) (evidence before "done").

## Non-negotiables

1. Only a typo, one-line fix or mechanical rename skips the stages. Project size changes depth, not which stages run.
2. No code before an approved design: the plan is reviewed cold by a fresh reviewer that sees only `design.md` (a new subagent, or `bash "${CLAUDE_SKILL_DIR}/scripts/goldfish/fresh-review.sh" docs/eos/design.md docs/eos/goldfish-review.md`). Cap: 3 rounds (`bash "${CLAUDE_SKILL_DIR}/scripts/loops/round-counter.sh" goldfish`).
3. Tests first. Every `REQ-n` reaches a task and a test.
4. The QA gate is a script, not an opinion: `bash "${CLAUDE_SKILL_DIR}/scripts/gate/run.sh" . --report docs/eos/gate-report.json`. Fix loop cap 5. Skipped is not passed.
5. Reviewers never fix what they review; an adversarial verifier challenges every confirmed finding.
6. A human approves merges, deploys, publishes, data deletion and accepting skipped checks.
7. A defect goes back to the stage that owns it. Never retry the same thing identically.

The one-page rules: [policies/DIGEST.md](references/policies/DIGEST.md). Full policies: [references/policies/](references/policies/README.md).

## Roles

The plugin ships these as agents. Here they are briefs: give one to a subagent as its instructions, or follow it yourself. Map per stage: requirements-analyst (1), spec-writer (2), plan-reviewer (3), software-architect (4), task-planner (5), implementer and test-engineer (6), debugger (6-7), test-runner (7), code-reviewer, security-engineer, adversarial-verifier, quality-gatekeeper (8), dependency-auditor and performance-engineer (9), release-manager (10), sre-engineer (11), retro-facilitator (12). Briefs: `${CLAUDE_SKILL_DIR}/references/agents/<name>.md`.

## Limits of the standalone skill

- No hooks: nothing blocks a force-push or stops a session on a stale gate. Apply the non-negotiables yourself, or install the plugin.
- Some policies mention repo-maintenance checks (`scripts/validate/all.sh`, `agents_lint.py`, `counts.py`, `links.py`, `scripts/discovery/`). Those check the engineering-os repository itself and are not in this zip; skip them in your own project.
- The gate and loops write `docs/eos/gate-report.json` and `docs/eos/audit/`. Commit them as evidence, or add them to `.gitignore` if you keep evidence elsewhere.
- Scripts need `bash` and Python 3.9+ where the skill runs. Where there is no shell, follow the guides by hand and say which checks were not run.
