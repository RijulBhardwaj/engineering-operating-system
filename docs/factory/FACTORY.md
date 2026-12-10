# EOS software factory: overview

The factory is the part of `engineering-os` that runs a change through 12 stages, with a script exit code or a file as the exit criterion of every stage. It is a Claude Code plugin: skills and agent personas do the judgement work, scripts under `scripts/` do the checking, and `scripts/factory/run.py` records where a run is. Nothing in this page is hosted; everything runs in the project checkout.

Related pages: [OPERATING.md](OPERATING.md) (install, runbook), [ELEPHANT_GOLDFISH.md](ELEPHANT_GOLDFISH.md) (the reviewer pattern), [THREAT_MODEL.md](THREAT_MODEL.md) (attacks on the factory), [LIMITATIONS.md](LIMITATIONS.md) (what is and is not verified), [INTERFACES.md](INTERFACES.md) (binding script contract), [GAP_REGISTER.md](GAP_REGISTER.md) (build plan), and the per-stage pages in [`workflows/factory-stages/`](../../workflows/factory-stages/README.md).

Where this page and `scripts/factory/stages.yaml` differ, `stages.yaml` wins. Where it and `INTERFACES.md` differ, `INTERFACES.md` wins. Thresholds quoted here are proposals from [`policies/factory-thresholds.yaml`](../../policies/factory-thresholds.yaml), not sourced standards.

## Design stance

- Evidence is files and exit codes. A statement such as "tests pass" is not accepted; research names fabricated evidence as a failure mode ([R-C](../research/R-C-security-governance.md) section 5).
- A script that cannot run reports `skipped` (exit 3). Skipped is never a pass, and a skipped required layer fails the gate.
- Every loop has a cap. Reaching a cap opens an escalation that only a human can resolve.
- Reviews and approvals are bound to the sha256 of the exact bytes reviewed. An edit afterwards makes them `STALE`.
- Reviewers are separate, read-only subagents; the author never approves its own work.

## Architecture

```mermaid
flowchart TD
    user["Human: requester and approver"]
    session["Orchestrating Claude Code session"]
    skills["Skills: eos-init, eos-spec, eos-adr, eos-build-loop, eos-review, eos-validate, eos-ship, eos-approve, eos-incident"]
    agents["Read-only reviewer agents: goldfish and elephant personas"]
    runner["run.py: stage table, run-state.json, caps"]
    gate["Gate and lints: run.sh, design-gate.sh, verdict.py, ship-check.sh"]
    loops["Capped loops: build-fix-loop.sh, spec-review-loop.sh"]
    files["Project files under docs/eos"]
    audit["Audit log: observability/audit, hash chained"]
    esc["escalations.jsonl and approvals.jsonl"]

    user -->|request and approvals| session
    session -->|invokes| skills
    skills -->|dispatch with artifact path only| agents
    agents -->|reply text| skills
    skills -->|pipe reply to verdict.py write| gate
    skills -->|write artifacts| files
    session -->|advance, check, resume| runner
    runner -->|runs exit commands| gate
    runner -->|writes only| files
    loops -->|exit 10 to 15| esc
    gate -->|reads| files
    gate -->|reads| esc
    esc -->|human resolves via eos-approve| user
    agents -.->|SubagentStop event| audit
    gate -->|reads attestation| audit
```

`run.py` is the only writer of `docs/eos/run-state.json`. `approve.py` is the only writer of `docs/eos/security/approvals.jsonl`, and only the `eos-approve` skill runs it. `verdict.py write` is the only writer of `docs/eos/verdicts/*.json`.

## Stage map

Stage ids match `scripts/eos-status.sh` and `scripts/factory/stages.yaml`. The exit commands below are summarised; the exact command lines are in [`workflows/factory-stages/README.md`](../../workflows/factory-stages/README.md).

