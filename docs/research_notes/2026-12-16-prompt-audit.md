# Prompt audit: instruction files, 2026-12-16

Scope: `CLAUDE.md`, `.claude/rules/`, `.claude/agents/`, `skills/*/SKILL.md`, `policies/agent-orchestration.md`, `policies/model-routing.md` and `workflows/end-to-end-development/README.md`. Target model: Claude Opus 5.5 (the model that ran the audit; no model was named). Method: the `prompt-audit` guide in Anthropic's `claude-api` skill, prompted by Anthropic's article "Unhobbling Agent Harnesses" (Lance Martin, 2026-12-08, claude.dev/blog/unhobbling-agent-harnesses).

Assumptions: provenance comes from each file's own "adopted ... per explicit user instruction" lines, because the local git (2.43) is older than the guide's blame commands need. No prompt, test or script was run to measure behaviour.

.env files, credential files, private keys, and a coding agent's settings and MCP files are outside this audit, so a prompt or model ID kept in one may not have been checked.

## What the article says to drop, and what this repo already had

| Pattern (article figure, toy benchmark) | Found here? |
|---|---|
| Forced delegation to sub-agents (about +55% cost) | Yes: F1 |
| A check after every step (reviewer on every call, about +89%) | Partly: F2 (prose rule only) |
| Re-verifying work after it was done (about +23%) | No prose ritual; the per-iteration checks are scripts (`guard-tests.sh`), kept |
| "Think step by step", reasoning scaffolds, "be extra careful" boosters | None found |
| Outdated rules and history narratives | Yes: F4 |
| Overlapping instructions | Yes: F5 |

## Findings (proposed in this PR)

| # | Location | Pattern | Why it is obsolete | Confidence | Action |
|---|---|---|---|---|---|
| F1 | `.claude/rules/agent-coordination.md:11` | Delegation mandate: the orchestrator "does not implement directly once the step count passes trivial" | Contradicts the same file's line 3 and `policies/agent-orchestration.md` ORCH-R2 (minimum agent set). Current models do this work well in one session; forced hand-offs rebuild context and add cost. Keeps the user's 2026-11-24 ask: parallelize whatever can run in parallel | High | Dispatch when it buys parallelism or a fresh context; otherwise implement directly |
| F2 | `.claude/rules/coding-standards.md:14` | Check after every step | One check of the final result against a stated done condition catches the same defects at lower cost; intermediate checks stay where a later step depends on them | Medium (external guideline adopted as mandatory) | Rewrite to goal plus final check |
| F3 | `.claude/rules/token-efficiency.md:11` | Names parallelizing as a cost lever | Parallel agents cut wall-clock time, not tokens. Effort (ROUTE-R6) and dropping rituals are the cost levers | Medium | Rewrite the sentence |
| F4 | `workflows/end-to-end-development/README.md:5, 36, 61, 63, 113` | History narrative, stale count, stale conflicts | Revision history belongs in `knowledge/log.md`; "30 in total" contradicts the 36 agent files; the secret-scanning and branch-protection conflicts were settled on 2026-11-26 (`security.md`, BRANCH-R3, gate step 63); session-relative claims ("this session", "earlier in this same conversation") read as current to every later session | High | Trim to current facts and pointers |
| F5 | `CLAUDE.md:52-54` | Two lookups before every task | The skill map (added 2026-12-13) already routes jobs; the domain scan now runs only when no job fits | Medium | Make the domain scan the fallback |

## Flagged, not changed

- Stacked review at stage 8 (`skills/eos-review`): parallel reviewers, then an adversarial verifier on every critical or high finding, then goldfish and elephant. This checks the final result once per change, which the article supports, but it is three layers deep. Candidate for measurement: log how often the verifier changes a verdict and drop a layer that never does.
- Gate 0 goldfish review and the rule that every non-trivial project walks every stage: user-mandated approval gates, kept.
- `policies/model-routing.md` tier table names model classes (haiku, sonnet, opus); it already sets effort by task (ROUTE-R6). No change.

## Not checked

Plugins installed on the user's PC (ECC, superpowers and others), `~/.claude/CLAUDE.md`, and other repositories. Those need `/doctor prompt-audit` run on the PC.

This audit did not run your code or prompts, so it has not measured what any change does on your project. Test each change before you rely on it.
