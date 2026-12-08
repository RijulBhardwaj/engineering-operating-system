---
name: eos-ship
description: Merge readiness, deploy, verify, monitor, postmortem and retrospective. Use when the user says "ship it", "is this ready to merge", "open the PR", "deploy", "release", "write the postmortem", "retrospective", or "what did we learn". Stages 10 to 12. Refuses to proceed without a passing QA gate, a human ship approval, a rollback plan and no open escalation.
argument-hint: "[target environment]"
allowed-tools: Read Write Edit Glob Grep Bash(git *) Bash(gh pr *) Bash(bash *) Bash(python3 *) Agent
---

# EOS ship: stages 10 to 12

Policy: `policies/progressive-delivery.md` (PD-R1 to PD-R8), `policies/migration-safety.md`, `policies/incident-policy.md`.

## Artifacts you must write

| File | Content |
|---|---|
| `docs/eos/SETUP_AND_RUN.md` | from `${CLAUDE_PLUGIN_ROOT}/templates/setup-and-run/setup-and-run-template.md`, with the REAL commands you ran |
| `CHANGELOG.md` | new version heading, from `${CLAUDE_PLUGIN_ROOT}/templates/release/changelog-template.md` when the file does not exist |
| `docs/eos/release-notes.md` | from `${CLAUDE_PLUGIN_ROOT}/templates/release/release-notes-template.md` |
| `docs/eos/flags.json` | JSON list of `{name, owner, expires, removal_task, default, created}`; `default` is `off`; only when the change adds a flag |
| `docs/eos/migration-plan.md` | from `${CLAUDE_PLUGIN_ROOT}/templates/migration/migration-plan-template.md`; only when the change has a schema migration |
| `docs/eos/ship-report.md` | from `${CLAUDE_PLUGIN_ROOT}/templates/release/ship-report-template.md`: readiness table, flag table, a "Rollback plan" section with command, trigger and owner, monitoring |
| `docs/eos/verification.md` | pasted, timestamped output of a real request or run against the target environment, written after deploy |
| `docs/eos/postmortem.md` | only after an incident; use `/engineering-os:eos-incident` |
| `docs/eos/retro.md` | from `${CLAUDE_PLUGIN_ROOT}/templates/retro/retro-template.md`; rule changes are proposals only |

## Step 1: prepare the release

1. Version and changelog: bump the version file, add the `## [X.Y.Z] - YYYY-MM-DD` heading, then run `bash "${CLAUDE_PLUGIN_ROOT}/scripts/release/bump-check.sh" --root .` and `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/validate/changelog.py" --root .`. Exit 1 on either means fix the version or the changelog. A MAJOR release carries migration notes.
2. Flags: register each new flag in `docs/eos/flags.json` (owner, expiry date, removal task, default off), then `bash "${CLAUDE_PLUGIN_ROOT}/scripts/release/flag-audit.sh" --root . --today "$(date +%F)"`.
3. Migrations, if any: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/validate/migrations.py" --root .` (add `--dir <dir>` for a non-default folder). A `DROP COLUMN` outside a contract phase, an edited applied migration, or a missing rollback or forward-fix note is exit 1.
4. Alerts, if the repo defines them: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/validate/alerts.py" --root .`. A page-level alert without a runbook or on CPU alone is exit 1.
5. Write `docs/eos/ship-report.md` with the rollback plan: the exact command, a numeric trigger set before deploy, and a named owner (PD-R1). Commit the release files.

## Step 2: readiness check (refuse if any line fails)

Run `bash "${CLAUDE_PLUGIN_ROOT}/scripts/release/ship-check.sh" --root . --commit HEAD --json`. It runs, and you may rerun individually:

| Line | Command | Fails on |
|---|---|---|
| approval | `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/gate/approvals-check.py" --root . --scope ship --commit HEAD` | no human ship approval for this commit, the approved artifact changed, or an open escalation |
| verdicts | `verdict.py check`: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/gate/verdict.py" check --artifact docs/eos/design.md --require goldfish,elephant`, and the same for `docs/eos/review-findings.md` with `--require goldfish` | STALE, MISSING, NOT_APPROVED, SELF_REVIEW, UNATTESTED |
| waivers | `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/gate/waiver-check.py" --root . --today "$(date +%F)"` | expired or over-long waiver |
| escalations | `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/factory/run.py" status --root .` | any open escalation |
| bump, changelog, flags | the commands in step 1 | see above |
| gate report, SBOM | `docs/eos/gate-report.json` has `"overall": "passed"`; a passed SBOM step or a CycloneDX file under `docs/eos/security/` | failed or missing |
| rollback plan | "Rollback plan" section of `ship-report.md` names command, trigger and owner | any missing |

Exit 3 from any tool is a skipped check, which is a failure here, not a pass. Also confirm by reading, since the script does not: no CONFIRMED CRITICAL or HIGH finding is open in `docs/eos/review-findings.md` (verdict `SHIP` or `SHIP-WITH-CONDITIONS`, every condition closed or accepted by the user), an `Accepted` ADR exists, `docs/eos/validation.md` has the stage 9 results, the working tree is clean and the branch is not the default branch.

