<div align="center">

<img src="assets/banner.svg" width="100%" alt="Engineering Operating System: global rules, agent personas, ADRs, CI gates and a project registry">

<h1><img src="assets/mascot.svg" width="140" align="absmiddle" alt="Mascot: a robot foreman with a hard hat, clipboard and gear"> Engineering Operating System</h1>

<p><b>A GitHub-backed engineering OS for AI-assisted development.</b><br><b>Global rules, agent personas, ADRs, CI gates and a project registry.</b></p>

<a href="#quickstart"><img src="https://readme-typing-svg.demolab.com/?font=Fira+Code&color=22C55E&background=0D1117&width=600&lines=bash+bootstrap/doctor.sh" alt="Terminal: bash bootstrap/doctor.sh"></a>

<p>
<img src="https://img.shields.io/badge/CHECKS-9%20PASS%20%C2%B7%200%20FAIL-22C55E?style=for-the-badge&logo=gnubash&logoColor=white" alt="Doctor checks: 9 pass, 0 warn, 0 fail"> <img src="https://img.shields.io/badge/STACK-Bash%20%C2%B7%20PowerShell%20%C2%B7%20Markdown-4EAA25?style=for-the-badge&logo=powershell&logoColor=white" alt="Stack: Bash, PowerShell, Markdown"> <img src="https://img.shields.io/badge/STATUS-ACTIVE%20%C2%B7%20PUBLIC-0EA5E9?style=for-the-badge" alt="Status: active, public">
</p>

<p>
<img src="https://img.shields.io/badge/Bash-4EAA25?style=flat&logo=gnubash&logoColor=white" alt="Bash"> <img src="https://img.shields.io/badge/PowerShell-5391FE?style=flat&logo=powershell&logoColor=white" alt="PowerShell"> <img src="https://img.shields.io/badge/Markdown-083FA1?style=flat&logo=markdown&logoColor=white" alt="Markdown"> <img src="https://img.shields.io/badge/JSON%20Schema-000000?style=flat&logo=json&logoColor=white" alt="JSON Schema"> <img src="https://img.shields.io/badge/GitHub%20Actions-2088FF?style=flat&logo=githubactions&logoColor=white" alt="GitHub Actions"> <a href="https://github.com/RijulBhardwaj/engineering-operating-system/actions/workflows/validate.yml"><img src="https://github.com/RijulBhardwaj/engineering-operating-system/actions/workflows/validate.yml/badge.svg" alt="CI status 1"></a> <a href="https://github.com/RijulBhardwaj/engineering-operating-system/actions/workflows/security.yml"><img src="https://github.com/RijulBhardwaj/engineering-operating-system/actions/workflows/security.yml/badge.svg" alt="CI status 2"></a>
</p>

<p><a href="#features">Features</a> · <a href="#architecture">Architecture</a> · <a href="#results">Results</a> · <a href="#quickstart">Quickstart</a> · <a href="#roadmap">Roadmap</a></p>

<img src="assets/story.svg" width="100%" alt="Three comic panels: new projects start with no rules, one repo holds rules, agents and ADRs, doctor.sh reports PASS=9 WARN=0 FAIL=0.">

</div>

Rijul Bhardwaj's personal, GitHub-backed engineering infrastructure. This repository is the canonical source of truth for engineering standards, agent definitions, workflows, and knowledge that apply across every project and every machine. Local Claude installations bootstrap and sync *against* this repo — they do not hold their own copy of the truth.

## 📰 News

- **2026-12-03**: README polish.
- **2026-11-27**: Branch-protection policy matched to GitHub; secret-scanning claim corrected.
- **2026-11-25**: Generic video-generation toolkit module added to the harness; @remotion/three proven.
- **2026-11-25**: Wan2GP low-VRAM video evaluation, VRAM gap closed.
- **2026-11-24**: CLI-Anything registered in tools.yaml.

## At a glance

<!-- counts:start -->
| Component | Count |
|---|---|
| Rules (`.claude/rules/`) | 13 |
| Agent personas (`.claude/agents/`) | 15 |
| Policies (`policies/`) | 9 |
| Templates (`templates/`, files) | 11 |
| Schemas (`schemas/`) | 5 |
| Skills (`skills/`) | 8 |
| Harness modules (`harness/`) | 20 |
| Workflows (`workflows/`) | 8 |
<!-- counts:end -->

(Rewritten by `scripts/validate/counts.py`; do not edit between the markers by hand.)

## Features

- **Not** a single CLAUDE.md file.
- **Not** project-specific.
- A layered configuration + knowledge + workflow system: global rules, reusable agent personas, ADR-driven architecture process, CI quality gates, and a project registry, all version-controlled.

## Architecture

<img src="assets/architecture.svg" width="100%" alt="A global CLAUDE.md feeds a thin CLAUDE.md router, which points to rules and agent personas, workflows and a harness. Workflows feed CI gates (validate and security); the harness feeds the projects registry.">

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

## Results

Bootstrapped 2026-10-31. See [`FINAL_IMPLEMENTATION_REPORT.md`](FINAL_IMPLEMENTATION_REPORT.md) for what's implemented, what's stubbed, and what's intentionally not built yet.

## Quickstart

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

## Roadmap

What is stubbed or intentionally not built yet is listed in [`FINAL_IMPLEMENTATION_REPORT.md`](FINAL_IMPLEMENTATION_REPORT.md).
