---
name: eos-incident
description: Run an incident from declaration to a validated postmortem. Use when the user says "we have an incident", "production is down", "roll back", "hotfix", "write the postmortem", "incident review", or when a rollback or hotfix already happened without a postmortem. Stage 11. Enforces policies/incident-policy.md with roles, human approval before any production change, blameless postmortem, owned action items.
argument-hint: "[incident name or alert]"
allowed-tools: Read Write Edit Glob Grep Bash(git *) Bash(python3 *) Bash(bash *)
---

# EOS incident: stage 11, incident response and postmortem

Policy: `policies/incident-policy.md` (INC-R1 to INC-R8). A rollback or hotfix without a postmortem is a failure of this stage (INC-R4).

## Artifacts you must write

| File | Content |
|---|---|
| `docs/eos/incident.md` | living incident document: declared-at time, severity, the four roles (command, operations, communication, planning) with names, timeline lines as they happen, handoffs |
| `docs/eos/postmortem.md` | from `${CLAUDE_PLUGIN_ROOT}/templates/postmortem/postmortem-template.md`, every field filled |
| `docs/eos/runbooks/<service>.md` | only when the incident showed there was no runbook; from `${CLAUDE_PLUGIN_ROOT}/templates/runbook/runbook-template.md` |

## During the incident

1. Declare an incident when a second team is needed, the impact is customer-visible, or the problem is unsolved after one hour (INC-R1). Open `docs/eos/incident.md` and ask the human to name the four roles. Record the detected time in ISO 8601 with a zone.
2. Only the operations role changes the system. You make no production change (deploy, rollback, config, data) unless the human in the operations role says so in a message and approves the exact command; that approval is recorded by `/engineering-os:eos-approve`, the only skill that runs `scripts/gate/approve.py`. Never run `approve.py` or write `approvals.jsonl` here. INC-R3 is not waivable. Without an approval you propose commands and stop.
3. The rollback command and trigger come from the rollback plan in `docs/eos/ship-report.md`. Record mitigated and resolved times as they happen.
4. An open escalation blocks ship. Check with `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/factory/run.py" status --root .`. If the incident needs a human decision you cannot get, open one: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/factory/escalate.py" --root . --stage 11 --reason manual --detail "<what is blocked>"`. Only a human resolves it, through `eos-approve` (scope `escalation:ESC-<n>`) and `escalate.py resolve --id ESC-<n>`; do not close it yourself.

## Postmortem (INC-R4 to R8)

5. Fill every field of the template: Detected, Mitigated, Resolved (ISO 8601, detected <= mitigated <= resolved), Trigger (the INC-R4 criterion met), Release (the failed version, so `scripts/metrics/dora.py` can use it), Author, Reviewer. Name system causes; no person is the root cause (INC-R5).
6. Every action item has an owner, a due date `YYYY-MM-DD` and a tracking issue (INC-R6). Do not invent issue numbers; ask the human for them, or write the issue text for the human to file.
7. Validate: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/validate/postmortem.py" --root . --file docs/eos/postmortem.md`. Exit 1 lists missing timestamps, a reviewer equal to the author, a missing section, or an action item without owner or date; fix the file and rerun. A `WARN` about blame wording is to be reworded.
8. The reviewer is a person other than the author (INC-R7). Do not write your own name as reviewer; ask the human who reviews, and leave the postmortem open until they have.
9. The fix re-enters at `/engineering-os:eos-build-loop` as a task with a test that reproduces the failure. Check whether the root cause repeats an earlier postmortem under `docs/eos/postmortems/` and say so (INC-R8). Lessons go to the retrospective (`/engineering-os:eos-ship`, step 4) as proposals; do not edit policy files in this pass.

## How an open incident blocks ship

Stage 11 exits only when `docs/eos/postmortem.md` passes `postmortem.py`, or `ship-report.md` says "no incident". Any open escalation makes `approvals-check.py --scope ship` and `bash "${CLAUDE_PLUGIN_ROOT}/scripts/release/ship-check.sh"` fail, so no further release goes out until a human resolves it.

## Stop conditions

An operations-role approval is missing for a production change; the reviewer is not a distinct human; the postmortem fails the validator; an escalation is open.
