# Ship report: <feature>

**Version:** <version>
**Commit:** <commit>
**Target environment:** <environment>
**Date:** <date>

## Readiness

Output of `bash scripts/release/ship-check.sh --root . --commit HEAD --json`, one row per line.

| Line | Result | Evidence |
|---|---|---|
| approval (scope ship, this commit) | <approval_result> | <approval_evidence> |
| verdicts on design.md and review-findings.md | <verdict_result> | <verdict_evidence> |
| waivers | <waiver_result> | <waiver_evidence> |
| open escalations | <escalation_result> | <escalation_evidence> |
| version bump and changelog | <bump_result> | <bump_evidence> |
| flag audit | <flag_result> | <flag_evidence> |
| gate report overall passed, SBOM | <gate_result> | <gate_evidence> |
| rollback plan | <rollback_result> | this report |

## Feature flags

| Flag | Default | Owner | Expires | Removal task |
|---|---|---|---|---|
| <flag_name> | off | <flag_owner> | <flag_expires> | <flag_removal_task> |

Write "No flags" if none. Every flag is listed in `docs/eos/flags.json`.

## Rollback plan

- Command: `<rollback_command>`
- Trigger: <rollback_trigger>
- Owner: <rollback_owner>
- Verified: <rollback_verified>

State the condition as a measurable value held for a stated time, for example an error ratio above a stated number, not a judgement call.

## Deploy and verify

Command approved by the human for this environment:

```
<deploy_command>
```

Verification output (a real request or run, with timestamp) is pasted into `docs/eos/verification.md` after the
deploy, not here: the ship approval is bound to the bytes of this file, and editing it afterwards voids the approval.

## Monitoring

| Signal | Where | Alert and runbook |
|---|---|---|
| <signal> | <where> | <alert_and_runbook> |

Write "No monitors cover the changed path" if that is the case; it is a finding, not a pass.

## Incident status

Written after the monitoring window. Write "no incident" or "incident: see docs/eos/postmortem.md". Editing this file
changes its hash, so the human records the ship approval again before `ship-check.sh` is re-run.

<incident_status>

## Release notes

`docs/eos/release-notes.md` from `templates/release/release-notes-template.md`.
