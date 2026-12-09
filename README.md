<div align="center">

<h1><img src="assets/mascot.svg" width="120" align="absmiddle" alt="Mascot: a robot foreman with a hard hat and clipboard"> Engineering Operating System</h1>

<p><b>A Claude Code plugin that runs software work through a staged, auditable lifecycle: requirements, design, independent review, test-first build, QA gate, human-approved ship.</b></p>

<p>
<a href="https://github.com/RijulBhardwaj/engineering-operating-system/actions/workflows/validate.yml"><img src="https://github.com/RijulBhardwaj/engineering-operating-system/actions/workflows/validate.yml/badge.svg" alt="validate workflow status"></a>
<a href="https://github.com/RijulBhardwaj/engineering-operating-system/actions/workflows/security.yml"><img src="https://github.com/RijulBhardwaj/engineering-operating-system/actions/workflows/security.yml/badge.svg" alt="security workflow status"></a>
<a href="https://github.com/RijulBhardwaj/engineering-operating-system/releases/latest"><img src="https://img.shields.io/github/v/release/RijulBhardwaj/engineering-operating-system" alt="latest release"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license"></a>
</p>

</div>

`engineering-os` is a Claude Code plugin that works as a 12-stage software factory. A stage runner records state and refuses to advance until the stage's exit checks pass. Reviews are hash-bound verdicts from fresh "goldfish" reviewers, human approvals are written to a file, and every loop has a cap. Every stage writes a file you can inspect. Nothing it does depends on a particular machine, account or global `CLAUDE.md`.

It is for engineers and teams who want Claude to build software the way a disciplined team would, with evidence at each step instead of claims in chat.

## What it is for

| Use case | What you run | What you get |
|---|---|---|
| See where a project stands | `eos` | The current stage and the next action, read from `docs/eos/` |
| Start a feature or a new project properly | `eos-init`, then `eos-spec` | A PRD, a design doc and a cold goldfish review before any code |
| Make an architecture or technology choice | `eos-adr` | Compared alternatives and a recorded decision (ADR) |
| Model threats before building | `eos-threat-model` | A STRIDE threat model, linted, for designs that touch auth, personal data, payments or a new trust boundary |
| Design the tests before the code | `eos-test-design` | Required test types per task, property and contract tests, a flaky-test quarantine procedure |
| Build with tests first, without endless retries | `eos-build-loop`, `eos-tdd` | A task list traced to requirements and a fix loop capped at 5 iterations that ends at the QA gate |
| Change structure without changing behaviour | `eos-refactor` | Tests untouched, renames in separate commits, checked by the refactor and guard scripts |
| Debug a failure without guesswork | `eos-debug` | Reproduce, isolate and test one hypothesis at a time, then add a regression test |
| Get an independent review before merging | `eos-review` | Separate reviewers plus an adversarial verifier, with findings in a file |
| Prove a claim before saying "done" | `eos-verify` | The real check run, with its output |
| Record a human decision | `eos-approve` | An approval (ship, ADR, escalation, waiver, gate or permission change) in `approvals.jsonl`, bound to a commit |
| Decide whether something is ready to ship | `eos-ship` | A ship report with the gate result, accepted risks, deploy and rollback steps |
| Run an incident | `eos-incident` | Declaration to a validated blameless postmortem |
| Check the whole system | `eos-validate` | The validation layers run and failures explained |

## Download and install

Pick one. The plugin is the full version; the skill zip is for places that take a single skill.

