<div align="center">

<img src="assets/logo.svg" width="120" alt="logo">

# Engineering Operating System

**A GitHub-backed engineering OS for AI-assisted development: global rules, agent personas, an ADR process, CI gates and a project registry, all versioned.**

[![validate](https://github.com/RijulBhardwaj/engineering-operating-system/actions/workflows/validate.yml/badge.svg)](https://github.com/RijulBhardwaj/engineering-operating-system/actions/workflows/validate.yml)
[![security](https://github.com/RijulBhardwaj/engineering-operating-system/actions/workflows/security.yml/badge.svg)](https://github.com/RijulBhardwaj/engineering-operating-system/actions/workflows/security.yml)
![Shell](https://img.shields.io/badge/bootstrap-Bash%20%2B%20PowerShell-4eaa25)
![Docs](https://img.shields.io/badge/config-Markdown%20%2B%20JSON%20Schema-083fa1)

<p><a href="#features">Features</a> · <a href="#architecture">Architecture</a> · <a href="#quickstart">Quickstart</a> · <a href="#results">Results</a> · <a href="#roadmap">Roadmap</a></p>

</div>

Rijul Bhardwaj's personal, GitHub-backed engineering infrastructure. This repository is the canonical source of truth for engineering standards, agent definitions, workflows, and knowledge that apply across every project and every machine. Local Claude installations bootstrap and sync *against* this repo — they do not hold their own copy of the truth.

## Features

- **Not** a single CLAUDE.md file.
- **Not** project-specific.
- A layered configuration + knowledge + workflow system: global rules, reusable agent personas, ADR-driven architecture process, CI quality gates, and a project registry, all version-controlled.

## How it fits together

```mermaid
flowchart LR
    G[Global ~/.claude/CLAUDE.md] --> R[CLAUDE.md router]
    R --> RU[.claude rules + agent personas]
    R --> W[workflows: spec, loops, review, deploy]
    R --> H[harness: agents, ADRs, execution]
    W --> CI[GitHub Actions: validate + security]
    H --> P[projects registry]
```

## Layout

| Path | Purpose |
|---|---|
| [`CLAUDE.md`](CLAUDE.md) | Routing layer — thin, links to everything else. Read this first. |
| [`.claude/`](.claude/) | Rules, agent personas, skills inventory, hooks config. |
| [`bootstrap/`](bootstrap/) | Cross-platform install/sync/doctor scripts. |
| [`engineering/`](engineering/) | Architecture standards, design patterns, per-domain practices. |
| [`knowledge/`](knowledge/) | Engineering profile, taxonomy, lessons learned, reusable solutions. |
| [`workflows/`](workflows/) | AI SDLC stage docs: spec-driven dev, autonomous loops, review, deployment. |
| [`templates/`](templates/) | PRD, tech-spec, ADR, test-plan, postmortem templates. |
| [`policies/`](policies/) | Security, branch-protection, commit, testing, dependency policy. |
| [`observability/`](observability/) | Progress checkpoints, decision log, error log, validation records. |
| [`projects/`](projects/) | Project registry — one entry per active project. |
| [`schemas/`](schemas/) | JSON schemas for project/agent/audit-event/config records. |

## Quick start (new machine)

```bash
git clone https://github.com/RijulBhardwaj/engineering-operating-system.git
cd engineering-operating-system
bash bootstrap/install.sh      # Linux/macOS
# or
pwsh bootstrap/install.ps1     # Windows
bash bootstrap/doctor.sh       # verify (read-only; verified 2026-12-03: PASS=9 WARN=0 FAIL=0)
```

## Starting a new project

See [`workflows/project-initialization/README.md`](workflows/project-initialization/README.md). Short version: discovery → PRD → architecture alternatives → ADR → implementation plan → branch → build → test → review → PR → merge. Do not skip the specification stage for anything non-trivial.

## CI

`validate.yml` runs ShellCheck on the bootstrap scripts and YAML syntax validation; `security.yml` runs secret scanning.

## Results

Bootstrapped 2026-10-31. See [`FINAL_IMPLEMENTATION_REPORT.md`](FINAL_IMPLEMENTATION_REPORT.md) for what's implemented, what's stubbed, and what's intentionally not built yet.

## Roadmap

What is stubbed or intentionally not built yet is listed in [`FINAL_IMPLEMENTATION_REPORT.md`](FINAL_IMPLEMENTATION_REPORT.md).
