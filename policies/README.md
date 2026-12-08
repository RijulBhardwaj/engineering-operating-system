# Policies

Binding rules for every project built with this plugin. Each policy states its scope, numbered rules (`PREFIX-R<n>`), an enforcement table naming the script, hook or review that checks each rule, and how to waive it. Rule IDs are unique across files and are validated by `scripts/validate/policies_lint.py`. `DIGEST.md` is the one-page summary printed at session start. Numeric limits live in `factory-thresholds.yaml`; waivers follow `exceptions-and-waivers-policy.md`.

## Process

| File | Prefix | Summary |
|---|---|---|
| requirements-policy.md | REQ | Requirements in EARS form with ids and acceptance criteria |
| architecture-policy.md | ARCH | Alternatives compared, ADR for significant decisions |
| design-review-policy.md | DREV | Cold goldfish review of plans and designs before building |
| testing-policy.md | TEST | Test pyramid, red then green, mutation score, no skipped-as-passed |
| flaky-test-policy.md | FLAKY | Repeat runs, quarantine and fix of flaky tests |
| commit-policy.md | COMMIT | Conventional Commits, atomic commits, no `--no-verify` |
| branch-protection.md | BRANCH | Protected main, required checks, no force-push |
| documentation-policy.md | DOC | Docs match reality, updated in the same change |
| definition-of-done.md | DOD | Done criteria per stage and per change |
| delivery-loops.md | LOOP | Loop caps, circuit breakers, loop-back table |

## Security and governance

| File | Prefix | Summary |
|---|---|---|
| security-policy.md | SEC | Baseline security rules every project inherits |
| secure-sdlc-policy.md | SSDLC | Security controls per lifecycle stage and risk tier |
| dependency-policy.md | DEP | Justified dependencies, licences, audits |
| supply-chain-policy.md | SUPPLY | Lockfiles, SBOM, provenance, typosquat checks |
| ci-hardening.md | CI | Hardened workflows, pinned actions, least-privilege tokens |
| data-handling-policy.md | DATA | PII classes, classification, synthetic test data, log redaction, third parties |
| data-retention.md | RET | Append-only logs, retention periods, deletion |
| ai-governance-policy.md | AIGOV | Internal controls for AI use |
| exceptions-and-waivers-policy.md | WAIVER | Time-boxed, approved, auditable exceptions |
| human-approval-points.md | HAP | Actions that always need explicit human approval |

## Delivery and operations

| File | Prefix | Summary |
|---|---|---|
| progressive-delivery.md | PD | Deploy, rollback, feature flags, versioning, changelog |
| migration-safety.md | MIG | Reversible, staged data and schema migrations |
| nfr-slo-policy.md | NFR | Non-functional requirements and service level objectives |
| incident-policy.md | INC | Severity, response, postmortem |
| budget-and-cost-policy.md | BUDGET | Time and cost caps, escalation on reaching a cap |
| factory-thresholds.yaml | n/a | Single source for numeric limits read by scripts |

## Agents

| File | Prefix | Summary |
|---|---|---|
| agent-orchestration.md | ORCH | One orchestrator, no nested agents, evidence, fresh reviewers |
| agent-permissions.md | AGENT-PERM | Least-privilege tool scope per agent role |
| model-routing.md | ROUTE | Model tier per task; escalate only on evidence |
| context-budget.md | CTX | Lean main session, checkpoints, honest token figures |
| ai-code-tagging.md | TAG | Label AI-generated commits and PRs; reviewer focus |
| mcp-and-tool-governance-policy.md | MCP | Scoped MCP servers and tools |
| skill-installation-policy.md | SKILLINST | When skills, tools and plugins may be installed |
