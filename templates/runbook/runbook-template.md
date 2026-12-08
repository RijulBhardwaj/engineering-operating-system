# Runbook: <alert_or_service>

**Owner:** <owner>
**Last reviewed:** <last_reviewed>
**Alert:** <alert_name>

Linked from the `runbook_url` annotation of the alert in `observability/alerts/`. Keep steps short and runnable.

## What this alert means

<meaning>

User impact: <user_impact>

## First five minutes

1. Confirm the alert is real: <confirm_step>
2. Check recent changes: <recent_changes_step>
3. Decide whether to roll back now. The rollback plan is in `docs/eos/ship-report.md`; its trigger is <rollback_trigger>.

## Diagnosis

| Symptom | Likely cause | Check | Fix |
|---|---|---|---|
| <symptom> | <cause> | `<check_command>` | <fix> |

## Mitigation

- Rollback: `<rollback_command>`
- Other mitigations: <other_mitigations>

An agent makes no production change during an incident unless the operations role approves it and an approval record exists (INC-R3).

## Escalation

- Escalate when: <escalate_when>
- Contact: <contact>

## After the incident

Write a postmortem from `templates/postmortem/postmortem-template.md` and validate it with
`python3 scripts/validate/postmortem.py --file <postmortem_path>`.
