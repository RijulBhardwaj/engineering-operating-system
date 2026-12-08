# Changelog

All notable changes to the engineering operating system itself (not individual projects).

## [1.1.0] - 2026-12-08

The EOS software factory: a 12-stage runner with script exit criteria, bound reviews and approvals, and offline verification. Nothing here has been run through a live Claude Code session or `claude plugin eval`; see `docs/factory/LIMITATIONS.md`.

### Added
- Factory docs: overview, operating runbook, elephant and goldfish pattern, threat model, limitations, interface contract, gap register, as-built appendices (`docs/factory/`), and four research reports (`docs/research/`).
- Stage runner `scripts/factory/run.py` (init, status, check, enter, advance, resume, escalate, resolve, dry-run walk) with `stages.yaml`, `run-state.json` and escalation records, plus `eos-resume.sh`.
- Bound reviews: `scripts/gate/verdict.py` (hash-bound goldfish, elephant, threat and sre verdicts; STALE, SELF_REVIEW, WRONG_AGENT, UNATTESTED and CHAIN_BROKEN checks), `approve.py` and `approvals-check.py` (human approvals bound to commit and artifact hash; `--commit approved`), `waiver-check.py`.
- Gate: `design-gate.sh`, plug-in steps (`steps.d`), `guard-tests.sh` against weakened tests, dependency, workflow and refactor checks, required layers, tool steps that skip with exit 3.
- Lints: PRD, trace, ADR, design, NFR and SLO, threat model, tasks, review findings, postmortem, alerts, migrations, changelog, agents, policies, permissions, rulesets; wired into the `project-docs`, `agents-lint`, `policies-lint`, `permissions-lint` and `rulesets` validation layers.
- Loops and release: hardened build/fix loop and a spec-review loop (exits 10 to 15), `ship-check.sh`, flag audit, bump check, DORA and factory metrics.
- Opt-in enforcement hooks (`pretool_guard.py`, `config_change.py`, `stop_gate.py`, `subagent_stop.py`) and a hash-chained audit log with `--verify`; `hooks.json` is unchanged.
- Skills: `eos-approve`, `eos-incident`, `eos-refactor`, `eos-test-design`, `eos-threat-model`; build-side and spec-side skills updated to call the scripts.
- Reviewer personas: `requirements-analyst`, `design-goldfish`, `design-elephant`, `code-goldfish`, `plan-goldfish`, `threat-modeler`, `sre-reviewer` (read-only tools).
- Policies with rule IDs and Enforcement tables (25 policy files), `policies/factory-thresholds.yaml` (proposals), new JSON schemas (15 in total), templates for release, migration, observability, runbook, postmortem and technical specification.
- Evals 08 to 16, a fixture-based offline runner (`scripts/evals/offline.py`), a structural check (`check.py`) and a baseline file.
- Worked example `examples/factory-demo/` with a recorded 12-stage walk and offline end-to-end tests; stage pages in `workflows/factory-stages/`.
- CI jobs for the offline evals and the factory demo walk; ADR-0003 (Proposed).

### Changed
- README rewritten as the factory front door.
- `stages.yaml` stages 4 and 10 use `--commit approved`, so approvals still match after `approvals.jsonl` is committed.
- Policy Enforcement tables mark rules `implemented` where the script now exists.
- Plugin and marketplace version 1.1.0.

### Fixed
- `run.py resume` no longer reports `TREE_CHANGED` after `escalate`: the tree hash excludes `docs/eos/escalations.jsonl`, which the runner writes itself.
- ShellCheck findings in gate, release and loop scripts; the `shell` layer passes on a root with no shell scripts.

## [1.0.0] - 2026-12-07

### Added
- Claude Code plugin packaging (`engineering-os`, marketplace `eos`): manifests, eight `eos*` skills, an advisory SessionStart hook and a disabled-by-default audit hook, plus an ADR for the packaging decision.
- Validation layers, capped build/fix loop, project gate, audit-event writer, sample app, tests and CI jobs (`scripts/`, `tests/`, `examples/`, `.github/workflows/`).
- `LICENSE` (MIT), `THIRD_PARTY_NOTICES.md`, `CONTRIBUTING.md`, `ROADMAP.md`; reporting section in `SECURITY.md`.
- `bootstrap/doctor.sh --json` and `--plugin-mode`.
- Real content for the code-review, deployment, autonomous-development, testing and specification-driven-development workflow pages, and for each harness module README.
- Initial bootstrap of the engineering operating system: CLAUDE.md routing layer, agent personas, rules, bootstrap scripts, ADR process, project registry, CI quality gates. See `FINAL_IMPLEMENTATION_REPORT.md`.

### Changed
- README rewritten: honest quickstart, counts generated between markers, the unverified `PASS=9` badge replaced by CI status.
- `FINAL_IMPLEMENTATION_REPORT.md` counts corrected; closed gaps marked.
- `doctor.sh` / `doctor.ps1`: a missing `gh` login, `~/.claude` or global CLAUDE.md link is now a WARN, never a failure.
- Owner's personal profile moved to `knowledge/examples/profile/`; registry entries marked as an example overlay.

### Fixed
- Removed the claim that the doctor check result is `PASS=9 WARN=0` from the README.
