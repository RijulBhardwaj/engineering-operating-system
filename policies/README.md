# Policies

Binding rules for every project built with this plugin. Each file ends with a "Checked by" section naming the script, hook or review that enforces it. `DIGEST.md` is the one-page summary.

| File | Summary |
|---|---|
| DIGEST.md | One-page list of the non-negotiables, for session start |
| agent-orchestration.md | One orchestrator, no nested agents, evidence, fresh reviewers |
| agent-permissions.md | Least-privilege tool scope per agent role |
| ai-code-tagging.md | Label AI-generated commits and PRs; reviewer focus |
| branch-protection.md | Protected main, required checks, no force-push |
| commit-policy.md | Conventional Commits, atomic, attribution |
| context-budget.md | Keep the main session lean; checkpoints; honest token figures |
| data-handling.md | PII classes, synthetic test data, log redaction, third parties |
| data-retention.md | Append-only logs, retention periods, deletion |
| definition-of-done.md | Done criteria per stage and per change |
| delivery-loops.md | Loop caps, circuit breakers, loop-back table |
| dependency-policy.md | Lockfiles, pinning, licence allowlist, audits |
| documentation-policy.md | Docs match reality, updated in the same change |
| human-approval-points.md | Actions that always need explicit human approval |
| model-routing.md | Model tier per task; escalate only on evidence |
| security-policy.md | Baseline security rules all projects inherit |
| skill-installation-policy.md | When skills and tools may be installed |
| testing-policy.md | Test pyramid, edge cases, no skipped-as-passed |
