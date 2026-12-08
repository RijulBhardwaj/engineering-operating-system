# Skill/Tool Installation Authorization

Rule ID prefix: `SKILLINST`. Status: proposal v1. Standing rule set 2026-10-31; it supersedes the "needs per-item review before install" default in `registry/skills.yaml` for the case in SKILLINST-R1. MCP servers are also governed by `mcp-and-tool-governance-policy.md`.

## Purpose

Let a needed skill, tool, MCP server or plugin be installed without asking each time, while keeping inspection and registry records mandatory.

## Scope

Skills, tools, MCP servers, plugins and hooks installed for this plugin or a registered project.

## Rules

| ID | Rule | Enforcement | Basis | Waiver |
|---|---|---|---|---|
| SKILLINST-R1 | Installing an item that is needed to build or maintain an active project (registered in `projects/project-registry.yaml`) is authorized without asking each time. | manual (owner: engineering-lead) | existing policy | yes |
| SKILLINST-R2 | Before every install: inspect the source (read what it does), check compatibility and dependencies, and record the decision and evidence in `registry/skills.yaml` or `registry/tools.yaml`. | `scripts/validate/schemas.py` | existing policy; R-C s2 stage 9 | yes |
| SKILLINST-R3 | Ask first for: a new item discovered independently, anything requesting broad permissions (tool-call interception, unrestricted filesystem or network) whatever its source, and anything with no active project need. | manual (owner: engineering-lead) | existing policy; R-C s5 (S20) | no |
| SKILLINST-R4 | Daily discovery is a manual research task: report candidates, wait for a yes, install nothing. `scripts/discovery/registry-refresh-check.sh` only checks existing entries for staleness. | `scripts/discovery/registry-refresh-check.sh` | existing policy | yes |
| SKILLINST-R5 | A new feature or resource handed over by the user is classified (skill, MCP server, plugin, tool, infrastructure, per `schemas/registry-entry.schema.json`) and added to the matching registry file. | `scripts/validate/schemas.py` | existing policy | yes |
| SKILLINST-R6 | A classified item is live inventory from that moment: use it where relevant and keep its registry decision current. | `scripts/validate/schemas.py` | existing policy | yes |

## Rationale

See [R-C security and governance](../docs/research/R-C-security-governance.md) section 5 (malicious or compromised MCP server or startup command) and section 8 (intake for skills, MCP servers and plugins is the closest existing coverage of MCP governance). The rules restate the standing authorization; they do not widen it.

## Enforcement

- SKILLINST-R4: Staleness check of registry entries. Path: `scripts/discovery/registry-refresh-check.sh` (existing).
- SKILLINST-R1, R3: PreToolUse hook, on by default: asks before publish and deploy commands. Path: `scripts/hooks/guard_bash.py` (existing).

## Exceptions

Waivers per [exceptions-and-waivers-policy.md](exceptions-and-waivers-policy.md); SKILLINST-R3 cannot be waived.
