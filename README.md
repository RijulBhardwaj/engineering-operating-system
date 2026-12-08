<div align="center">

<h1><img src="assets/mascot.svg" width="120" align="absmiddle" alt="Mascot: a robot foreman with a hard hat and clipboard"> Engineering Operating System</h1>

<p><b>An enterprise-style AI software factory, packaged as a Claude Code plugin: 12 stages, each with a file or a script exit code as its exit criterion.</b></p>

<p>
<a href="https://github.com/RijulBhardwaj/engineering-operating-system/actions/workflows/validate.yml"><img src="https://github.com/RijulBhardwaj/engineering-operating-system/actions/workflows/validate.yml/badge.svg" alt="validate workflow status"></a>
<a href="https://github.com/RijulBhardwaj/engineering-operating-system/actions/workflows/security.yml"><img src="https://github.com/RijulBhardwaj/engineering-operating-system/actions/workflows/security.yml/badge.svg" alt="security workflow status"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license"></a>
</p>

</div>

## What it is

`engineering-os` runs a change through requirements, design, review, build, QA gate, ship and retrospective. Skills and agent personas do the judgement work. Scripts under `scripts/` do the checking. A stage is done when its exit commands pass, not when a model says so: evidence is files and exit codes, a check that cannot run is `skipped` and never a pass, every loop has a cap, and reviews and approvals are bound to the sha256 of the exact bytes reviewed. Reviewers are separate read-only subagents, so the author never approves its own work.

Everything runs in the project checkout. Nothing is hosted, and nothing the plugin does depends on the owner's paths, accounts or global `CLAUDE.md`. Overview: [`docs/factory/FACTORY.md`](docs/factory/FACTORY.md). Operating runbook: [`docs/factory/OPERATING.md`](docs/factory/OPERATING.md).

## Install

```text
/plugin marketplace add RijulBhardwaj/engineering-operating-system
/plugin install engineering-os@eos
```

Skills then run as `/engineering-os:<skill>`. Requirements for the scripts: bash, git, `python3` with PyYAML and jsonschema (`python3 -m pip install -r tests/requirements.txt`). No network and no model is needed to run the validators, the gate or the demo walk.

## Quick start

In a project directory, inside Claude Code:

1. **Init.** `/engineering-os:eos` shows the current stage and the next step (read-only). `/engineering-os:eos-init "add CSV export to the report page"` runs discovery and writes `docs/eos/PRD.md` and `project.yaml`.
2. **Spec.** `/engineering-os:eos-spec` writes the design, test plan, SLOs and threat model, then dispatches goldfish and elephant reviewers. `/engineering-os:eos-adr` records an architecture decision; a human accepts it.
3. **Build loop.** `/engineering-os:eos-build-loop` splits tasks, implements them and runs the QA gate in a capped fix loop (`scripts/loops/build-fix-loop.sh`). Reaching a cap opens an escalation that only a human resolves.
4. **Review.** `/engineering-os:eos-review` runs the review council and writes `review-findings.md`; `/engineering-os:eos-validate` runs the validation layers.
5. **Ship.** `/engineering-os:eos-approve` records the human approval bound to a commit; `/engineering-os:eos-ship` checks readiness with `scripts/release/ship-check.sh`. `/engineering-os:eos-incident` handles a post-release incident.

The runner tracks where a run is: `python3 scripts/factory/run.py init|status|check|advance|resume`. Without Claude: `bash scripts/eos-status.sh <project-dir>`.

## The 12-stage map

Stage ids match `scripts/factory/stages.yaml`. Exact commands: [`workflows/factory-stages/`](workflows/factory-stages/README.md).