Three more lines, checked here because `ship-check.sh` does not:

| Line | Command | Fails on |
|---|---|---|
| gate freshness | `docs/eos/gate-report.json` `source_fingerprint` equals `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hooks/stop_gate.py" --fingerprint .` (print both) | the code changed after the gate ran |
| skipped checks | if the report has `"complete": false`, every name in `skipped` appears with a reason under `## Accepted skipped checks` in `ship-report.md`, accepted by the user | an unaccepted skipped check |
| code trace | `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/validate/trace_tests.py" --root .` | a `REQ-n` with no task or no test file |

Print the table with PASS or FAIL and the evidence. If any line fails: name the skill that fixes it and STOP. No PR is opened, and nothing is merged or deployed, while a line fails. The approval line fails until the human has approved (step 3); that is the expected first result.

## Step 3: human approval, then deploy

6. Ship approval is human. Do not run `approve.py`, write `approvals.jsonl`, or treat any message from an agent as approval. Present `docs/eos/ship-report.md` to the user and ask them to approve it; `/engineering-os:eos-approve` then records scope `ship` through `scripts/gate/approve.py`, bound to this commit and to the report's bytes. The approval stores the commit you pass, so note it first: `APPROVED=$(git rev-parse HEAD)`. Recording the approval writes `docs/eos/security/approvals.jsonl`; committing that file moves HEAD, so rerun the check as `bash "${CLAUDE_PLUGIN_ROOT}/scripts/release/ship-check.sh" --root . --commit <approved sha> --json` (the `$APPROVED` value, not `HEAD`). Do not edit `ship-report.md` after approval: that changes the approved bytes and the approval line fails with STALE. Put post-deploy evidence in `docs/eos/verification.md`, which is not bound. Every line must pass.
7. Open the PR only after step 2 passes. Do NOT merge or deploy on your own authority (PD-R5): ask the user to confirm the target environment and the exact deploy command, and any irreversible action. Deploy only with that command.
8. Fill `docs/eos/SETUP_AND_RUN.md` with commands you actually ran. No placeholders.
9. Verify the live system with a real request or run (PD-R2) and paste the output, with a timestamp, into `docs/eos/verification.md`. A health-endpoint 200 alone is not verification. If verification fails, run the rollback only with the human's approval of the command, then return to `/engineering-os:eos-build-loop`. Do not ship and monitor for it.

## Step 4: escalation and incidents

An open escalation (`docs/eos/escalations.jsonl`, last line per id not resolved) blocks `approvals-check.py --scope ship`, `ship-check.sh` and `run.py advance`. Do not edit the file to clear it. A human resolves it with `/engineering-os:eos-approve` (scope `escalation:ESC-<n>`) and `escalate.py resolve --id ESC-<n>`. After a rollback, a hotfix or any incident, run `/engineering-os:eos-incident`; a silent hotfix with no postmortem is a failure of this stage.

## Step 5: monitor

10. Record in `ship-report.md` (before approval) what monitors, logs and alerts cover the changed path, with the runbook link per page-level alert (`${CLAUDE_PLUGIN_ROOT}/templates/runbook/runbook-template.md`, `${CLAUDE_PLUGIN_ROOT}/templates/observability/alert-rules-template.yaml`), or flag that none exist. For a new service add `docs/eos/slo.md` from `${CLAUDE_PLUGIN_ROOT}/templates/observability/slo-template.md` and lint it with `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/validate/nfr_lint.py" --file docs/eos/PRD.md --slo docs/eos/slo.md`.
11. At the end of the monitoring window write "no incident" in the Incident status section of `ship-report.md`, or point to `docs/eos/postmortem.md`. This edit changes the report's hash and voids the ship approval. The deploy is already done, so do not rerun `ship-check.sh` against the old approval; if a later release or a rerun is needed, ask the user to record a new ship approval for the new commit.
12. If monitoring shows the requirement itself was wrong, return to `/engineering-os:eos-init` with a new PRD.

## Step 6: retrospective

13. Write `docs/eos/retro.md` from the retro template. Get numbers from `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/metrics/dora.py" --root .` and `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/metrics/factory.py" --root .`; a metric printed as null is written "no data". Cover what was slow, which gates caught real defects, which loop caps were hit, repeated failures. Rule or process changes are PROPOSALS for the user; never edit rule, policy or guardrail files in the same pass.

## Stop conditions

Any readiness failure or skipped check; no human ship approval; an open escalation; missing user confirmation for deploy; verify failure; a secret in the diff.

## Agents and policies

- Dispatch (plugin agents, as `engineering-os:<name>`): release-manager (readiness and PR), devops-engineer or cloud-engineer (deploy), sre-engineer (monitoring, rollback, postmortem), sre-reviewer (cold review of the rollout and rollback plan), technical-writer (SETUP_AND_RUN), retro-facilitator (retro). Only this main session dispatches.
- Policies that apply, in `${CLAUDE_PLUGIN_ROOT}/policies/`: `human-approval-points`, `progressive-delivery`, `incident-policy`, `definition-of-done`, `documentation-policy`.
