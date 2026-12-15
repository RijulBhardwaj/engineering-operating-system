# CLAUDE.md — Engineering Operating System (routing layer)

This file routes. Detailed rules live in linked files — read those, not a restatement here. Keep this file short; if it grows past a routing table, something belongs in `.claude/rules/` instead.

## Precedence (highest wins on conflict)

1. Explicit user instruction in the current session.
2. This repo's `policies/` (security, branch protection, testing, commit).
3. `.claude/rules/*.md` (engineering principles, standards, workflow).
4. Project-level `CLAUDE.md` in the project repo itself.
5. Task-specific / agent-specific instructions.

A project's own CLAUDE.md may add constraints. It may not silently override a security or branch-protection policy from here — if it tries to, flag the conflict instead of picking one silently.

## Session start checklist

1. Identify active repo + branch (`git status`, `git branch --show-current`).
2. Check [`projects/project-registry.yaml`](projects/project-registry.yaml) for this project's entry (status, last checkpoint, outstanding tasks).
3. Read the project's own CLAUDE.md if present.
4. Check [`observability/progress/`](observability/progress/) for the latest checkpoint on this project.
5. Resume from last verified state. Don't re-derive what the checkpoint already answers.

Don't load the whole knowledge base every session — pull only what the task needs. `knowledge/` is an Obsidian vault (second brain, not a flat notes dump) — start at [`knowledge/00-Home.md`](knowledge/00-Home.md), follow `[[wikilinks]]` to what's relevant, and when you learn something worth keeping across sessions, add a linked note from `knowledge/_templates/` rather than appending unlinked prose. See [`knowledge/README-obsidian-vault.md`](knowledge/README-obsidian-vault.md).

## Rules (detailed)

Rules marked *(on demand)* have `paths:` frontmatter, so Claude Code loads them only when a matching file is opened. Read one directly when the task needs it even if no matching file is open (for example a Review Council run or an architecture choice).

- [`.claude/rules/engineering-principles.md`](.claude/rules/engineering-principles.md)
- [`.claude/rules/architecture.md`](.claude/rules/architecture.md) — AI SDLC + spec-driven + ADR gate (mandatory for non-trivial work)
- [`.claude/rules/system-design-patterns.md`](.claude/rules/system-design-patterns.md) — rate limiting, consistent hashing, CAP, indexes, idempotency, circuit breakers, websockets, pub/sub, sagas, leader election checklist *(on demand)*
- [`.claude/rules/coding-standards.md`](.claude/rules/coding-standards.md)
- [`.claude/rules/testing.md`](.claude/rules/testing.md)
- [`.claude/rules/ai-code-qa-gate.md`](.claude/rules/ai-code-qa-gate.md) — the six-layer QA pipeline + tool stack, triggered by any "audit"/"QA"/"test" request
- [`.claude/rules/release-review-passes.md`](.claude/rules/release-review-passes.md) — concrete Review Council dispatch prompts (7 passes + live walkthrough + Zapier security baseline), ship/ship-with-conditions/do-not-ship verdict format *(on demand: read it at stages 8 and 9)*
- [`.claude/rules/knowledge-wiki-ops.md`](.claude/rules/knowledge-wiki-ops.md) — ingest/query/lint the `knowledge/` vault; Graphify-first for codebase questions *(on demand)*. Always on: every substantial piece of work is filed in `knowledge/` before the session ends
- [`.claude/rules/ui-ux-states.md`](.claude/rules/ui-ux-states.md) — 44-state checklist, mandatory for any UI surface *(on demand: loads with UI files)*
- [`workflows/end-to-end-development/README.md`](workflows/end-to-end-development/README.md) — master pipeline: stages, artifacts, loop-backs, multi-stream dispatch (one orchestrating session, no agent-spawns-agent), review council, self-optimization
- [`.claude/rules/security.md`](.claude/rules/security.md)
- [`.claude/rules/git-workflow.md`](.claude/rules/git-workflow.md)
- [`.claude/rules/token-efficiency.md`](.claude/rules/token-efficiency.md)
- [`.claude/rules/prompt-engineering.md`](.claude/rules/prompt-engineering.md) — prompt skeleton (context, background, ordered steps, examples, input, reminder, output tags, prefill), anti-hallucination and iteration rules for every brief, agent, skill, rubric and product LLM call *(on demand; short form always on in `agent-coordination.md`)*
- [`.claude/rules/agent-coordination.md`](.claude/rules/agent-coordination.md)

## Agents

Personas in [`.claude/agents/`](.claude/agents/) (36, with frontmatter; per-stage map in [`docs/CATALOG.md`](docs/CATALOG.md)). Generic policies for anyone using the plugin: [`policies/`](policies/README.md). Invoke the minimum set the task needs — see `agent-coordination.md`. Don't spin up a specialist for a one-line fix.

## Skills / MCP / tools

See [`.claude/skills/inventory.md`](.claude/skills/inventory.md) for what's actually discovered-and-verified on this account, as of the last audit. Use what's relevant; don't call a tool because it exists. Install authorization: see [`policies/skill-installation-policy.md`](policies/skill-installation-policy.md) -- installing what an active project actually needs doesn't require asking first; a newly-discovered candidate with no active project need does.

Before a non-trivial task, look up the job in [`registry/skill-map.yaml`](registry/skill-map.yaml) (via the `skill-router` skill): use its one primary, the fallback only if the primary can't do it, never two skills for the same step, and add a gap when no job fits.

Before a substantial task, infer its engineering domain(s) from the task itself (never ask the user to name FE/BE/etc) using [`registry/SKILL_CLASSIFICATION.md`](registry/SKILL_CLASSIFICATION.md), then check `registry/skills.yaml` / `tools.yaml` / `agents.yaml` for entries whose `primary_domain`/`secondary_domains` match. A domain match is a candidate, not an automatic invoke -- confirm the specific skill actually fits before calling it.

## Harness and registries

Reusable development/quality-engineering modules live in [`harness/`](harness/README.md) -- read its status table before assuming a module is a working engine; several are policy pointers to tools that already exist (platform Agent/Workflow tools, Graphify) rather than new software. Skill/tool/MCP/agent/methodology/model-tier decisions are in [`registry/`](registry/) -- check `last_reviewed` and `decision` fields before trusting an entry as current.

## Starting a new project

Follow [`workflows/project-initialization/README.md`](workflows/project-initialization/README.md). Spec and architecture decisions (ADR) come before implementation for anything non-trivial — see `architecture.md`. Trivial fixes/typos don't need the full gate. Each project is isolated per [`projects/README.md`](projects/README.md)'s convention -- its own repo, branches, ADRs, secrets; only standards/templates/registries are shared from here.
