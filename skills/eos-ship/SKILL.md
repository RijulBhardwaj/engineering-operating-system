---
name: eos-ship
description: Merge readiness, deploy, verify, monitor, postmortem and retrospective. Use when the user says "ship it", "is this ready to merge", "open the PR", "deploy", "release", "write the postmortem", "retrospective", or "what did we learn". Stages 10 to 12. Refuses to proceed without a passing QA gate and no open CONFIRMED findings.
argument-hint: "[target environment]"
allowed-tools: Read Write Edit Glob Grep Bash(git *) Bash(gh pr *) Bash(bash *) Agent
---

# EOS ship: stages 10 to 12

## Artifacts you must write

| File | Content |
|---|---|
| `docs/eos/SETUP_AND_RUN.md` | from `${CLAUDE_PLUGIN_ROOT}/templates/setup-and-run/setup-and-run-template.md`, with the REAL commands you ran |
| `docs/eos/ship-report.md` | readiness checklist results, deploy and verify evidence, monitoring plan |
| `docs/eos/postmortem.md` | only after an incident, template `${CLAUDE_PLUGIN_ROOT}/templates/postmortem/postmortem-template.md` |
| `docs/eos/retro.md` | retrospective with proposed rule changes (proposals only) |

## Step 1: readiness check (refuse if any line fails)

Read the files and check each. Print the table with PASS or FAIL and the file evidence.

1. `docs/eos/gate-report.json` exists with `"overall": "passed"` and is fresh: its `source_fingerprint` equals `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hooks/stop_gate.py" --fingerprint .` (print both). If `docs/eos/project.yaml` has `enforce_gate: false`, list that in the ship report.
1a. If `gate-report.json` has `"complete": false`, each name in its `skipped` list must appear with a reason under `## Accepted skipped checks` in `docs/eos/ship-report.md`, accepted by the user. Otherwise FAIL this line.
1b. `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/validate/trace.py" --root .` passes (every `REQ-n` has a task and a test).
2. `docs/eos/review-findings.md` exists, verdict is `SHIP` or `SHIP-WITH-CONDITIONS`, and no CONFIRMED CRITICAL or HIGH finding is open.
3. Every `SHIP-WITH-CONDITIONS` condition is closed or explicitly accepted by the user.
4. An `Accepted` ADR and an `APPROVED` goldfish review exist.
5. Stage 9 results exist in `docs/eos/validation.md` (secret scan, dependency audit, perf or infra check as applicable, compliance line for regulated risk). If missing, run `/engineering-os:eos-validate` first.
6. Working tree is clean and the branch is not the default branch.

If any line fails: print the failing lines, name the skill that fixes each, and STOP. Do not open a PR, merge, or deploy. No PR is opened while the gate is failing.

## Step 2: merge and deploy

7. Fill `docs/eos/SETUP_AND_RUN.md` using commands you actually run: setup, run, test, deploy, verify. No placeholders.
8. Open the PR only after step 1 passes. Do NOT merge or deploy on your own authority: ask the user for explicit confirmation of the target environment, and for any irreversible action. Deploy only with a command the user approved.
9. Verify the live system with a real request or run; paste the output into `ship-report.md`. If verification fails, loop back to `/engineering-os:eos-build-loop`. Do not ship and monitor for it.

## Step 3: monitor and postmortem

10. Record what monitors, logs and alerts cover the changed path in `ship-report.md`, or flag that none exist.
11. After an incident: write `docs/eos/postmortem.md` from the template (blameless: summary, timeline, root cause, impact, what went well, what went wrong, action items with owner and date). The fix re-enters at `/engineering-os:eos-build-loop`. A silent hotfix with no lesson recorded is a failure of this stage.
12. If monitoring shows the requirement itself was wrong, return to `/engineering-os:eos-init` with a new PRD.

## Step 4: retrospective

13. Write `docs/eos/retro.md`: what was slow, which gates caught real defects, which loop caps were hit, repeated failures. Rule or process changes are PROPOSALS for the user; never edit rule, policy or guardrail files in the same pass.

## Stop conditions

Any readiness failure; missing user confirmation for deploy; verify failure; a secret in the diff.

## Agents and policies

- Dispatch (plugin agents, as `engineering-os:<name>`): release-manager (readiness and PR), devops-engineer or cloud-engineer (deploy), sre-engineer (monitoring, rollback, postmortem), technical-writer (SETUP_AND_RUN), retro-facilitator (stage 12). Only this main session dispatches; agents never spawn agents.
- Policies that apply, in `${CLAUDE_PLUGIN_ROOT}/policies/`: `human-approval-points`, `definition-of-done`, `documentation-policy`.