| You use | Get it | What you get |
|---|---|---|
| **Claude Code** (recommended) | `/plugin marketplace add RijulBhardwaj/engineering-operating-system`<br>`/plugin install engineering-os@eos` | 16 skills, 36 agents, default hooks, policies, scripts |
| **Claude Code, offline** | [`engineering-os-plugin-1.2.0.zip`](https://github.com/RijulBhardwaj/engineering-operating-system/releases/download/v1.2.0/engineering-os-plugin-1.2.0.zip) ([all releases](https://github.com/RijulBhardwaj/engineering-operating-system/releases)), unzip, then `claude --plugin-dir ./engineering-os` | Same as above, from a file |
| **Claude apps** (claude.ai, desktop) | [`engineering-os-skill-1.2.0.zip`](https://github.com/RijulBhardwaj/engineering-operating-system/releases/download/v1.2.0/engineering-os-skill-1.2.0.zip) ([all releases](https://github.com/RijulBhardwaj/engineering-operating-system/releases)), then upload it under Settings > Capabilities > Skills | One `engineering-os` skill: stage guides covering the 12 stages, policies, agent briefs as reference files, and the gate and loop scripts. No hooks |
| **Claude Code, skill only** | Unzip the skill zip into `~/.claude/skills/` (or a project's `.claude/skills/`) | Same single skill |

The current release is [v1.2.0](https://github.com/RijulBhardwaj/engineering-operating-system/releases/tag/v1.2.0). Each version tag runs the tests, then builds and attaches both zips. To build them from a checkout instead:

```bash
# writes dist/engineering-os-skill-<version>.zip and dist/engineering-os-plugin-<version>.zip
bash scripts/package/build.sh
```

After installing the plugin, skills run as `/engineering-os:<skill>`. The standalone skill triggers on requests such as "write a PRD", "review this plan before I build it" or "is this ready to ship".

## Prerequisites

- Claude Code with plugin support.
- `bash` and Python 3.9+ on PATH (hooks and scripts). On Windows, Claude Code runs hooks in Git Bash; the hook runner also tries `python` and `py -3`. Hooks fail open if no Python is found.
- `git` for the gate's freshness fingerprint.
- Optional, used when present and reported as skipped when absent: `ruff`, `pytest`, `shellcheck`, `gitleaks`, `pip-audit`, `osv-scanner`, `npm`, `semgrep` (with a local config), `bandit`, `mypy`/`tsc`, `mutmut`, `syft`, `gh`.
- To run this repo's own tests: `python3 -m pip install -r tests/requirements.txt`.

## 60-second quickstart

In any project directory, inside Claude Code:

1. `/engineering-os:eos` shows which of the 12 stages the project is in and what to do next. It reads `docs/eos/` and changes nothing.
2. `/engineering-os:eos-init "add CSV export to the report page"` runs discovery and writes `docs/eos/PRD.md`.
3. Continue with the skill the router names: `eos-spec`, `eos-adr`, `eos-build-loop`, `eos-review`, `eos-ship`.

The same status check works without Claude: `bash scripts/eos-status.sh <project-dir>`. To try the scripts offline, `examples/sample-app/` is a small Python app with one seeded bug.

## How a run works

`scripts/factory/run.py` is the stage runner. The orchestrating Claude session does the work of each stage (the skill and agents in the "Runs" column); the runner only checks the stage's exit conditions from `scripts/factory/stages.yaml` and records state in `docs/eos/run-state.json`. A missing check script fails the stage closed.

| # | Stage | Runs | Artifact under `docs/eos/` |
|---|---|---|---|
| 1 | Requirements | `eos-init`, `prd-goldfish` | `PRD.md` (EARS criteria, `REQ-n` ids) |
| 2 | Design | `eos-spec` | `design.md`, `test-plan.md` |
| 3 | Design review | `spec-review-loop.sh`, `design-goldfish`, `design-elephant` | verdicts in `verdicts/` |
| 4 | ADR | `eos-adr`, human accept | `adr/ADR-*.md`, approvals |
| 5 | Tasks | `eos-build-loop` (planning) | `features.json` (tasks traced to `REQ-n`) |
| 6 | Build | `eos-build-loop`, `build-fix-loop.sh` | code, tests, `build-log.md` |
| 7 | QA gate | `scripts/gate/run.sh` | `gate-report.json` |
| 8 | Review | `eos-review`, `code-goldfish`, `design-elephant` | `review-findings.md`, verdicts |
| 9 | Validate | `eos-validate`, `plan-goldfish` | `validation.md`, waiver check |
| 10 | Ship | `eos-ship`, `eos-approve`, human approval | `ship-report.md`, `SETUP_AND_RUN.md` |
| 11 | Monitor | `eos-ship`, `eos-incident` | `postmortem.md`, or "no incident" in the ship report |
| 12 | Retro | `metrics/dora.py` | `retro.md` |

A `fix` lane skips stages 1-4 (stage 4 stays when a task has `needs_adr: true`) and makes 9, 11 and 12 optional with a recorded reason.

**Runner commands** (`python3 scripts/factory/run.py <cmd> [--root DIR] [--docs DIR] [--json]`):

| Command | Does |
|---|---|
| `init [--lane feature\|fix] [--profile P]` | Creates `run-state.json` |
| `status` | Stage, status, next action and open escalations |
| `enter --stage N` | Checks the predecessor passed and its exit commands pass now |
| `check [--stage N]` | Runs the stage's exit commands; no state change |
| `advance` | Checks caps, exit commands and escalations, then marks the stage passed |
| `resume [--accept-tree]` | Refuses (`TREE_CHANGED`) if the tree changed under an in-progress stage |
| `caps [--add-round] [--add-iteration]` | Records a review round or build iteration and evaluates the caps |
| `escalate`, `resolve` | Opens an escalation; resolving it needs a human approval record |
| `walk --walk FILE --dry-run` | Replays recorded stage outputs offline |

**Verdicts.** `scripts/gate/verdict.py write` stores a reviewer's verdict bound to the artifact's content hash; identity comes from the audit log, not from an argument. `verdict.py check --require goldfish,elephant` fails when the artifact changed after the review. Goldfish reviews can run in a separate `claude -p` process with no memory (`scripts/goldfish/fresh-review.sh`), with the subagent as fallback. Design-stage checks are in `scripts/gate/design-gate.sh`.

**Approvals and waivers.** Only a human message can trigger `eos-approve`, which calls `scripts/gate/approve.py` to append a record (who, what, scope, commit). `approvals-check.py` verifies records for ADRs, escalations, gate changes and ship; `waiver-check.py` fails on expired or unapproved waivers (default maximum 90 days).

**Caps and escalation.** Limits live in [`policies/factory-thresholds.yaml`](policies/factory-thresholds.yaml): 3 review rounds, 5 build-fix iterations, a wall-clock cap and a cost cap per run. Hitting one opens an escalation (reasons include `loop_cap`, `repeat_failure`, `no_progress`, `wall_clock`, `cost`, `oscillation`, `review_rounds`) that blocks `advance` until a human resolves it. A defect is fixed at the stage that owns it, never patched at a later layer.

```mermaid
flowchart TB
  subgraph PLAN["Plan"]
    direction LR
    S1["1 Requirements"] --> S2["2 Design"] --> S3{"3 Design<br/>review"} --> S4["4 ADR"] --> S5["5 Tasks"]
  end
  subgraph BUILD["Build"]
    direction LR
    S6["6 Build,<br/>test first"] --> S7{"7 QA gate"}
  end
  subgraph SHIP["Ship"]
    direction LR
    S8{"8 Review"} --> S9["9 Validate"] --> S10["10 Ship<br/>(human approves)"] --> S11["11 Monitor"] --> S12["12 Retro"]
  end
  PLAN --> BUILD --> SHIP
```

Full stage tables, interfaces and loop-backs: [`workflows/end-to-end-development/`](workflows/end-to-end-development/README.md), [`docs/factory/INTERFACES.md`](docs/factory/INTERFACES.md) and [`docs/STAGES.md`](docs/STAGES.md) (comparison with Spec Kit, superpowers, Kiro, Trail of Bits and Anthropic's plugins). Only a typo, a one-line fix or a mechanical rename skips the pipeline.

## Elephant and goldfish reviewers

A goldfish gets one artifact and a rubric and nothing else: no history, no author summary. An elephant also sees the project record: the PRD, accepted ADRs and a memory file. The goldfish answers whether the artifact is correct on its face; the elephant answers whether it is consistent with what was already decided. Both are read-only agents, and the verdict is a file written by `verdict.py write`, which computes the hashes itself. Editing the artifact afterwards makes the verdict `STALE`. Details, what each reviewer catches and where the pattern stops working: [`docs/factory/ELEPHANT_GOLDFISH.md`](docs/factory/ELEPHANT_GOLDFISH.md).

## Profiles

The profile comes from `project.yaml`: `strict` if `risk_tier: high`; `lite` if `size: small` and `risk_tier: low`; otherwise `standard`. Profiles scale how deep the design gate and QA gate go and never remove a stage. Which projects should use which tier is a decision for the team. See [`docs/factory/FACTORY.md`](docs/factory/FACTORY.md) (Profiles) and `profiles:` in [`policies/factory-thresholds.yaml`](policies/factory-thresholds.yaml); the thresholds are proposals, not sourced standards.

## Enforcement

Skills are prompts; hooks and scripts are what enforce things. Details and limits: [`hooks/README.md`](hooks/README.md). All hooks fail open.

| Hook | State | Behaviour |
|---|---|---|
| `SessionStart` | on (`hooks/hooks.json`) | Prints stage status and `policies/DIGEST.md` in EOS projects |
| `PreToolUse` Bash, `guard_bash.py` | on | Denies force-push, `--no-verify`, `reset --hard` on main and `rm -rf` of root, home or the working directory; asks before merges, pushes to main, deploys and publishes |
| `Stop`, `stop_gate.py` | on at stage 5+ | Blocks finishing once when the saved gate report is missing, failing or stale (opt out with `enforce_gate: false`) |
| `enforce.hooks.example.json` | opt-in | `pretool_guard.py` (protected paths, secrets), `config_change.py` (permission changes need an approval), `stop_gate_rerun.py` (re-runs the quick gate), `subagent_stop.py` (reviewer attestation) |
| `audit-event.hooks.example.json` | opt-in | Hash-chained audit events after tool use |

## QA gate

`bash scripts/gate/run.sh <project>` detects the stack and runs lint, tests, dependency audit, SAST and a secret scan, then every plug-in step in `scripts/gate/steps.d/` (and the project's own `.eos/steps.d/`). It writes `gate-report.json` with `overall`, `complete`, `skipped` and a `source_fingerprint`. A missing tool is reported as skipped and marks the report incomplete.

| Step | Checks |
|---|---|
| `10-gate-integrity` | Changes to gate scripts, workflows or linter config need a `gate-change` approval |
| `20-guard` | Tests are not weakened, deleted or skipped against the base ref |
| `30-deps` | New dependencies against the dependency policy |
| `40-red-green` | Each new test fails on the base ref and passes now |
| `41-flake` | New tests rerun; inconsistent results fail |
| `50-mutation` | Diff-scoped mutation score (needs `mutmut` or a configured command) |
| `60-types` | `mypy` or `tsc` when configured |
| `61-sast` | `semgrep` with a local config (`.semgrep.yml`, `.semgrep/` or `EOS_SEMGREP_CONFIG`), else `bandit` for Python |
| `62-sca` | `osv-scanner`, else `pip-audit`, else `npm audit` (high and critical); offline is reported as skipped |
| `63-history-secrets` | Secret scan over full git history (`gitleaks`, else a regex fallback) |
| `64-licence` | Licences against an allowlist |
| `65-sbom` | CycloneDX SBOM via `syft` |

Related scripts: `scripts/release/` (`bump-check.sh`, `flag-audit.sh`, `ship-check.sh`), `scripts/metrics/` (`dora.py`, `factory.py`), `scripts/loops/` (`spec-review-loop.sh`, `build-fix-loop.sh`), `scripts/validate/trace.py` and `trace_tests.py` (REQ -> task -> test).

## Worked example

[`examples/factory-demo/`](examples/factory-demo/README.md) walks the sample app through all 12 stages with `run.py walk --dry-run`. Reviewer replies and documents are recorded inputs, so no model is called; the checks, hashes, verdict files, approvals and gate are real script runs. The outputs below are copied from [`examples/factory-demo/recorded/outputs/`](examples/factory-demo/recorded/outputs/):

```text
$ python3 scripts/factory/run.py walk --walk examples/factory-demo/walk.json --dry-run --keep
run-<id> initialised, stage 1
stage 1 passed; stage 2 in progress
...
stage 11 passed; stage 12 in progress
stage 12 passed; run complete
walk passed at stage 12 (passed); result: <workdir>/walk-result.json

$ bash scripts/release/ship-check.sh --root <workdir> --commit approved
PASS ship-check: 11 item(s) checked
(exit 0)

$ verdict.py list --artifact docs/eos/design.md
goldfish	1	APPROVED	docs/eos/verdicts/design.goldfish.1.json
elephant	1	APPROVED	docs/eos/verdicts/design.elephant.1.json
```

`--commit approved` takes the commit from the newest approval record. It stays valid after `approvals.jsonl` is committed, and fails if source, test or config files changed since the approval or the approved artifact was edited.

The build/fix loop on the sample app ([`docs/examples/loop-run.txt`](docs/examples/loop-run.txt), excerpt): the gate fails on the seeded bug, a scripted patch is applied, the gate passes on iteration 2. The full gate report is [`docs/examples/gate-report.json`](docs/examples/gate-report.json).

```text
== build-fix-loop: iteration 1/5: python3 -m pytest -q
E       assert 3 == 2.5
1 failed, 4 passed in 0.02s
== applying fix-cmd
== build-fix-loop: iteration 2/5: python3 -m pytest -q
5 passed in 0.01s
== PASS on iteration 2
```

## Agents

36 agents in [`.claude/agents/`](.claude/agents/), each with least-privilege tools (none can spawn agents) and a model tier. Grouped by stage:

- **Requirements and design (1-4):** `requirements-analyst`, `spec-writer`, `software-architect`, `threat-modeler`, `codebase-explorer`.
- **Reviewers (goldfish and elephant):** `prd-goldfish`, `design-goldfish`, `design-elephant`, `plan-goldfish`, `code-goldfish`, `sre-reviewer`. Goldfish reviewers see an artifact cold; the elephant carries project context.
- **Tasks and build (5-7):** `task-planner`, `implementer`, `test-engineer`, `debugger`, `test-runner`, `backend-engineer`, `frontend-engineer`, `data-engineer`, `ai-ml-engineer`, `cloud-engineer`, `devops-engineer`.
- **Review and validation (8-9):** `code-reviewer`, `qa-engineer`, `security-engineer`, `adversarial-verifier`, `performance-engineer`, `dependency-auditor`, `quality-gatekeeper`.
- **Ship and after (10-12):** `release-manager`, `sre-engineer`, `retro-facilitator`, `technical-writer`, `failure-recovery`, `audit-evidence`.
- **Coordination:** `engineering-lead`.

Per-stage map with optional third-party companions and licences: [`docs/CATALOG.md`](docs/CATALOG.md) (data in `registry/factory-catalog.yaml`). Nothing third-party is vendored.

## Policies

32 generic policies in [`policies/`](policies/README.md) (index) cover model routing, context budget, delivery loops, definition of done, human approval, waivers, security, testing, supply chain, migrations, incidents and more. [`policies/DIGEST.md`](policies/DIGEST.md) is the one-page version printed at session start. Numeric limits are in [`policies/factory-thresholds.yaml`](policies/factory-thresholds.yaml).

## Validation

These checks validate this repository itself; run them from a clone (they are not in the zips). Run everything with `bash scripts/validate/all.sh` (`--json` for machine output, `--skip LAYER` to omit one). It has 11 layers; the last five report SKIP when their input is absent.

| Layer | Checks |
|---|---|
| schemas | Registry, project and plugin JSON/YAML against `schemas/` |
| skills-lint | Frontmatter, name equals folder, trigger phrases, size, referenced files exist |
| links | Internal markdown links and image paths resolve |
| counts | The table below and `docs/generated/COUNTS.md` match the filesystem |
| vendored | Every vendored skill folder has a licence or notice entry |
| shell | `bash -n` on scripts, ShellCheck if installed |
| agents-lint | Agent frontmatter, plugin.json lists every agent, every catalog stage has agents and skills |
| policies-lint | Required policies exist and are within size limits, no owner- or machine-specific text |
| permissions-lint | Agent and hook permission settings |
| rulesets | `.github/rulesets/main.json` |
| project-docs | PRD, task, design, NFR, threat, ADR and trace lints over a project's `docs/eos/` |

Run the tests with `python3 -m pip install -r tests/requirements.txt` then `python3 -m pytest tests`. Previously recorded outputs are in [`docs/examples/`](docs/examples/validate-all.txt); rerun `all.sh` for current results.

## At a glance

<!-- counts:start -->
| Component | Count |
|---|---|
| Rules (`.claude/rules/`) | 13 |
| Agent personas (`.claude/agents/`) | 36 |
| Policies (`policies/`) | 32 |
| Templates (`templates/`, files) | 22 |
| Schemas (`schemas/`) | 15 |
| Skills (`skills/`) | 16 |
| Harness modules (`harness/`) | 20 |
| Workflows (`workflows/`) | 9 |
<!-- counts:end -->

## Repository layout

| Path | Purpose |
|---|---|
| [`skills/`](skills/), [`hooks/`](hooks/), [`.claude-plugin/`](.claude-plugin/) | The plugin: 16 skills, default hooks, manifests |
| [`.claude/agents/`](.claude/agents/) | The plugin agents (frontmatter: tools, model tier) |
| [`scripts/`](scripts/) | `factory/` runner, `gate/` gate and verdicts, `release/`, `metrics/`, `loops/`, `hooks/`, `validate/`, `goldfish/`, `package/` |
| [`policies/`](policies/README.md) | Generic policies, DIGEST and `factory-thresholds.yaml` |
| [`docs/`](docs/) | [STAGES](docs/STAGES.md), [CATALOG](docs/CATALOG.md), factory interfaces, examples, research notes |
| [`templates/`](templates/), [`schemas/`](schemas/), [`registry/`](registry/) | Templates, JSON schemas, registries and `factory-catalog.yaml` |
| [`tests/`](tests/), [`examples/`](examples/), [`evals/`](evals/) | Tests, sample app with a seeded bug, authored eval cases |
| [`packaging/skill/`](packaging/skill/SKILL.md) | Entry point of the standalone skill zip |
| [`workflows/`](workflows/), [`harness/`](harness/) | Stage docs; harness modules with honest status per module |

## Verified, not run, and limits

Verified offline (bash, python3, git and fixtures; no network, no model): the behaviour of every factory script on constructed inputs, covered by `python3 -m pytest -q tests` and `bash scripts/validate/all.sh`; the eval fixtures (`python3 scripts/evals/offline.py`); the recorded 12-stage demo walk; skill, agent and policy files as files (frontmatter, references, read-only reviewer tools).

Not run:

- No live Claude Code session has driven the skills end to end, so whether a model follows them is unverified. Skills are prompts and can be skipped; the scripts, validators and CI are what enforce things.
- `claude plugin eval` has not been run, so there are no eval pass rates. The eval cases are authored; only their mechanical fixtures run offline.
- Reviewer judgement quality is unmeasured. Reviewers share a model family, so a shared blind spot can pass all of them. Human sign-off on consequential changes stays with you.
- Hook behaviour inside Claude Code (payload field names, Stop and SubagentStop semantics) was not verified; verdict attestation falls back to `self-asserted` without the audit event.
- Third-party tool steps (gitleaks, mutation testing, SBOM, OSV) are tested for skip behaviour and assumed output formats only. No real application has shipped through the pipeline; the sample app exercises the loop and gate.

- Mutation testing, type checks, SBOM and other gate steps skip when their tool is absent, and the report then says it is incomplete. Performance budgets and live UI walkthroughs are procedures, not automated.
- Declared gaps and unbuilt items: [`FINAL_IMPLEMENTATION_REPORT.md`](FINAL_IMPLEMENTATION_REPORT.md), [`docs/factory/GAP_REGISTER.md`](docs/factory/GAP_REGISTER.md) and [`ROADMAP.md`](ROADMAP.md).

Full list: [`docs/factory/LIMITATIONS.md`](docs/factory/LIMITATIONS.md). Threats to the factory itself: [`docs/factory/THREAT_MODEL.md`](docs/factory/THREAT_MODEL.md).

Further reading: [factory overview](docs/factory/FACTORY.md), [operating runbook](docs/factory/OPERATING.md), [elephant and goldfish](docs/factory/ELEPHANT_GOLDFISH.md), [stage contracts](workflows/factory-stages/README.md), [evals](evals/README.md), [ADRs](docs/architecture/decisions/README.md).

## Maintainer notes

This repository is also its author's own engineering setup. These parts are not loaded by the plugin or the skill zip.

<details>
<summary>Owner overlay, bootstrap scripts and extra folders</summary>

| | Plugin | Bootstrap (`bootstrap/install.sh`) |
|---|---|---|
| For | Anyone, in any project | The repository owner's machines |
| Gets you | Skills, agents, hooks, scripts | Clone plus a reference line in your global `~/.claude/CLAUDE.md` |
| Needs | Claude Code | git, a clone, optional `gh` |
| Check | `claude plugin validate --strict .` | `bash bootstrap/doctor.sh` (`--plugin-mode` also checks the manifests) |

`doctor.sh` only reads. A missing `gh` login or an unlinked global `CLAUDE.md` is a WARN, not a failure. Windows: `bootstrap/*.ps1` mirror the bash scripts; the validators and loop scripts are bash plus Python and have no PowerShell wrappers yet ([ROADMAP.md](ROADMAP.md)).

The owner's own projects and profile (`projects/project-registry.yaml`, `knowledge/examples/`) are an example overlay. The plugin does not read them.

| Path | Purpose |
|---|---|
| [`.claude/rules/`](.claude/rules/) | The owner's own rules (not loaded by the plugin; `policies/` is the generic version) |
| [`bootstrap/`](bootstrap/) | Install, sync, doctor for the owner's machines |
| [`knowledge/`](knowledge/), [`observability/`](observability/), [`engineering/`](engineering/) | Owner's notes and records |

</details>

## Contributing and licence

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). Changes are tracked in [CHANGELOG.md](CHANGELOG.md). MIT licensed ([LICENSE](LICENSE)); vendored third-party skills keep their own licences ([THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).

<!-- ai-profile:start -->
## Author

Built by **Rijul Bhardwaj**, AI Engineer at Accion Labs (Bengaluru, India).

[Portfolio](https://personal-website.rijul-ec21.workers.dev/) · [GitHub](https://github.com/RijulBhardwaj) · [LinkedIn](https://www.linkedin.com/in/rijul-bhardwaj-22206629a)

To cite this project, use **Cite this repository** on the GitHub page (from `CITATION.cff`).
<!-- ai-profile:end -->
