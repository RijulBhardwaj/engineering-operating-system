---
name: eos-validate
description: Run the project's validation layers and explain failures. Use when the user says "validate", "run all checks", "why is validation failing", "lint the skills", "check links", "check counts", "run the gate", "secret scan", or before review or ship. Runs scripts/validate/all.sh and the QA gate, then diagnoses each failing layer.
argument-hint: "[project-dir]"
allowed-tools: Read Glob Grep Bash(bash *) Bash(python3 *)
---

# EOS validate

Runs the validation layers and explains each failure. Read-only: this skill does not edit files to make a check pass.

## Two scopes

- EOS repo itself (contains `.claude-plugin/plugin.json` and `scripts/validate/all.sh`): repo validation layers.
- A user project: the QA gate over their code (and, for stage 9, the secret scan and dependency audit).

## Procedure

1. Decide scope by looking for `scripts/validate/all.sh` in the target directory (EOS repo) versus `${CLAUDE_PLUGIN_ROOT}` (a user project using the plugin).
2. EOS repo: run `bash scripts/validate/all.sh` (add `--json` if the user wants machine output). Run with `--help` first if unsure. It prints PASS or FAIL per layer: schemas, skills lint, links, counts, vendored licences. Exit 1 on any FAIL.
3. Plugin manifest: run `claude plugin validate --strict .` if the `claude` CLI is available; report its output as is.
4. User project: run `bash "${CLAUDE_PLUGIN_ROOT}/scripts/gate/run.sh" "<project-dir>"`. It detects the stack (python, node, shell), runs lint, tests and a secret scan (gitleaks if installed, else a regex scan), and writes `<project-dir>/gate-report.json`; pass `--report docs/eos/gate-report.json` to write it where `eos-status.sh` looks. A step whose tool is missing is reported as skipped, not passed: say so.
5. For each FAIL, explain: which layer, the first concrete error line, the likely cause, the file to fix, and which stage owns the fix (code defects go to `/engineering-os:eos-build-loop`; a skill or doc defect is edited directly by the user or a worker).
6. For stage 9 write `docs/eos/validation.md`: tools run, versions, results, and anything not run with the reason (for example no `gitleaks` installed, regex scan used instead; no perf tool chosen). Do not claim a check you did not run.

## Stop conditions

- Script missing: report the exact path searched, do not recreate it.
- Never relax a check, delete a failing fixture, or edit an allowlist to turn FAIL into PASS.
- A secret found: report file and line, redact the value, tell the user to rotate it, stop.

## Agents and policies

- Dispatch (plugin agents, as `engineering-os:<name>`): dependency-auditor (supply chain, licences), security-engineer, performance-engineer, test-runner. Only this main session dispatches; agents never spawn agents.
- Policies that apply, in `${CLAUDE_PLUGIN_ROOT}/policies/`: `dependency-policy`, `security-policy`, `testing-policy`.
