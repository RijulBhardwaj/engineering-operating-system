# ADR-0002: Package the EOS as a Claude Code marketplace plugin

**Date:** 2026-12-07
**Status:** Accepted (2026-12-08: shipped in 1.2.0 via merged PRs #59 and #60)

## Context
The EOS began as one owner's personal repo: `bootstrap/install.sh` links its rules, agents and skills into a global `~/.claude` setup that assumes the owner's paths, accounts and global CLAUDE.md. A stranger cannot adopt the staged lifecycle (requirements, spec, goldfish review, ADR, build/test loop, QA gate, review council, ship) without copying files by hand.

## Problem statement
How should the lifecycle be distributed so another user can install it in any Claude Code setup, without depending on the owner's environment, while the repo keeps working as the owner's personal OS?

## Requirements
- Install with commands, no manual file copying; upgrades by version.
- Skills, the 15 agent personas, templates and validation scripts all reachable from one install.
- No dependency on the owner's profile, accounts or global CLAUDE.md.
- Hooks must never block a stranger's session by default.
- Existing bootstrap flow keeps working.
- No second copy of the personas or templates to drift.

## Alternatives considered
| Option | Pros | Cons |
|---|---|---|
| Bootstrap-only (status quo: `bootstrap/install.sh`) | Already works for the owner; no new packaging | Assumes owner's layout; clone plus script is a high bar for strangers; no versioned upgrade path; bundles the owner's personal files |
| Claude Code marketplace plugin (this repo is both marketplace and plugin) | Two commands to install; versioned; skills namespaced as `/engineering-os:<skill>`; one source of truth because the repo root is the plugin; `claude plugin validate` checks it | Tied to the plugin format, which may change; plugin cannot ship a CLAUDE.md as context (rules are carried by skills instead); only works in Claude Code |
| npm package | Familiar distribution; works outside Claude Code | Claude Code does not load skills or agents from npm packages by itself, so an installer script is still needed; adds a registry account and release pipeline; two install paths to maintain |

## Evaluation criteria
Install effort for a stranger, drift risk between copies, coupling to the owner's environment, maintenance cost for one maintainer, fit with how Claude Code loads skills and agents.

## Decision
Ship a marketplace plugin from the repo root. `.claude-plugin/marketplace.json` (name `eos`) lists the plugin `engineering-os` with `source: "./"`. `.claude-plugin/plugin.json` points `skills` at `./skills` and `agents` at the existing `.claude/agents/*.md` files, so personas are not duplicated. Templates, policies and scripts are referenced through `${CLAUDE_PLUGIN_ROOT}`. Bootstrap stays for the owner's personal setup. Install: `/plugin marketplace add RijulBhardwaj/engineering-operating-system` then `/plugin install engineering-os@eos`.

## Rationale
The repo root already contains everything the plugin needs; marketplace packaging adds two manifests and a `skills/` folder without moving any file. This keeps one source of truth and leaves the owner's bootstrap path untouched.

## Trade-offs
- The rule files in `.claude/rules/` are not loaded by the plugin; the skills restate the process they need and link to the workflow README. A rule edit may need a matching skill edit. `scripts/validate` and review are the drift control.
- The `agents` field must list files, not a directory; adding a persona means adding it to `plugin.json`.
- Persona files have no YAML frontmatter, so the skills dispatch them as general-purpose subagents told to read the persona file, as the workflow README prescribes, instead of by agent type name.
- A root `CLAUDE.md` makes `claude plugin validate --strict` emit a warning (see Validation evidence).

## Risks
- Plugin format changes upstream: pin `version`, re-run validate in CI.
- A hook that blocks strangers: mitigated by shipping one advisory SessionStart hook that always exits 0, and the audit hook disabled (example file only).
- Evals have not been executed (no API key in the authoring environment).

## Consequences
New top-level `.claude-plugin/`, `skills/`, `hooks/`, `evals/`. Version is bumped on any skill, agent-list or script interface change. `docs/eos/` in the user's project is the contract between skills and `scripts/eos-status.sh`.

## Validation evidence
Run on 2026-12-07 with Claude Code 2.1.337:
- `claude plugin validate .` exits 0 and lists 8 skills and 15 agents.
- `claude plugin validate --strict .` exits 1 solely because of the warning `CLAUDE.md at the plugin root is not loaded as project context`. The same tree copied without the root CLAUDE.md passes strict with exit 0. The root CLAUDE.md is the owner's routing layer and was left in place; open question for the owner (move it, or run non-strict in CI).
- Evals under `evals/` are authored and structure-checked only. They were not executed.

## Related
Specs: `workflows/end-to-end-development/README.md` (12 stages). ADRs: ADR-0001.
