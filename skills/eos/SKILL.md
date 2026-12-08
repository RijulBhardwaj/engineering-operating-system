---
name: eos
description: Router for the Engineering Operating System lifecycle. Use when the user asks "what stage is this project in", "what should I do next", "where are we in the process", "start the EOS workflow", "build a feature the proper way", or begins any non-trivial feature, service or refactor and no EOS stage skill has been picked yet.
when_to_use: Entry point. Also use when resuming a project after a break to find the current stage and the next action.
argument-hint: "[project-dir]"
allowed-tools: Read Glob Grep Bash(bash *eos-status.sh*) Bash(git status*) Bash(git log*)
---

# EOS router

Detect which of the 12 lifecycle stages a project is in, show it, and name the next skill to run. This skill changes no project files.

## Procedure

1. Resolve the project directory: `$ARGUMENTS` if given, else the current working directory.
2. Run the status script and show its output verbatim:
   `bash "${CLAUDE_PLUGIN_ROOT}/scripts/eos-status.sh" "<project-dir>"`
   In a factory run (a `docs/eos/run-state.json` exists), also run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/factory/run.py" status --root "<project-dir>"`: its stage, open escalations and next action take precedence over file matching. An open escalation means stop and tell the user; do not name a next skill.
   If the status script is missing or fails, fall back to listing `docs/eos/` and matching files against the artifact table below. Say that you used the fallback.
3. Classify the request (see Triviality). Trivial work does not enter the pipeline.
4. Map the current stage to the next action:

| Stage | Done when this exists (under `docs/eos/`) | Next skill |
|---|---|---|
| 1 Requirements | `PRD.md`, `project.yaml` | `/engineering-os:eos-init` |
| 2 Plan | `design.md` | `/engineering-os:eos-spec` |
| 3 Design review | goldfish and elephant verdicts in `verdicts/` for `design.md`, `APPROVED` and current (`design-gate.sh` passes; `goldfish-review.md` is a generated view) | `/engineering-os:eos-spec` |
| 4 Architecture + ADR | `adr/ADR-*.md` with `Status: Accepted` | `/engineering-os:eos-adr` |
| 5 Task decomposition | `features.json`, `tasks.md` | `/engineering-os:eos-build-loop` |
| 6-7 Implement + QA gate | `build-log.md`, `progress.md`, `gate-report.json` with pass | `/engineering-os:eos-build-loop` (test design: `/engineering-os:eos-test-design`; behaviour-preserving restructuring: `/engineering-os:eos-refactor`) |
| 8 Review council | `review-findings.json`, `review-findings.md`, goldfish and elephant verdicts | `/engineering-os:eos-review` |
| 9 Infra/compliance/perf | `validation.md` | `/engineering-os:eos-validate`, then `/engineering-os:eos-review` |
| 10 Merge, deploy, verify | `SETUP_AND_RUN.md`, `ship-report.md` | `/engineering-os:eos-ship` |
| 11 Monitor + feedback | `postmortem.md` or "no incident" line in `ship-report.md` | `/engineering-os:eos-ship` |
| 12 Self-optimization | `retro.md` | `/engineering-os:eos-ship` (retrospective section) |

5. Report: current stage, evidence (file paths), next skill, and any loop-back that applies (below).

## Discipline skills (any stage, not stages themselves)

- `/engineering-os:eos-tdd`: test first for each behaviour during stage 6.
- `/engineering-os:eos-debug`: root cause before fixing, always after the build loop's circuit breaker.
- `/engineering-os:eos-verify`: evidence before any "done", "fixed" or "passing" claim.

## Triviality

Only a typo, a one-line fix or a mechanical rename skips the pipeline. Project size never exempts. Weekend-size projects still walk every stage with lighter documents. If unsure, treat as non-trivial and say why.

## Loop-back edges (a defect returns to the stage that owns it)

- Goldfish rejects: redraft the design (stage 2), review with a NEW goldfish.
- QA gate fails: back to implementation (6), same task, failure evidence attached.
- QA or review shows the plan itself is wrong: back to stage 2 with a new design and a new goldfish.
- Review finds a logic or security bug: back to 6. The reviewer never fixes it in the same pass.
- Review finds an ADR violation: supersede the ADR (4) or make the code conform. No silent drift.
- Deploy verification fails: back to 6. Do not ship and "monitor for it".
- Production incident: root-cause, fix re-enters at 6, lesson recorded in the postmortem.
- Requirement turns out wrong or unviable: back to stage 1.

## Stop conditions

- Stage evidence is contradictory (for example an ADR with no design doc): report it, do not guess a stage.
- Never advance a stage on assurance. Only files on disk count.
- Agents never spawn agents: every stage skill runs in this main session and dispatches leaf subagents itself.

## Agents and policies

- Dispatch (plugin agents, as `engineering-os:<name>`): engineering-lead (planning the dispatch), codebase-explorer (cheap read-only lookups). Only this main session dispatches; agents never spawn agents.
- Policies that apply, in `${CLAUDE_PLUGIN_ROOT}/policies/`: `agent-orchestration`, `delivery-loops`, `DIGEST`.