| # | Stage | Who or what runs it | Who checks it | Exit criterion (all must pass) |
|---|---|---|---|---|
| 1 | requirements | skill `eos-init` | agent `prd-goldfish` (goldfish) | `prd_lint.py`; goldfish verdict on `PRD.md` |
| 2 | design | skill `eos-spec` (plus `eos-threat-model`, `eos-test-design`) | lints only | `design-gate.sh --no-verdict` |
| 3 | design review | `spec-review-loop.sh` | agents `design-goldfish`, `design-elephant` | `design-gate.sh` (lints plus both verdicts) |
| 4 | adr | skill `eos-adr` | `design-goldfish`; human accepts each ADR | `adr_lint.py`; `approvals-check.py --scope adr:<n>` per accepted ADR |
| 5 | tasks | skill `eos-build-loop` (planning) | lints only | `tasks_lint.py`; `trace.py --tasks` |
| 6 | build | skill `eos-build-loop`, `build-fix-loop.sh` | gate steps | `guard-tests.sh`; `run.sh --quick` |
| 7 | qa gate | `gate/run.sh` | none (deterministic) | report `overall` starts with `pass`, no required layer skipped |
| 8 | review | skill `eos-review` | agents `code-goldfish`, `design-elephant` | `findings_lint.py`; goldfish verdict on `review-findings.md` |
| 9 | validate | skill `eos-validate` | agent `plan-goldfish` | `validation.md` exists; `waiver-check.py` |
| 10 | ship | skills `eos-ship`, `eos-approve` | human approval bound to commit | `ship-check.sh` |
| 11 | monitor | skills `eos-ship`, `eos-incident` | `postmortem.py` | postmortem lint, or a "no incident" line in `ship-report.md` |
| 12 | retro | `metrics/dora.py` | none | `retro.md` exists; `dora.py` exits 0 |

Other agents referenced by the skills: `threat-modeler` (verdict role `threat`) and `sre-reviewer` (role `sre`). The 15 older persona files under `.claude/agents/` are exempt from frontmatter checks through `legacy_agents` in the thresholds file.

Fix lane (`run.py init --lane fix`): stages 1 to 4 are recorded `skipped_by_lane` unless `features.json` has a task with `needs_adr: true`, in which case stage 4 runs. Stages 9, 11 and 12 are optional and recorded `skipped_by_lane` with a reason.

## Artifact map

All paths are relative to the project's `docs/eos/` unless stated. "Writer" is the only thing allowed to create or edit the file.

| Artifact | Stage | Writer | Read by |
|---|---|---|---|
| `PRD.md`, `project.yaml` | 1 | `eos-init` | `prd_lint.py`, `nfr_lint.py`, profile selection |
| `design.md`, `test-plan.md`, `slo.md`, `glossary.md` | 2 | `eos-spec` | `design_lint.py`, `nfr_lint.py`, `trace.py` |
| `threat-model.md` | 2 | `eos-threat-model` | `threat_lint.py` |
| `verdicts/<artifact>.<role>.<round>.json` | 1, 3, 4, 8 | `verdict.py write` only | `verdict.py check`, `ship-check.sh` |
| `goldfish-review.md` | 3 | `verdict.py render` (generated view, not a source) | `eos-status.sh` |
| `adr/ADR-*.md` | 4 | `eos-adr` | `adr_lint.py` |
| `features.json` | 5 | `eos-build-loop` | `tasks_lint.py`, `guard-tests.sh`, `trace.py` |
| `build-log.md` | 6 | `eos-build-loop` | humans; never a hashed review input |
| `gate-report.json` | 7 | `gate/run.sh` | `run.py` stage 7, `ship-check.sh` |
| `review-findings.md` | 8 | `eos-review` | `findings_lint.py`, goldfish verdict |
| `validation.md` | 9 | `eos-validate` | `run.py` stage 9 |
| `ship-report.md`, `flags.json`, `verification.md` | 10, 11 | `eos-ship` | `ship-check.sh`, `flag-audit.sh` |
| `postmortem.md`, `postmortems/` | 11 | `eos-incident` | `postmortem.py`, `dora.py` |
| `retro.md` | 12 | `eos-ship` | `run.py` stage 12 |
| `security/approvals.jsonl` | 4, 10, any | `approve.py` via `eos-approve` | `approvals-check.py` |
| `security/waivers.jsonl` | any | human via review | `waiver-check.py` |
| `escalations.jsonl` | any | `escalate.py` | `run.py advance`, `approvals-check.py`, `ship-check.sh` |
| `run-state.json` | all | `run.py` only | `run.py` |
| `.spec-loop.state` | 3 | `spec-review-loop.sh` | the same script |
| `observability/audit/*.jsonl` (project root) | all | `audit_event.py`, `subagent_stop.py` | `verdict.py` (attestation), `build-fix-loop.sh` (cost) |

Schemas for the structured files are in [`schemas/`](../../schemas/): `verdict`, `approval`, `waiver`, `escalation`, `run-state`, `features`, `review-findings`, `threat-model`, `audit-event`, `project`, `lint-result`.

