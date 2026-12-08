# Postmortem: <incident_name>

<!-- Blameless: name system causes, not people (INC-R5). Validated by scripts/validate/postmortem.py.
     Timestamps are ISO 8601 with a zone, for example 2026-03-01T14:05:00Z, and must satisfy
     detected <= mitigated <= resolved. Keep each field on its own `**Key:** value` line. -->

**Detected:** <detected>
**Mitigated:** <mitigated>
**Resolved:** <resolved>
**Trigger:** <trigger>
**Severity:** <severity>
**Release:** <release>
**Author:** <author>
**Reviewer:** <reviewer>

<!-- The trigger field names the postmortem criterion met (INC-R4): user-visible degradation beyond threshold,
     data loss, on-call intervention such as a rollback, long resolution, or monitoring failure.
     The release field is the version or tag of the failed deployment, read by scripts/metrics/dora.py;
     delete that line if no deployment failed. The reviewer must differ from the author (INC-R7). -->

## Summary

<summary>

## Timeline

| Time (UTC) | Event |
|---|---|
| <time_1> | <event_1> |

## Root cause

<root_cause>

## Impact

<impact>

## What went well

- <went_well>

## What went wrong

- <went_wrong>

## Action items

| Action | Owner | Due | Issue |
|---|---|---|---|
| <action_1> | <owner_1> | <due_1> | <issue_1> |

<!-- Every action item needs an owner, a due date (YYYY-MM-DD) and a tracking issue (INC-R6). -->