| # | Stage | Runs | Exit criterion (all must pass) |
|---|---|---|---|
| 1 | requirements | `eos-init`, `requirements-analyst` | `prd_lint.py`; goldfish verdict on `PRD.md` |
| 2 | design | `eos-spec` | `design-gate.sh --no-verdict` |
| 3 | design review | `spec-review-loop.sh`, `design-goldfish`, `design-elephant` | `design-gate.sh` (lints plus both verdicts) |
| 4 | adr | `eos-adr`, human accepts | `adr_lint.py`; `approvals-check.py` per accepted ADR |
| 5 | tasks | `eos-build-loop` (planning) | `tasks_lint.py`; `trace.py` |
| 6 | build | `eos-build-loop`, `build-fix-loop.sh` | `guard-tests.sh`; `run.sh --quick` |
| 7 | qa gate | `gate/run.sh` | `gate-report.json` overall passes |
| 8 | review | `eos-review`, `code-goldfish`, `design-elephant` | `findings_lint.py`; goldfish verdict |
| 9 | validate | `eos-validate`, `plan-goldfish` | `validation.md`; `waiver-check.py` |
| 10 | ship | `eos-ship`, `eos-approve` | `ship-check.sh` (human approval bound to commit) |
| 11 | monitor | `eos-ship`, `eos-incident` | `postmortem.py`, or a "no incident" line in `ship-report.md` |
| 12 | retro | `metrics/dora.py` | `retro.md`; `dora.py` exits 0 |

A defect returns to the stage that owns it. A fix lane (`run.py init --lane fix`) skips stages 1 to 4 unless a task needs an ADR, and marks 9, 11 and 12 optional with a recorded reason. Only a typo, a one-line fix or a mechanical rename skips the pipeline.

## Elephant and goldfish reviewers

A goldfish gets one artifact and a rubric and nothing else: no history, no author summary. An elephant also sees the project record: the PRD, accepted ADRs and a memory file. The goldfish answers whether the artifact is correct on its face; the elephant answers whether it is consistent with what was already decided. Both are read-only agents, and the verdict is a file written by `verdict.py write`, which computes the hashes itself. Editing the artifact afterwards makes the verdict `STALE`. Details, what each reviewer catches and where the pattern stops working: [`docs/factory/ELEPHANT_GOLDFISH.md`](docs/factory/ELEPHANT_GOLDFISH.md).

## Layers

| Layer | What it is | Where |
|---|---|---|
| Policies | Rules with IDs, an Enforcement table naming the script for each rule, and thresholds marked as proposals | [`policies/`](policies/), [`policies/factory-thresholds.yaml`](policies/factory-thresholds.yaml) |
| Loops | Capped build/fix and spec-review loops; exit 10 to 15 on a cap, repeat failure or no progress | [`scripts/loops/`](scripts/loops/) |
| Gates | Design gate, QA gate with plug-in steps, guard against weakened tests, approvals and waiver checks, ship readiness | [`scripts/gate/`](scripts/gate/), [`scripts/release/`](scripts/release/) |
| Hooks | Advisory `SessionStart` on by default; audit and enforcement hooks ship off and are opt-in | [`hooks/README.md`](hooks/README.md) |
| Evals | 16 authored cases; a deterministic offline runner proves the mechanical guards fire. It does not test model behaviour | [`evals/`](evals/), [`scripts/evals/`](scripts/evals/) |
| CI | ShellCheck, YAML lint, pytest, all validation layers, counts, offline evals, the demo walk, `claude plugin validate` | [`.github/workflows/validate.yml`](.github/workflows/validate.yml) |

Validation layers (`bash scripts/validate/all.sh`, `--json` for machine output): schemas, skills-lint, links, counts, vendored, shell, agents-lint, policies-lint, permissions-lint, rulesets, project-docs.

<!-- counts:start -->
| Component | Count |
|---|---|
| Rules (`.claude/rules/`) | 13 |
| Agent personas (`.claude/agents/`) | 22 |
| Policies (`policies/`) | 25 |
| Templates (`templates/`, files) | 22 |
| Schemas (`schemas/`) | 15 |
| Skills (`skills/`) | 13 |
| Harness modules (`harness/`) | 20 |
| Workflows (`workflows/`) | 9 |
<!-- counts:end -->

## Worked example results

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

`validate-all` ([`docs/examples/validate-all.txt`](docs/examples/validate-all.txt)):

```text
$ scripts/validate/all.sh
schemas           PASS
skills-lint       PASS
links             PASS
counts            PASS
vendored          PASS
shell             PASS
agents-lint       PASS
policies-lint     PASS
permissions-lint  PASS
rulesets          PASS
project-docs      SKIP
---
validate-all: 10/11 layers passed (1 skipped as n/a)
exit code: 0
```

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

## Profiles

The profile comes from `project.yaml`: `strict` if `risk_tier: high`; `lite` if `size: small` and `risk_tier: low`; otherwise `standard`. Profiles scale how deep the design gate and QA gate go and never remove a stage. Which projects should use which tier is a decision for the team. See [`docs/factory/FACTORY.md`](docs/factory/FACTORY.md) (Profiles) and `profiles:` in [`policies/factory-thresholds.yaml`](policies/factory-thresholds.yaml); the thresholds are proposals, not sourced standards.

