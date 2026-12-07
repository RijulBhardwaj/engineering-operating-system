# Incident policy

Policy ID prefix: `INC`. Status: proposal. Version 1.

## Scope

Applies to production incidents and to any rollback or hotfix of a released version.

## Rules

- **INC-R1** An incident is declared when a second team is needed, the impact is customer-visible, or the problem is unsolved after one hour.
- **INC-R2** An incident has named roles: command, operations (the only role that changes the system), communication and planning, kept in a living incident document. Command handoffs are explicit.
- **INC-R3** An agent makes no change to production during an incident unless the operations role approves it, recorded in an approval record.
- **INC-R4** Every rollback and hotfix has a postmortem. A silent hotfix is not allowed. Postmortem triggers are written down: user-visible degradation beyond threshold, any data loss, on-call intervention such as a rollback, long resolution, or monitoring failure.
- **INC-R5** A postmortem is blameless, records detected, mitigated and resolved times and the trigger criterion met, and names a system cause rather than a person.
- **INC-R6** Every postmortem action item has an owner, a due date and a tracking issue.
- **INC-R7** A postmortem is reviewed by someone other than its author before it is closed.
- **INC-R8** Lessons are written to the knowledge base, and a repeat of an earlier root cause is flagged.

## Enforcement

| Rule | Mechanism | Path | Status |
|---|---|---|---|
| INC-R5, R6 | Postmortem validator | `scripts/validate/postmortem.py` | planned (G-055) |
| INC-R4, R5, R7 | Postmortem template | `templates/postmortem/postmortem-template.md` | existing, edit planned (G-055) |
| INC-R1, R2, R3 | Incident skill | `skills/eos-incident/SKILL.md` | planned (G-055) |
| INC-R3 | Approval record check | `scripts/gate/approvals-check.py` | planned (G-007) |
| INC-R4 | Recovery agent | `.claude/agents/failure-recovery.md` | existing |
| INC-R5 | Recovery time metric | `scripts/metrics/dora.py` | planned (G-057) |

## Rationale

Roles, a living document, explicit handoff and declaration criteria come from the incident-management guidance in R-D stage 11b (S24). Blameless postmortems with predefined triggers and senior review are from S25 in the same section ("an unreviewed postmortem might as well never have existed"). Detect, mitigate and resolve times feed failed-deployment recovery time, one of the DORA metrics (R-D stage 11b and stage 12, S1). Blaming a person or a bad prompt, shallow root causes, ownerless action items and agents changing production mid-incident are the listed failure modes.

## Waivers

Through `docs/eos/security/waivers.jsonl` (`schemas/waiver.schema.json`), citing the rule ID, with owner, approver and expiry of at most 90 days; `scripts/gate/waiver-check.py` rejects expired records. INC-R3 is not waivable.
