---
name: eos-init
description: Start a project in the Engineering Operating System. Use when the user says "start a new project", "new feature", "write a PRD", "gather requirements", "scope this idea", "set up EOS for this repo", or hands over a vague idea that needs discovery before any design or code. Runs discovery, writes docs/eos/PRD.md and the project profile.
argument-hint: "[idea or feature description]"
allowed-tools: Read Write Edit Glob Grep Bash(mkdir *) Bash(git *) AskUserQuestion
---

# EOS init: stage 1, requirements

Turn an idea into a PRD plus a project profile. Works in any repo; it needs no personal profile, accounts or global CLAUDE.md.

## Artifacts you must write (in the user's project)

| File | Content |
|---|---|
| `docs/eos/PRD.md` | PRD from `${CLAUDE_PLUGIN_ROOT}/templates/PRD/prd-template.md`, every section filled |
| `docs/eos/project.yaml` | project registry entry with the profile block (below) |

## Procedure

1. Run `mkdir -p docs/eos` in the project root. If `docs/eos/PRD.md` already exists, read it and ask whether to extend or replace. Never overwrite silently.
2. Triviality check: a typo, one-line fix or mechanical rename does not need this skill. Say so and stop. Otherwise continue; project size never exempts.
3. Discovery. Read the repo (README, manifests, existing docs) first so you do not ask what the code answers. Then ask the user, in one batch of at most 6 questions: problem and who has it, target users, goals and explicit non-goals, hard constraints (stack, deadline, budget), non-functional needs (performance, security, compliance), how success is measured. Record anything unanswered under "Open questions / assumptions"; do not invent answers.
4. Choose the profile with the user. These four fields scale depth, they never remove a stage:
   - `size`: weekend | small | medium | large (depth of PRD and design)
   - `risk`: low | elevated | regulated (regulated adds a domain reviewer at review and a compliance line in the ADR)
   - `ui`: none | basic | rich (rich adds UI-state checks to edge-case tests)
   - `team`: solo-agent | multi-agent (multi-agent dispatches independent tasks in parallel; solo runs them in sequence)
5. Write `docs/eos/PRD.md` from the template. Give each functional requirement an ID (`REQ-1`, `REQ-2`, ...) and write its acceptance criteria in EARS form, so each is testable:
   - `WHEN <trigger> THE SYSTEM SHALL <response>` (event), `WHILE <state> THE SYSTEM SHALL ...` (state), `IF <unwanted condition> THEN THE SYSTEM SHALL ...` (error handling), `THE SYSTEM SHALL ...` (always).
   Later stages trace to these IDs; `scripts/validate/trace.py` checks every ID reaches a task and a test.
6. Write `docs/eos/project.yaml`:
   ```yaml
   project_id: <kebab-case>
   name: "<name>"
   status: planned
   technology_stack: []
   profile: { size: weekend, risk: low, ui: none, team: solo-agent }
   enforce_gate: true   # Stop hook blocks finishing on a missing/failing/stale QA gate; false = warn only
   ```
7. Show the user the PRD summary and ask for explicit approval or edits. Requirements are not final on silence.
8. Tell the user the next step: `/engineering-os:eos-spec`.

## Stop conditions

- The user cannot state a problem or a success measure: stop after writing the open questions, do not fabricate a PRD.
- Requirements conflict with each other or with a stated constraint: list the conflict, stop, ask.
- Do not start design or code in this skill.

## Notes

- Optional owner-specific registry (`projects/project-registry.yaml` in the EOS repo itself) is not required. Use it only if the project lives in that repo.
- Optional audit trail: if `${CLAUDE_PLUGIN_ROOT}/scripts/hooks/audit-event.sh` exists, run it with `--help` and record a `stage_complete` event. Skip silently if absent.

## Agents and policies

- Dispatch (plugin agents, as `engineering-os:<name>`): requirements-analyst (discovery and EARS requirements), codebase-explorer (read the repo before asking). Only this main session dispatches; agents never spawn agents.
- Policies that apply, in `${CLAUDE_PLUGIN_ROOT}/policies/`: `definition-of-done`, `data-handling`.
