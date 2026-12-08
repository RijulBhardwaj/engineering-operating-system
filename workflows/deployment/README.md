# Deployment (stages 10-12, ship, monitor, retrospective)

Plugin skill: `/engineering-os:eos-ship`. Pipeline position: stages 10 (merge, deploy, verify), 11 (monitor, feedback) and 12 (retrospective) in [`../end-to-end-development/README.md`](../end-to-end-development/README.md). Rule source: Gate 6 in `.claude/rules/architecture.md`. Persona: `.claude/agents/devops-engineer.md`.

| | |
|---|---|
| Inputs | Passing QA gate (stage 7), review verdict (stage 8), infra/compliance results (stage 9). |
| Steps | 1. Merge-readiness checklist; refuse if the QA gate has no recorded pass. 2. Fill `templates/setup-and-run/setup-and-run-template.md` with commands that were actually run. 3. Deploy and verify with the one check named in that doc. 4. Set up monitoring or state that none exists. 5. On an incident, write a postmortem from `templates/postmortem/`. |
| Outputs | Filled setup-and-run doc, merge/deploy record, postmortem when needed, retrospective (`retro.md`), all under the project's `docs/eos/` (`SETUP_AND_RUN.md`, `ship-report.md`, `postmortem.md`, `retro.md`). |
| Loop edges | Deploy or verify fails: back to stage 6. Incident: root-cause, fix re-enters at stage 6, lesson goes to `knowledge/wiki/`. Requirement proved wrong: back to stage 1. |
| Exit criteria | Verification check passes against the running system; monitoring status stated. |
| Status | The skill is a checklist and record keeper. This repo does not itself deploy anything; no application has shipped through it yet (see `FINAL_IMPLEMENTATION_REPORT.md`). |

Factory stage detail (entry, exit commands, caps, escalation): [factory-stages](../factory-stages/README.md#stage-10-ship). Index: [workflows](../README.md).
