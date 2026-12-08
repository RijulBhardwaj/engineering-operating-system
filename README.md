<div align="center">

<h1><img src="assets/mascot.svg" width="120" align="absmiddle" alt="Mascot: a robot foreman with a hard hat and clipboard"> Engineering Operating System</h1>

<p><b>A Claude Code plugin that runs software work through a staged, auditable lifecycle: requirements, spec, review, build/test loop, QA gate, ship.</b></p>

<p>
<a href="https://github.com/RijulBhardwaj/engineering-operating-system/actions/workflows/validate.yml"><img src="https://github.com/RijulBhardwaj/engineering-operating-system/actions/workflows/validate.yml/badge.svg" alt="validate workflow status"></a>
<a href="https://github.com/RijulBhardwaj/engineering-operating-system/actions/workflows/security.yml"><img src="https://github.com/RijulBhardwaj/engineering-operating-system/actions/workflows/security.yml/badge.svg" alt="security workflow status"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license"></a>
</p>

</div>

`engineering-os` gives Claude eleven skills, 30 layer agents, three guard hooks, 17 generic policies, templates and runnable validation scripts. Every loop has a cap and every stage writes a file you can inspect. Nothing it does depends on a particular machine, account or global `CLAUDE.md`.

## What it is for

Use it when you want Claude to build software the way a disciplined team would, with evidence at each step instead of claims in chat.

| Use case | What you run | What you get |
|---|---|---|
| Start a feature or a new project properly | `eos-init`, then `eos-spec` | A PRD, a design doc and a cold "goldfish" review of the plan before any code |
| Make an architecture or technology choice | `eos-adr` | Compared alternatives and a recorded decision (ADR) |
| Build with tests first, without endless retries | `eos-build-loop`, `eos-tdd` | A task list traced to requirements and a fix loop capped at 5 attempts that ends at a QA gate |
| Get an independent review before merging | `eos-review` | Separate reviewers plus an adversarial verifier, with findings in a file |
| Decide whether something is ready to ship | `eos-ship` | A ship report with the gate result, accepted risks, deploy and rollback steps |
| Debug a failure without guesswork | `eos-debug` | Reproduce, isolate and test one hypothesis at a time, then add a regression test |
| Pick up a project mid-way | `eos` | The current stage and the next action, read from `docs/eos/` |

## Download and install

Pick one. The plugin is the full version; the skill zip is for places that take a single skill.

