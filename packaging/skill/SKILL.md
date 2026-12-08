---
name: engineering-os
description: Run software work through a 12-stage AI software factory with a state-machine runner and script-enforced gates - requirements, design with cold reviews, ADR, tasks, test-first build, QA gate, review council, validate, ship, monitor, retro. Use when the user wants to build a feature or project the proper way, write a PRD or spec, review a plan before coding, decide an architecture, threat-model a design, run a QA gate or code review, debug or refactor under test, get something ready to ship, handle an incident, or asks which stage a project is in.
---

# Engineering OS (standalone skill)

A staged, auditable delivery process. Each stage writes artifacts under the project's `docs/eos/`, so progress lives in files, never in chat claims. A runner records state and checks each stage's exit before moving on. This is the single-skill build of the `engineering-os` Claude Code plugin; the plugin adds enforcement hooks. `${CLAUDE_SKILL_DIR}` is this skill's folder (elsewhere, the folder this SKILL.md was loaded from). Run scripts from the user's project directory by full path.

## The runner

`python3 "${CLAUDE_SKILL_DIR}/scripts/factory/run.py" <command>` (add `--root DIR`, `--docs DIR`, `--json` as needed; `--help` lists everything):

- `init [--lane feature|fix] [--profile P]` creates `docs/eos/run-state.json`. The fix lane skips stages 1-4 (stage 4 stays when a task needs an ADR) and may skip 9, 11 and 12 with a recorded reason.
- `status` shows the stage, next action and open escalations. `enter --stage N` and `check [--stage N]` run the exit commands without changing state.
- `advance` checks caps, runs the exit commands, marks the stage passed and starts the next. `resume [--accept-tree]` refuses if the working tree changed under an in-progress stage.
- `caps --add-round` / `--add-iteration` record a review round or build iteration and evaluate the caps. `escalate --reason R --detail T` opens an escalation; `resolve --id ESC-n --approvals FILE` closes it and needs a human approval record.

A missing or skipped check fails the stage closed. Skipped is not passed.

## Stages

| # | Stage | Exit check needs (in `docs/eos/`) | Guide |
|---|---|---|---|
| 1 | Requirements | `PRD.md` passes `validate/prd_lint.py`; goldfish verdict on it | [eos-init](references/stages/eos-init.md) |
| 2 | Design | `design.md` and companions pass `scripts/gate/design-gate.sh --no-verdict` | [eos-spec](references/stages/eos-spec.md) |
| 3 | Design review | same gate with goldfish and elephant verdicts on the design | [eos-spec](references/stages/eos-spec.md), [eos-threat-model](references/stages/eos-threat-model.md) |
| 4 | ADR | `adr/ADR-*.md` pass `validate/adr_lint.py`; each accepted ADR has a human approval for its commit | [eos-adr](references/stages/eos-adr.md), [eos-approve](references/stages/eos-approve.md) |
| 5 | Tasks | `features.json` passes `validate/tasks_lint.py` and `validate/trace.py` | [eos-build-loop](references/stages/eos-build-loop.md), [eos-test-design](references/stages/eos-test-design.md) |
| 6 | Build | `gate/guard-tests.sh` and `gate/run.sh --quick` pass | [eos-build-loop](references/stages/eos-build-loop.md), [eos-tdd](references/stages/eos-tdd.md) |
| 7 | QA gate | `gate-report.json` with overall pass | [eos-validate](references/stages/eos-validate.md) |
| 8 | Review | `review-findings.md` passes `validate/findings_lint.py`; goldfish verdict on it | [eos-review](references/stages/eos-review.md) |
| 9 | Validate | `validation.md`; waivers valid (`gate/waiver-check.py`) | [eos-validate](references/stages/eos-validate.md) |
| 10 | Ship | `release/ship-check.sh --commit HEAD` passes (includes human ship approval bound to the commit SHA) | [eos-ship](references/stages/eos-ship.md), [eos-approve](references/stages/eos-approve.md) |
| 11 | Monitor | `postmortem.md` (passes `validate/postmortem.py`) or "no incident" in `ship-report.md` | [eos-incident](references/stages/eos-incident.md), [eos-ship](references/stages/eos-ship.md) |
| 12 | Retro | `retro.md`; `metrics/dora.py` runs | [eos-ship](references/stages/eos-ship.md) |

Router and cross-stage guides: [eos](references/stages/eos.md), [eos-debug](references/stages/eos-debug.md) (root cause first), [eos-refactor](references/stages/eos-refactor.md) (structure, not behaviour), [eos-verify](references/stages/eos-verify.md) (evidence before "done"). Read only the guide for the current stage. `bash "${CLAUDE_SKILL_DIR}/scripts/eos-status.sh" <project-dir>` gives a quick stage summary.

## Evidence tools

