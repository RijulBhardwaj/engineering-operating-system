---
type: index
tags: [claude-harness, skills, routing]
date: 2026-12-13
---

# Skill map

Which skill, plugin or tool to use for each job. The source of truth is [`registry/skill-map.yaml`](../../../registry/skill-map.yaml); this page is the vault view of it, so a session doing a `query` here lands on the same answer. The [`skill-router`](../../../skills/skill-router/SKILL.md) skill reads the YAML at the start of a task, uses the one primary, and logs the result to [`observability/skill-usage/`](../../../observability/skill-usage/README.md). The checker [`scripts/validate/skill_map_lint.py`](../../../scripts/validate/skill_map_lint.py) fails CI when an installed plugin has no entry or a job has no single primary.

## The routing rule

Before any non-trivial task, look up the job. Use its primary. Use the fallback only when the primary can't do it here, and say why. Never run two skills for the same step. If no job fits, do the work and add a gap. EOS lifecycle work goes to the `eos` router first.

## Jobs

Status shows the primary's install state and how it was checked: `repo` and `registry` were read in this repo on 2026-12-13, `official-source` in Anthropic's own repos that day, `pc-unverified` still needs the PC inventory run.

| Job | Primary | Fallback | Don't stack | Status |
|---|---|---|---|---|
| Start a project, write a PRD | `eos-init` | `addyosmani-agent-skills` | `ecc` | enabled, repo |
| Design doc, test plan, review it | `eos-spec` | `egm` | `superpowers` | enabled, repo |
| Pick an architecture, write an ADR | `eos-adr` | `ecc` | `addyosmani-agent-skills` | enabled, repo |
| Threat model | `eos-threat-model` | `ecc` | none | enabled, repo |
| Design tests first | `eos-test-design` | `addyosmani-agent-skills` | none | enabled, repo |
| Test-first build, one task | `eos-tdd` | `superpowers` | `ecc` | enabled, repo |
| Build many files in parallel | `eos-build-loop` | `superpowers` | `ecc` | enabled, repo |
| Debug, root cause first | `eos-debug` | `superpowers` | `ecc` | enabled, repo |
| Refactor without changing behaviour | `eos-refactor` | `chisle` | `ponytail` | enabled, repo |
| Review a change | `eos-review` | `addyosmani-agent-skills` | `ecc` | enabled, repo |
| Prove it works before saying done | `eos-verify` | `eos-validate` | none | enabled, repo |
| Ship, PR, deploy, monitor | `eos-ship` | none | none | enabled, repo |
| Incident and postmortem | `eos-incident` | none | none | enabled, repo |
| Understand a codebase | `graphify` | `floorplan` | none | enabled, registry |
| Design or redesign a UI | `example-skills:frontend-design` | `impeccable` | `ui-ux-pro-max`, `taste-skill` | enabled, registry |
| Remove the AI look from a screen | `unslop` | `impeccable` | none | enabled, registry |
| Motion and transitions | `design-motion-principles` | `transitions-dev` | none | enabled, registry |
| UI state coverage (44 states) | `ui-ux-states` | none | none | enabled, repo |
| Browser automation, test a web app | `playwright-mcp` | `obscura`, `example-skills:webapp-testing` | none | enabled, registry |
| Drive desktop apps | `agent-desktop` | `computer-use` | none | enabled, registry |
| PDF, slides, documents | `kami` | `document-skills` | none | enabled, registry |
| Cloudflare Workers deploy | `cloudflare-skills` | none | none | enabled, registry |
| Images and video generation | `higgsfield` | none | none | registered-not-authed, pc-unverified |
| Edit or render a short video | `remotion-superpowers` | `ffmpeg` | none | enabled, registry |
| Windows and PowerShell work | `powershell-skills` | none | none | enabled, registry |
| Setup audit of a repo | `claude-code-setup` | none | none | candidate, official-source |
| Trending research, last 30 days | `last30days` | none | none | candidate, pc-unverified |
| Write or tune a skill and measure it | `example-skills:skill-creator` | none | none | enabled, registry |
| Poster, card or static visual | `example-skills:canvas-design` | `example-skills:theme-factory` | none | enabled, registry |
| Co-write a spec, proposal or decision doc | `example-skills:doc-coauthoring` | `eos-spec` | none | enabled, registry |
| Build an MCP server | `example-skills:mcp-builder` | none | none | enabled, registry |

## Official Anthropic items not in the setup yet

Read on 2026-12-13 in anthropics/skills (19 skills), anthropics/claude-plugins-official (41 Anthropic-built plugins, plus 275 partner plugins it lists) and anthropics/knowledge-work-plugins (17 Anthropic-built plugins). Candidates only: nothing here is installed until the user says yes.

- **claude-code-setup:** in the Dec 12 install-now list (`official:claude-plugins-official/claude-code-setup`)
- **last30days:** in the Dec 12 install-now list (`plan:2026-12-12`)
- **document-skills:** docx, pdf, pptx, xlsx (`official:anthropic-agent-skills/document-skills`)
- **session-report:** HTML report of tokens, cache, subagents, skills, costliest prompts from local transcripts (`official:claude-plugins-official/session-report`)
- **claude-md-management:** see the map entry (`official:claude-plugins-official/claude-md-management`)
- **hookify:** see the map entry (`official:claude-plugins-official/hookify`)
- **pyright-lsp:** needs the pyright binary (npm or pip) (`official:claude-plugins-official/pyright-lsp`)
- **typescript-lsp:** needs typescript-language-server (npm) (`official:claude-plugins-official/typescript-lsp`)
- **playground:** see the map entry (`official:claude-plugins-official/playground`)
- **security-guidance:** runs model reviews on Stop and on commit, so it uses tokens (`official:claude-plugins-official/security-guidance`)
- **marketing:** content-creation, draft-content, seo-audit, brand-review; bundles remote MCP servers that stay unauthenticated unless signed in (`official:knowledge-work-plugins/marketing`)

## Gaps

What the nightly scout searches for:

- **token-usage-report:** no usage meter beyond /usage; session-report is the official candidate (since 2026-12-10)
- **claude-md-upkeep:** CLAUDE.md audits are by hand; claude-md-management is the official candidate (since 2026-12-13)
- **guard-hooks-from-rules:** hooks are written by hand; hookify is the official candidate (since 2026-12-13)
- **code-intelligence:** no language server plugins; pyright-lsp and typescript-lsp are the official candidates (since 2026-12-13)
- **linkedin-content:** no content skill; marketing (official) is the candidate (since 2026-12-13)
- **concept-explainers:** interactive explainers are built by hand; playground (official) is the candidate (since 2026-12-13)
- **mobile:** everything-claude-code-mobile installed with no mobile project (since 2026-12-13)

## Related

- [[claude-harness/_index|Claude harness rules]]
- [[_master-index|Master index]]