| You use | Get it | What you get |
|---|---|---|
| **Claude Code** (recommended) | `/plugin marketplace add RijulBhardwaj/engineering-operating-system`<br>`/plugin install engineering-os@eos` | 11 skills, 30 agents, guard and gate hooks, policies, scripts |
| **Claude Code, offline** | `engineering-os-plugin-<version>.zip` from [Releases](https://github.com/RijulBhardwaj/engineering-operating-system/releases), unzip, then `claude --plugin-dir ./engineering-os` | Same as above, from a file |
| **Claude apps** (claude.ai, desktop) | `engineering-os-skill-<version>.zip` from [Releases](https://github.com/RijulBhardwaj/engineering-operating-system/releases), then upload it under Settings > Capabilities > Skills | One `engineering-os` skill: 11 stage guides covering the 12 stages, policies, agent briefs as reference files, and the gate and loop scripts. No hooks |
| **Claude Code, skill only** | Unzip the skill zip into `~/.claude/skills/` (or a project's `.claude/skills/`) | Same single skill |

Release zips are attached when a version tag (for example `v1.2.0`) is pushed. Until then, or to build from a checkout:

```bash
# writes dist/engineering-os-skill-<version>.zip and dist/engineering-os-plugin-<version>.zip
bash scripts/package/build.sh
```

After installing the plugin, skills run as `/engineering-os:<skill>`. The standalone skill triggers on requests such as "write a PRD", "review this plan before I build it" or "is this ready to ship".

## Prerequisites

- Claude Code with plugin support.
- `bash` and Python 3.9+ on PATH (hooks and scripts). On Windows, Claude Code runs hooks in Git Bash; the hook runner also tries `python` and `py -3`. Hooks fail open if no Python is found.
- `git` for the gate's freshness fingerprint.
- Optional, used when present and reported as skipped when absent: `ruff`, `pytest`, `shellcheck`, `gitleaks`, `pip-audit`, `npm`, `semgrep` (only with a local `.semgrep.yml`), `bandit`, `gh`.
- To run this repo's own tests: `python3 -m pip install -r tests/requirements.txt`.

## 60-second quickstart

In any project directory, inside Claude Code:

1. `/engineering-os:eos` shows which of the 12 stages the project is in and what to do next. It reads `docs/eos/` and changes nothing.
2. `/engineering-os:eos-init "add CSV export to the report page"` runs discovery and writes `docs/eos/PRD.md`.
3. Continue with the skill the router names: `eos-spec`, `eos-adr`, `eos-build-loop`, `eos-review`, `eos-ship`.

The same status check works without Claude: `bash scripts/eos-status.sh <project-dir>`. To try the scripts offline, `examples/sample-app/` is a small Python app with one seeded bug.

## Skills

| Skill | Stages | What it does | Writes (under the project's `docs/eos/`) |
|---|---|---|---|
| `eos` | all | Router: detects the stage, names the next skill | nothing |
| `eos-init` | 1 | Discovery, PRD, project profile | `PRD.md`, `project.yaml` |
| `eos-spec` | 2-3 | Design doc, then a review by a fresh "goldfish" subagent | `design.md`, `goldfish-review.md`, `test-plan.md` |
| `eos-adr` | 4 | Compares architecture alternatives, records the decision | `adr/ADR-*.md` |
| `eos-build-loop` | 5-7 | Task split, implement, run the QA gate in a capped fix loop | `tasks.md`, `build-log.md`, `gate-report.json` |
| `eos-review` | 8 | Review council: separate reviewers plus an adversarial verifier | `review-findings.md` |
| `eos-validate` | 9 | Runs the validation layers and explains failures | `validation.md` |
| `eos-ship` | 10-12 | Merge readiness, deploy and verify, postmortem, retrospective | `SETUP_AND_RUN.md`, `ship-report.md`, `postmortem.md`, `retro.md` |
| `eos-tdd` | 6 | Test first: a failing test per behaviour, tagged with its `REQ-n` | tests in the project |
| `eos-debug` | any | Reproduce, isolate, test one hypothesis at a time, fix with a regression test | `build-log.md` entry |
| `eos-verify` | any | Runs the real check before any "done" / "fixed" / "passing" claim | nothing |

Requirements use EARS acceptance criteria (`WHEN <trigger> THE SYSTEM SHALL <response>`) with `REQ-n` ids, and `scripts/validate/trace.py` fails when an id never reaches a task and a test. The goldfish review can run in a separate `claude -p` process with no memory or project settings (`scripts/goldfish/fresh-review.sh`), with the subagent as fallback. How each stage compares with Spec Kit, superpowers, Kiro, Trail of Bits and Anthropic's official plugins, and which of them to install alongside: [`docs/STAGES.md`](docs/STAGES.md).

Hooks (all fail open, details in [`hooks/README.md`](hooks/README.md)): `SessionStart` prints stage status; a `PreToolUse` guard denies force-push, `--no-verify`, `reset --hard` on main and `rm -rf` of root, home or the working directory; a `Stop` hook stops an EOS build at stage 5+ from finishing once when the QA gate report is missing, failing or stale (opt out per project with `enforce_gate: false`). An audit-event hook ships disabled.

## Agents, policies and catalog

- **30 agents** in [`.claude/agents/`](.claude/agents/), one or more per stage, each with least-privilege tools and a model tier (Haiku for search and test runs, Sonnet for building and reviewing, Opus for architecture, plan review, adversarial verification and security). Skills name which agents they dispatch. `scripts/validate/agents_lint.py` checks every agent loads and every stage has one.
- **17 generic policies** in [`policies/`](policies/README.md): model routing, context budget, delivery loops and caps, definition of done, human approval points, AI-code tagging, data handling, orchestration, security, testing, dependencies, commits and more. [`policies/DIGEST.md`](policies/DIGEST.md) is printed at session start in EOS projects.
- **Catalog** of the best public skills and agents per stage, with licences: [`docs/CATALOG.md`](docs/CATALOG.md) (data in `registry/factory-catalog.yaml`). They are optional companions; nothing third-party is vendored.
- **Human approval:** the Bash guard asks before merges, pushes to main, deploys and publishes; `round-counter.sh` caps goldfish and review rounds at 3.

## The 12-stage flow

```mermaid
flowchart TB
  subgraph PLAN["Plan"]
    direction LR
    S1["1 Requirements"] --> S2["2 Spec"] --> S3{"3 Goldfish<br/>review"} --> S4["4 ADR"] --> S5["5 Tasks"]
  end
  subgraph BUILD["Build"]
    direction LR
    S6["6 Build,<br/>test first"] --> S7{"7 QA gate"}
  end
  subgraph SHIP["Ship"]
    direction LR
    S8{"8 Review<br/>council"} --> S9["9 Infra, perf,<br/>supply chain"] --> S10["10 Ship<br/>(human approves)"] --> S11["11 Monitor"] --> S12["12 Retro"]
  end
  PLAN --> BUILD --> SHIP
```

Loop-backs, each capped: a goldfish REVISE or REJECT returns to stage 2 (3 rounds); a failing QA gate returns to stage 6 (5 fix iterations); the review council sends bugs to stage 6 and design flaws to stage 2 (3 rounds); a production incident returns to stage 6. The [Skills](#skills) table above names the skill for each stage, and [docs/CATALOG.md](docs/CATALOG.md) names the agent.

Every stage writes its artifact under the project's `docs/eos/`; `scripts/eos-status.sh` reads them to tell you where you are.

How the plugin enforces it:

```mermaid
flowchart LR
  subgraph IN["Loaded at session start"]
    direction TB
    H1["SessionStart hook<br/>stage status + policy digest"]
    POL["17 policies"]
  end
  subgraph RUN["Claude Code session"]
    direction TB
    SK["11 skills"] -->|dispatch| AG["30 agents<br/>least-privilege tools"]
  end
  subgraph GUARD["Hooks"]
    direction TB
    H2["Bash guard<br/>blocks force-push<br/>asks before merge, deploy"]
    H3["Stop gate<br/>blocks on a missing,<br/>failing or stale gate"]
  end
  ART[("docs/eos/<br/>evidence files")]
  IN --> RUN
  RUN --> GUARD
  RUN -->|gate, trace, loop scripts| ART
  H3 -.->|checks| ART
```

A defect is fixed at the stage that owns it, never patched at a later layer. Full stage table, artifacts and loop-back table: [`workflows/end-to-end-development/`](workflows/end-to-end-development/README.md). Per-stage pages: [specification](workflows/specification-driven-development/README.md), [autonomous build](workflows/autonomous-development/README.md), [testing](workflows/testing/README.md), [code review](workflows/code-review/README.md), [deployment](workflows/deployment/README.md).

Only a typo, a one-line fix or a mechanical rename skips the pipeline. Project size changes how deep each stage goes, not which stages exist.

## At a glance

<!-- counts:start -->
| Component | Count |
|---|---|
| Rules (`.claude/rules/`) | 13 |
| Agent personas (`.claude/agents/`) | 30 |
| Policies (`policies/`) | 17 |
| Templates (`templates/`, files) | 11 |
| Schemas (`schemas/`) | 5 |
| Skills (`skills/`) | 11 |
| Harness modules (`harness/`) | 20 |
| Workflows (`workflows/`) | 8 |
<!-- counts:end -->

## Validation layers

Run everything with `bash scripts/validate/all.sh` (`--json` for machine output).

| Layer | Checks |
|---|---|
| schemas | Registry, project and plugin JSON/YAML against `schemas/` |
| skills-lint | Frontmatter, name equals folder, description with trigger phrase, under 500 lines, referenced files exist, no duplicate keys |
| agents-lint | Agent frontmatter (name, trigger, least-privilege tools without Agent, model tier), plugin.json lists every agent, every catalog stage has existing agents and skills |
| policies-lint | Required generic policies exist and are 15-150 lines, DIGEST under 80, README has Prerequisites, no owner- or machine-specific text in shipped files |
| links | Internal markdown links and image paths resolve |
| counts | README and `docs/generated/COUNTS.md` match the filesystem |
| vendored | Every vendored skill folder has a licence or a notice entry |
| shell | `bash -n` on scripts, ShellCheck if installed |

Other scripts: `scripts/gate/run.sh` (detect stack; lint, tests, dependency audit, SAST, secret scan; writes `gate-report.json` with `complete`, `skipped` and a source fingerprint), `scripts/loops/build-fix-loop.sh` (capped fix loop), `scripts/loops/round-counter.sh` (goldfish and review round caps), `scripts/validate/trace.py` (REQ -> task -> test), `scripts/goldfish/fresh-review.sh` (plan review in a separate `claude -p` process), `scripts/hooks/guard_bash.py` and `stop_gate.py` (the hooks), `scripts/eos-status.sh`, `scripts/hooks/audit-event.sh`, `bootstrap/doctor.sh` (`--json`, `--plugin-mode`).

## Example results

These files were produced by running the commands in this repository, not written by hand:

- [`docs/examples/validate-all.txt`](docs/examples/validate-all.txt)
- [`docs/examples/loop-run.txt`](docs/examples/loop-run.txt)
- [`docs/examples/gate-report.json`](docs/examples/gate-report.json)

`validate-all` (full output):

```text
$ scripts/validate/all.sh
schemas       PASS
skills-lint   PASS
agents-lint   PASS
policies-lint PASS
links         PASS
counts        PASS
vendored      PASS
shell         PASS
---
validate-all: 8/8 layers passed
```

The build/fix loop on the sample app: the gate fails on the seeded bug, a scripted patch is applied, the gate passes on iteration 2 (excerpt; the file has the full digest and audit events):

```text
$ scripts/loops/build-fix-loop.sh --cmd "python3 -m pytest -q" \
    --workdir <copy of examples/sample-app> \
    --fix-cmd "patch -p1 < expected/fix.patch" --max 5
== build-fix-loop: iteration 1/5: python3 -m pytest -q
E       assert 3 == 2.5
1 failed, 4 passed in 0.02s
== applying fix-cmd
== build-fix-loop: iteration 2/5: python3 -m pytest -q
.....                                                                    [100%]
5 passed in 0.01s
== PASS on iteration 2
exit code: 0
```

`tests/test_e2e_pipeline.py` walks the sample app through all 12 stages with these scripts and hooks. A Claude Code session with this repo checked out listed all 30 agents with their descriptions and tool limits, so the agent frontmatter loads. Not run yet: an LLM-driven session using the skills and hooks end to end, and `claude plugin eval` (it needs an API key). The eval cases in `evals/` are authored but were not run as a suite; see [`evals/README.md`](evals/README.md) for exactly what was tried.

## Repository layout

| Path | Purpose |
|---|---|
| [`skills/`](skills/), [`hooks/`](hooks/), [`.claude-plugin/`](.claude-plugin/) | The plugin |
| [`.claude/agents/`](.claude/agents/) | The 30 plugin agents (frontmatter: tools, model tier) |
| [`docs/`](docs/) | [STAGES](docs/STAGES.md), [CATALOG](docs/CATALOG.md), ADRs, examples, research notes with review records |
| [`scripts/`](scripts/), [`tests/`](tests/), [`examples/`](examples/) | Validators, loop, gate, packaging, tests, sample app |
| [`packaging/skill/`](packaging/skill/SKILL.md) | Entry point of the standalone skill zip (`scripts/package/build.sh`) |
| [`policies/`](policies/README.md) | 17 generic policies, a README index and the one-page DIGEST |
| [`templates/`](templates/), [`schemas/`](schemas/), [`registry/`](registry/) | Templates, JSON schemas, tool/skill registries and `factory-catalog.yaml` |
| [`workflows/`](workflows/), [`harness/`](harness/) | Stage docs; harness modules with honest status per module |

## Limitations

- Skills are prompts. Claude can still skip a step; the hooks, scripts, validators and CI are what enforce things mechanically. The hooks are a seatbelt, not a sandbox: they fail open and an agent could edit `enforce_gate`.
- Reviewers, goldfish and verifier are all the same model family, so a shared blind spot can pass all of them. Human sign-off on consequential changes stays with you.
- The QA gate script covers lint, tests, dependency audit, SAST (local semgrep config or bandit) and a secret scan for Python, Node and shell; a missing tool is reported as skipped and the report is marked incomplete. Mutation testing, performance budgets and live UI walkthroughs are procedures (`policies/testing-policy.md`, the performance-engineer agent), not automated.
- No real application has shipped through the pipeline yet; the sample app and the end-to-end test exercise the scripts and hooks, not an LLM session.
- Declared gaps and unbuilt items: [`FINAL_IMPLEMENTATION_REPORT.md`](FINAL_IMPLEMENTATION_REPORT.md) and [`ROADMAP.md`](ROADMAP.md).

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