- **Cold reviews.** A fresh reviewer sees only the artifact. Its reply is recorded with `python3 "${CLAUDE_SKILL_DIR}/scripts/gate/verdict.py" write --artifact P --role goldfish|elephant|threat|sre --rubric P` (reply on stdin); `verdict.py check` confirms the verdict is bound to the artifact's current hash, so editing the artifact makes it stale. Optional second opinion: `bash "${CLAUDE_SKILL_DIR}/scripts/goldfish/fresh-review.sh"`; only `verdict.py` verdicts count.
- **Approvals.** Humans approve through `python3 "${CLAUDE_SKILL_DIR}/scripts/gate/approve.py" write --who --what --scope --commit`; see the eos-approve guide.
- **Design gate.** `bash "${CLAUDE_SKILL_DIR}/scripts/gate/design-gate.sh" --profile P`.
- **Loops.** Spec review: `scripts/loops/spec-review-loop.sh`. Build fix: `scripts/loops/build-fix-loop.sh`. Round and iteration caps are tracked with `run.py caps`.
- **QA gate.** `bash "${CLAUDE_SKILL_DIR}/scripts/gate/run.sh" . --report docs/eos/gate-report.json` runs the plug-in steps in `scripts/gate/steps.d`: gate integrity, guard, deps, red-green, flake, mutation, types, SAST, SCA, history secrets, licence, SBOM. The report has `complete`, `skipped` and `source_fingerprint`; a skipped step is reported, not passed. Diff-based steps need a base ref (`--base main`, default `origin/HEAD`, else `HEAD~1`); on a repository with one commit they skip.
- **Traceability.** Code: `python3 "${CLAUDE_SKILL_DIR}/scripts/validate/trace_tests.py" --root .`. Documents: `scripts/validate/trace.py`.
- **Ship check.** `bash "${CLAUDE_SKILL_DIR}/scripts/release/ship-check.sh" --root . --commit HEAD`.

## Roles

Agent briefs in `references/agents/<name>.md`; give one to a subagent as its instructions, or follow it yourself. Stage map:

- 1: [requirements-analyst](references/agents/requirements-analyst.md), [prd-goldfish](references/agents/prd-goldfish.md)
- 2-3: [spec-writer](references/agents/spec-writer.md), [threat-modeler](references/agents/threat-modeler.md), [design-goldfish](references/agents/design-goldfish.md), [design-elephant](references/agents/design-elephant.md)
- 4: [software-architect](references/agents/software-architect.md), design-goldfish
- 5: [task-planner](references/agents/task-planner.md)
- 6: [implementer](references/agents/implementer.md), [test-engineer](references/agents/test-engineer.md), [debugger](references/agents/debugger.md)
- 7: [test-runner](references/agents/test-runner.md)
- 8: [code-reviewer](references/agents/code-reviewer.md), [code-goldfish](references/agents/code-goldfish.md), design-elephant, [security-engineer](references/agents/security-engineer.md), [adversarial-verifier](references/agents/adversarial-verifier.md), [quality-gatekeeper](references/agents/quality-gatekeeper.md)
- 9: [dependency-auditor](references/agents/dependency-auditor.md), [performance-engineer](references/agents/performance-engineer.md), [plan-goldfish](references/agents/plan-goldfish.md)
- 10: [release-manager](references/agents/release-manager.md)
- 11: [sre-reviewer](references/agents/sre-reviewer.md), [sre-engineer](references/agents/sre-engineer.md)
- 12: [retro-facilitator](references/agents/retro-facilitator.md)

## Non-negotiables

1. Only a typo, one-line fix or mechanical rename skips the stages. Project size changes depth, not which stages run.
2. No code before an approved design, reviewed cold, with verdicts bound to the artifact hash.
3. Tests first. Every `REQ-n` reaches a task and a test.
4. The QA gate is a script, not an opinion. Skipped is not passed.
5. Reviewers never fix what they review; an adversarial verifier challenges every confirmed finding.
6. A human approves merges, deploys, publishes, data deletion and accepting skipped checks.
7. A defect goes back to the stage that owns it. Caps are enforced with `run.py caps`; hitting one means escalate, not retry.

Rules in one page: [DIGEST](references/policies/DIGEST.md). Full policies: [README](references/policies/README.md).

## Limits of the standalone skill

- No hooks: nothing blocks a force-push or stops a session on a stale gate. Apply the non-negotiables yourself, or install the plugin.
- Repo-only validators (`policies_lint.py`, `counts.py`, `links.py`, `vendored.py`, `check_registry.py`, `skills_lint.py`, `agents_lint.py`) are not in this zip. `scripts/validate/all.sh` (repository validation) is not shipped either; run the individual stage linters named in the table instead. Policies that mention `scripts/discovery/` refer to the repository itself; skip those.
- The gate, loops and runner write state and reports under `docs/eos/`, and audit events under `observability/audit/` (set `EOS_AUDIT_DIR` to move them). Commit them as evidence or gitignore them deliberately.
- Needs `bash` and Python 3.9+ (some linters need PyYAML and jsonschema). Where there is no shell, follow the guides by hand and say which checks were not run.