## Policies map

Each policy in [`policies/`](../../policies/) numbers its rules `<POLICY>-R<n>`. The "Enforced by" column is taken from the enforcement tables in the policy files; rules marked manual have no script. This table lists the rules a gate or hook acts on; read the policy for the full set.

| Rule IDs | Policy | Enforced by |
|---|---|---|
| REQ-R1 to R5, R7 | [requirements-policy](../../policies/requirements-policy.md) | `prd_lint.py` (R1 to R5), `trace.py` (R1 trace), `threat_lint.py` (R7); R6 is skill guidance in `eos-init` |
| NFR-R1 to R6 | [nfr-slo-policy](../../policies/nfr-slo-policy.md) | `nfr_lint.py` (R1, R2, R3, R5, R6), `trace.py` (R4) |
| ARCH-R2 to R7 | [architecture-policy](../../policies/architecture-policy.md) | `adr_lint.py` (R2, R3), `verdict.py` (R4), `design_lint.py` (R5, R7), `design-gate.sh` (R6) |
| DREV-R1 to R8 | [design-review-policy](../../policies/design-review-policy.md) | `design-gate.sh` (R1), `verdict.py` and agent frontmatter (R2, R3), `spec-review-loop.sh` (R6), `threat_lint.py` (R7), `approvals-check.py` (R8) |
| TEST-R1 to R7 | [testing-policy](../../policies/testing-policy.md) | `trace.py`, `40-red-green.sh`, `guard-tests.sh`, `50-mutation.sh`, `41-flake.sh` |
| FLAKY-R1, R3, R4, R6 | [flaky-test-policy](../../policies/flaky-test-policy.md) | `41-flake.sh` (R1, R3, R4), `waiver-check.py` (R4 expiry), `guard-tests.sh` (R6) |
| SEC-R1, R6 to R8 | [security-policy](../../policies/security-policy.md) | `63-history-secrets.sh` (R1), `permissions_lint.py` (R6), `adr_lint.py` and `approvals-check.py` (R7), `run.sh` (R8) |
| SSDLC-R1 to R12 | [secure-sdlc-policy](../../policies/secure-sdlc-policy.md) | `design-gate.sh`, `threat_lint.py`, `run.sh`, `verdict.py`, `ship-check.sh`, `10-gate-integrity.sh`, `audit_event.py` |
| AGENT-PERM-R1 to R10 | [agent-permissions](../../policies/agent-permissions.md) | `permissions_lint.py`, `agents_lint.py`, `config_change.py`, `pretool_guard.py` |
| MCP-R1 to R8 | [mcp-and-tool-governance-policy](../../policies/mcp-and-tool-governance-policy.md) | `schemas.py`, `permissions_lint.py`, `agents_lint.py`, `config_change.py` |
| SUPPLY-R1 to R6 | [supply-chain-policy](../../policies/supply-chain-policy.md) | `deps-check.sh`, `30-deps.sh`, `62-sca.sh`, `64-licence.sh`, `65-sbom.sh` |
| DEP-R3, R4 | [dependency-policy](../../policies/dependency-policy.md) | `deps-check.sh`, `62-sca.sh`, `waiver-check.py` |
| CI-R1 to R7 | [ci-hardening](../../policies/ci-hardening.md) | `workflow-lint.sh`, `10-gate-integrity.sh`, `rulesets.py`, `security.yml`, CODEOWNERS |
| BRANCH-R5, R6 | [branch-protection](../../policies/branch-protection.md) | `10-gate-integrity.sh`, `rulesets.py` |
| WAIVER-R1 to R5, R7 | [exceptions-and-waivers-policy](../../policies/exceptions-and-waivers-policy.md) | `waiver-check.py`, `policies_lint.py`, `approvals-check.py`, `run.sh` |
| BUDGET-R1 to R5 | [budget-and-cost-policy](../../policies/budget-and-cost-policy.md) | `build-fix-loop.sh`, `spec-review-loop.sh`, `run.py`, `escalate.py`, `stop_gate.py`, `audit_event.py` |
| RET-R1, R4; DATA-R2, R5; AIGOV-R3 to R5, R8 | [data-retention](../../policies/data-retention.md), [data-handling-policy](../../policies/data-handling-policy.md), [ai-governance-policy](../../policies/ai-governance-policy.md) | `audit_event.py`, `63-history-secrets.sh`, `approvals-check.py`, `verdict.py` |
| PD-R1, R2, R4 to R8 | [progressive-delivery](../../policies/progressive-delivery.md) | `ship-check.sh` (R1, R2), `flag-audit.sh` (R4), `approvals-check.py` (R5), `bump-check.sh` (R6, R7), `changelog.py` (R8) |
| MIG-R1, R2, R5, R8 | [migration-safety](../../policies/migration-safety.md) | `migrations.py` (R1, R2, R5), `approvals-check.py` (R8) |
| INC-R3, R5, R6 | [incident-policy](../../policies/incident-policy.md) | `approvals-check.py` (R3), `postmortem.py` (R5, R6) |

