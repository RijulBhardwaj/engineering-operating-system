# Production Engineering Harness

Reusable development and quality-engineering modules for project work, separate from the repository's rules, agents, bootstrap scripts and knowledge notes (`.claude/`, `bootstrap/`, `knowledge/`). The plugin's runnable pieces (skills, hooks, gate and loop scripts) live in `skills/`, `hooks/` and `scripts/`; the modules here document how each capability is provided.

Each module below has a README stating what is real, what is policy-only, and what is explicitly not built. "The folder exists" is not the same as "the capability works" -- see `registry/methodologies.yaml` for the per-methodology honesty check this repo holds itself to.

| Module | Status |
|---|---|
| [core](core/) | Policy -- this file + the registries ARE the core; no separate orchestration binary |
| [orchestration](orchestration/) | Platform tools reused (Agent, Workflow); no custom engine |
| [sdlc](sdlc/) | Implemented -- `.claude/rules/architecture.md` is the actual gate |
| [specifications](specifications/) | Implemented -- `templates/PRD`, `templates/technical-specification` |
| [architecture](architecture/) | Implemented -- architecture-first selection process in `.claude/rules/architecture.md` |
| [adr](adr/) | Implemented -- `templates/architecture-decision-record`, `docs/architecture/decisions/` |
| [skills](skills/) | Implemented -- `registry/skills.yaml` + `.claude/skills/inventory.md` |
| [agents](agents/) | Implemented -- `.claude/agents/*.md` + `registry/agents.yaml` |
| [code_intelligence](code_intelligence/) | Partially implemented -- Graphify already in use; no new tool built |
| [project_manager](project_manager/) | Implemented -- `projects/project-registry.yaml` + isolation convention |
| [execution](execution/) | Policy -- delegates to platform's Bash/Agent/Workflow tools |
| [process_monitor](process_monitor/) | Real but lightweight -- on-demand script, not a background daemon |
| [testing](testing/) | Implemented -- `.claude/rules/testing.md`, CI `validate.yml`, `scripts/gate/run.sh` |
| [security](security/) | Implemented -- `.claude/rules/security.md`, CI `security.yml` (gitleaks) |
| [github](github/) | Implemented -- branch protection, PR templates, CI, this repo's own practice |
| [deployment](deployment/) | Policy plus checklist (`eos-ship`) -- no application has been deployed from this harness yet |
| [observability](observability/) | Implemented -- `observability/` directory (manual entries) plus the `scripts/hooks/audit-event.sh` writer, opt-in |
| [recovery](recovery/) | Policy -- see process_monitor; no automated recovery daemon |
| [improvement](improvement/) | Implemented as a manual review procedure -- `scripts/discovery/`, not a cron job |
| [video-generation](video-generation/) | Verified/working -- generic Remotion + Manim + Kokoro TTS explainer-video pipeline, `setup.sh` scaffolds an independent per-project workspace; see [video-generation/README.md](video-generation/README.md) |

## Why no custom orchestration/process-monitoring engine

A from-scratch multi-agent orchestrator, model router and background process-recovery daemon were considered and rejected. Building and genuinely testing that software is a multi-week engineering project in its own right, and most of what it would do already exists: the platform's Agent tool dispatches subagents, the Workflow tool runs multi-stage pipelines with phases and parallelism, and `/model`/`/effort` already select model and reasoning tier per session. Rebuilding those as new code in this repo would be duplicate, unmaintained infrastructure competing with infrastructure that already works -- the exact anti-pattern `.claude/rules/engineering-principles.md` warns against.

What's built instead: the decision tables and policy documents (registries, module READMEs) that tell a session or agent *when* to reach for which existing tool, plus one genuinely new, scoped, testable script (`scripts/health/process-check.sh`) for the one piece that had no existing equivalent -- a manual health check on long-running shell jobs.
