---
name: eos-validate
description: Run the project's validation layers and explain failures. Use when the user says "validate", "run all checks", "why is validation failing", "lint the skills", "check links", "check counts", "run the gate", "secret scan", "review the terraform plan", or before review or ship. Runs scripts/validate/all.sh and the QA gate, then diagnoses each failing layer.
argument-hint: "[project-dir]"
allowed-tools: Read Glob Grep Bash(bash *) Bash(python3 *)
---

# EOS validate

Runs the validation layers and explains each failure. Read-only: this skill does not edit files to make a check pass, and a human or worker fixes the cause.

## Two scopes

- EOS repo itself (contains `.claude-plugin/plugin.json` and `scripts/validate/all.sh`): repo validation layers.
- A user project: the QA gate over their code, plus stage 9 checks.

## Procedure

1. Decide scope by looking for `scripts/validate/all.sh` in the target directory (EOS repo) versus `${CLAUDE_PLUGIN_ROOT}` (a user project using the plugin).
2. EOS repo: `bash scripts/validate/all.sh` (add `--json` for machine output, `--skip LAYER` only to name a layer you cannot run, and say so). Layers: schemas, skills-lint, links, counts, vendored, shell, agents-lint, policies-lint, permissions-lint, rulesets, project-docs. Exit 1 on any FAIL; exit 3 from a layer is SKIP, never a pass.
3. Plugin manifest: `claude plugin validate --strict .` if the `claude` CLI is available; report its output as is.
4. User project: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/gate/run.sh" "<project-dir>" --report docs/eos/gate-report.json --base <base>`. The report lists each layer with a status. A step whose tool is missing is `skipped` with a reason, not passed; a layer in `gate.required_layers` that skipped makes the run fail. Say which were skipped.
5. Test integrity and supply chain, when the project has a git base: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/gate/guard-tests.sh" --base <base>` and `bash "${CLAUDE_PLUGIN_ROOT}/scripts/gate/deps-check.sh" --base <base>`. Exit 3 means skipped (no base, or no lockfile for deps); report it as not run.
6. Project documents: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/validate/tasks_lint.py" --features docs/eos/features.json --prd docs/eos/PRD.md` and the other spec lints that `all.sh` runs in its project-docs layer.
7. Surviving mutants: the mutation step (`50-mutation`) reports a diff-scoped score against `mutation_threshold` in `policies/factory-thresholds.yaml`. Copy each survivor into `docs/eos/validation.md` and hand them to `/engineering-os:eos-review`, which asks `qa-engineer` for a killing test or an equivalence reason. A skipped mutation step is recorded as not run.
8. For each FAIL, explain: which layer, the first concrete error line, the likely cause, the file to fix, and which stage owns the fix (code defects go to `/engineering-os:eos-build-loop`; a skill or doc defect is edited directly by the user or a worker). Repeated validation failure on the same layer after a fix is a stop: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/factory/escalate.py" --stage 9 --reason repeat_failure --detail "<layer and digest>"`.
9. For stage 9 write `docs/eos/validation.md`: tools run, versions, results, and anything not run with the reason. Do not claim a check you did not run.

## iac-plan-review

For a change that touches Terraform, CloudFormation or similar infrastructure code. Read-only: never run `apply`.

1. Obtain a machine-readable plan from the project's tool (for Terraform, `terraform show -json <planfile>`), not the human diff. If the plan cannot be produced offline, say so and stop; do not review the source as a substitute.
2. Dispatch `cloud-engineer` (read-only) with the plan JSON, the design and the ADRs. Ask for every resource whose action is `delete` or `replace` (a `create` paired with a `delete`), every change to IAM, security groups, public access, encryption or logging, and every data-bearing resource (database, bucket, volume, queue).
3. Any destructive action on a data-bearing resource, any widening of access, or any disabled encryption is a finding of severity high or above. It needs a named owner, a rollback or restore note and a human approval before apply (`scripts/gate/approve.py`, scope named in the ship plan). The reviewer never approves it.
4. Record in `docs/eos/validation.md`: plan file hash, counts of create, update, delete, replace, the flagged resources, and what was not checked (drift, provider behaviour, cost).
5. The apply itself is a stage 10 action under `/engineering-os:eos-ship`.

## Stop conditions

- Script missing: report the exact path searched, do not recreate it.
- Never relax a check, delete a failing fixture, lower a threshold or edit an allowlist to turn FAIL into PASS.
- A secret found: report file and line, redact the value, tell the user to rotate it, stop.

## Agents and policies

- Dispatch (plugin agents, as `engineering-os:<name>`): dependency-auditor (supply chain, licences), security-engineer, performance-engineer, test-runner. Only this main session dispatches; agents never spawn agents.
- Policies that apply, in `${CLAUDE_PLUGIN_ROOT}/policies/`: `dependency-policy`, `security-policy`, `testing-policy`.