Rules not in this table, and any marked manual in the policy, rely on review and are not mechanically enforced. Some policy files still label their enforcement rows `planned (G-nnn)` although the named script now exists; see [LIMITATIONS.md](LIMITATIONS.md). `policies_lint.py` checks that each policy has rule IDs and that a waiver names an existing waivable rule.

## Loops and caps

| Loop | Script | Cap (default) | On cap |
|---|---|---|---|
| Spec and ADR review | `spec-review-loop.sh`, `verdict.py check` | `review_max_rounds` 3 rounds per role | exit 10, escalation `review_rounds` |
| Build and fix | `build-fix-loop.sh` | `loop_max_iterations` 5 | exit 10 `loop_cap` |
| Same failure twice | `build-fix-loop.sh` | fingerprint repeat | exit 11 `repeat_failure` |
| No change between failures | `build-fix-loop.sh` | unchanged tree | exit 12 `no_progress` |
| Wall clock | `build-fix-loop.sh`, `run.py` | `max_seconds` 3600 per run; `loop_max_seconds` 1800 per task loop in `eos-build-loop` | exit 13 `wall_clock` |
| Cost | `build-fix-loop.sh`, `run.py` | `max_cost_usd` 5, summed from `cost_usd` on audit events with the run id; only `fresh-review.sh` records cost today, and the loop warns when no event carries one | exit 14 `cost` |
| Oscillation | `build-fix-loop.sh` | any earlier fingerprint seen again (A, B, A) | exit 15 `oscillation` |
| Stop hook | `stop_gate.py` (opt-in) | `loop_max_iterations` blocks per session | allows the stop and logs `stop_gate_cap` |

All numeric values come from `load_thresholds()` and can be overridden under `thresholds:` or `budget:` in `project.yaml`. They are proposals. Using `--reset` to escape a cap emits an audit event `loop_reset`; it is a violation to audit, not a fix.

## Escalation and human approval points

An escalation is a line in `docs/eos/escalations.jsonl` with reason `loop_cap`, `repeat_failure`, `no_progress`, `wall_clock`, `cost`, `oscillation`, `review_rounds` or `manual`. While one is open, `run.py advance`, `approvals-check.py --scope ship` and `ship-check.sh` all refuse. Resolution is a human act: the human states the approval in conversation, the `eos-approve` skill records a `scope: escalation:<id>` approval, then `escalate.py resolve --id ESC-n` appends the resolving line.

Human approval points are exactly these six ([`policies/ai-governance-policy.md`](../../policies/ai-governance-policy.md) AIGOV-R3, DREV-R8):

| Approval | Scope in `approvals.jsonl` | Checked by |
|---|---|---|
| ADR accept | `adr:<n>` | `approvals-check.py`, stage 4 |
| Ship | `ship`, bound to the commit and the hash of `ship-report.md` | `ship-check.sh`, stage 10 |
| Gate change | `gate-change`, bound to the diff hash | `10-gate-integrity.sh` |
| Escalation resolve | `escalation:<id>` | `escalate.py resolve` |
| Waiver approver | `waiver:<id>` | `waiver-check.py` |
| Permission-config change | `permission-change` | `config_change.py` hook |

Beyond those, the product owner accepts PRD scope in conversation (stage 1) and the human signs off the design after the approving verdicts (stage 3); neither is a machine record.

## Profiles: lite, standard, strict

The profile is derived from `project.yaml`: `strict` if `risk_tier: high`; `lite` if `size: small` and `risk_tier: low`; otherwise `standard`. `design-gate.sh` and `run.sh` read it unless `--profile` is given. Profiles scale depth and never remove a stage.

