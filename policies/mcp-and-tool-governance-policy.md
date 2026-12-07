# MCP and Tool Governance Policy

Rule ID prefix: `MCP`. Status: proposal v1. Complements `agent-permissions.md` and `skill-installation-policy.md`.

## Purpose

Treat every MCP server and agent tool as privileged code with an owner, a scope and a review date.

## Scope

MCP servers (`registry/mcp-servers.yaml`, `.mcp.json`), and tools granted to agents that fetch URLs or run shell commands.

## Rules

| ID | Rule | Enforcement | Basis | Waiver |
|---|---|---|---|---|
| MCP-R1 | Only servers on the allow list may be configured; each entry records owner, version pin and granted scopes. | `scripts/validate/schemas.py` | R-C s9 item 3 (S20) | yes |
| MCP-R2 | No wildcard MCP scopes or tool grants. | `scripts/validate/permissions_lint.py` | R-C s4 gate 8 (S20) | yes |
| MCP-R3 | No token passthrough: a token is issued for the server it is used with, with the minimum scopes, widened progressively. | manual (owner: security-engineer) | R-C s2 (S20) | no |
| MCP-R4 | A local server runs sandboxed with restricted filesystem and network; the exact start command is shown and consented to at install. | manual (owner: security-engineer) | R-C s2 (S20) | yes |
| MCP-R5 | A change to `.mcp.json` needs a human approval record. | `scripts/hooks/config_change.py`, `scripts/gate/approvals-check.py` | R-C s4 gate 7 | no |
| MCP-R6 | Open-ended tools (shell, URL fetch) are not granted to an agent unless its task needs them; reviewer agents never get them. | `scripts/validate/agents_lint.py` | R-C s2 (S14) | yes |
| MCP-R7 | A server that fetches URLs blocks private and link-local addresses (SSRF). | manual (owner: security-engineer) | R-C s2 (S20) | yes |
| MCP-R8 | The allow list is reviewed quarterly; entries with no owner or no recent use are removed. | manual (owner: security-engineer) | R-C s9 item 3 | yes |

## Rationale

See [R-C security and governance](../docs/research/R-C-security-governance.md) section 2 (MCP security practices, excessive agency prevention), section 5 (malicious or compromised MCP server) and section 9 item 3. The 2025-06-18 MCP security best-practices page (S20) is the source for MCP-R3, R4 and R7; the quarterly period is a proposal.

## Exceptions

Waivers per [exceptions-and-waivers-policy.md](exceptions-and-waivers-policy.md); MCP-R3 and R5 cannot be waived.