## Verified offline and not run

Verified offline (bash, python3, git and fixtures; no network, no model): the behaviour of every factory script on constructed inputs, covered by `python3 -m pytest -q tests` and `bash scripts/validate/all.sh`; the eval fixtures (`python3 scripts/evals/offline.py`); the recorded 12-stage demo walk; skill, agent and policy files as files (frontmatter, references, read-only reviewer tools).

Not run:

- No live Claude Code session has driven the skills end to end, so whether a model follows them is unverified. Skills are prompts and can be skipped; the scripts, validators and CI are what enforce things.
- `claude plugin eval` has not been run, so there are no eval pass rates. The eval cases are authored; only their mechanical fixtures run offline.
- Reviewer judgement quality is unmeasured. Reviewers share a model family, so a shared blind spot can pass all of them. Human sign-off on consequential changes stays with you.
- Hook behaviour inside Claude Code (payload field names, Stop and SubagentStop semantics) was not verified; verdict attestation falls back to `self-asserted` without the audit event.
- Third-party tool steps (gitleaks, mutation testing, SBOM, OSV) are tested for skip behaviour and assumed output formats only. No real application has shipped through the pipeline; the sample app exercises the loop and gate.

Full list: [`docs/factory/LIMITATIONS.md`](docs/factory/LIMITATIONS.md). Threats to the factory itself: [`docs/factory/THREAT_MODEL.md`](docs/factory/THREAT_MODEL.md).

## Use it in your own setup

| | Plugin | Bootstrap (`bootstrap/install.sh`) |
|---|---|---|
| For | Anyone, in any project | The repository owner's machines |
| Gets you | Skills, agents, hooks, scripts | Clone plus a reference line in your global `~/.claude/CLAUDE.md` |
| Needs | Claude Code | git, a clone, optional `gh` |
| Check | `claude plugin validate .` | `bash bootstrap/doctor.sh` (`--plugin-mode` also checks the manifests) |

`doctor.sh` only reads. Windows: `bootstrap/*.ps1` mirror the bash scripts; the validators and loop scripts are bash plus Python and have no PowerShell wrappers yet ([ROADMAP.md](ROADMAP.md)). The owner's own projects and profile (`projects/project-registry.yaml`, `knowledge/examples/`) are an example overlay that the plugin does not read.

## Project layout

| Path | Purpose |
|---|---|
| [`skills/`](skills/), [`hooks/`](hooks/), [`.claude-plugin/`](.claude-plugin/) | The plugin |
| [`.claude/`](.claude/) | Rules and agent personas (the plugin points at the agents) |
| [`scripts/`](scripts/) | `factory/` runner, `gate/`, `validate/`, `loops/`, `release/`, `metrics/`, `hooks/`, `evals/` |
| [`policies/`](policies/), [`schemas/`](schemas/), [`templates/`](templates/) | Policies with rule IDs, JSON schemas, document templates |
| [`workflows/`](workflows/), [`docs/factory/`](docs/factory/), [`docs/research/`](docs/research/) | Stage pages, factory docs, research behind the thresholds |
| [`tests/`](tests/), [`evals/`](evals/), [`examples/`](examples/) | Offline tests, eval cases and fixtures, sample app and factory demo |
| [`bootstrap/`](bootstrap/), [`registry/`](registry/), [`harness/`](harness/) | Owner's install scripts, tool registries, harness modules |
| [`knowledge/`](knowledge/), [`observability/`](observability/), [`engineering/`](engineering/) | Owner's notes and records |

## Contributing and licence

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). Run `python3 -m pytest -q tests` and `bash scripts/validate/all.sh` before a pull request; regenerate counts with `python3 scripts/validate/counts.py`. Changes are tracked in [CHANGELOG.md](CHANGELOG.md); architecture decisions are in [`docs/architecture/decisions/`](docs/architecture/decisions/README.md). Gaps and unbuilt items: [`FINAL_IMPLEMENTATION_REPORT.md`](FINAL_IMPLEMENTATION_REPORT.md), [`ROADMAP.md`](ROADMAP.md). MIT licensed ([LICENSE](LICENSE)); vendored third-party skills keep their own licences ([THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).