| | lite | standard | strict |
|---|---|---|---|
| `design_lint`, `nfr_lint`, `threat_lint` | skipped | run | run |
| Mutation step | skipped | advisory | required |
| Minimum verdict attestation | none | none | `audit` (a `self-asserted` verdict gives `UNATTESTED`) |

Source: `profiles:` in [`policies/factory-thresholds.yaml`](../../policies/factory-thresholds.yaml) and INTERFACES section 8. Only the profile selection rule and these three rows are specified; which projects should use which tier is a decision for the team (SSDLC-R1).

## Adopt in an existing repository

The plugin does not import an existing codebase or documents. Brownfield onboarding is listed as a non-goal in the [gap register](GAP_REGISTER.md) section 5, so adoption is manual and incremental.

1. Install the plugin (README, "Install"): `/plugin marketplace add RijulBhardwaj/engineering-operating-system`, then `/plugin install engineering-os@eos`.
2. Make sure the repository is a git repository with a resolvable base (`origin/HEAD` or `HEAD~1`); guard steps skip without one and `run.py` fails closed on an unresolvable base.
3. Create `docs/eos/project.yaml` with at least `size`, `risk_tier`, `ui` and `team` (the `eos-init` skill writes it). Optionally set `gate.required_layers`, `gate.commands`, `budget` and `thresholds` (INTERFACES section 4).
4. For a bug fix or small change, run `python3 <plugin>/scripts/factory/run.py init --lane fix`. For a feature, run `/engineering-os:eos-init "<idea>"` and then `run.py init`.
5. Add project-local gate steps in `.eos/steps.d/NN-<layer>.sh` for checks specific to your stack. Steps add to the plugin steps and cannot shadow them.
6. Outside the plugin, set up what it cannot do for you: branch protection or a ruleset on the default branch, and CODEOWNERS entries for `docs/eos/security/`, workflows and gate scripts (CI-R5, CI-R7). The plugin's own examples are in `.github/rulesets/main.json` and `.github/CODEOWNERS`.
7. Optionally enable the enforcement hooks by copying blocks from `hooks/enforce.hooks.example.json` into the project's `.claude/settings.json` ([hooks/README.md](../../hooks/README.md)).

## Extend the factory

| To add | Do this | Checked by |
|---|---|---|
| A gate step | Add an executable `scripts/gate/steps.d/NN-<layer>.sh` (plugin) or `.eos/steps.d/NN-<layer>.sh` (project). It reads `EOS_PROJECT_DIR`, `EOS_BASE_REF`, `EOS_STEP_OUT` and writes `{status, detail}` there; exit 0 passed, 1 failed, 3 skipped. Add the layer to `gate.required_layers` to make a skip fail. | `tests/test_gate*.py` patterns |
| A lint | Follow `scripts/validate/_common.py`: `parser(..., project=True)`, `Report.finding`, exit 0/1/2/3, optional `--json`. Wire it into `scripts/gate/design-gate.sh` or `scripts/validate/all.sh`. | `lint-result.schema.json` |
| A policy | New file under `policies/` with `<POLICY>-R<n>` rule IDs and an enforcement column. | `policies_lint.py`, `tests/test_policy_ids.py` |
| A reviewer agent | `.claude/agents/<name>.md` with frontmatter `tools: Read, Grep, Glob`, listed in `.claude-plugin/plugin.json`; map it to a role in `role_agents` in `stages.yaml`. | `agents_lint.py --require-readonly`, `tests/test_w3_agents.py` |
| A skill | `skills/<name>/SKILL.md` that calls scripts rather than describing checks in prose. | `skills_lint.py` |
| A stage entry or exit command | Edit `scripts/factory/stages.yaml`, then the stage page in `workflows/factory-stages/README.md`. | `tests/test_w3_workflows.py` expects each exit string on the stage page |

Changing counts (skills, agents, policies, templates, schemas, workflows) changes `docs/generated/COUNTS.md`; regenerate with `scripts/validate/counts.py`.

## Worked example and evals

- [`examples/factory-demo/`](../../examples/factory-demo/README.md): a recorded request-to-ship example. Reviewer replies in it are recorded text, not live model output (see its README and [LIMITATIONS.md](LIMITATIONS.md)).

- [`evals/`](../../evals/README.md): eval cases for `claude plugin eval`; which have been run is stated in that README and in [LIMITATIONS.md](LIMITATIONS.md).
