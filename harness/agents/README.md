# Agents

**Status: implemented.** 15 personas in `.claude/agents/*.md`; the plugin points its `agents` path at that folder, so they are not duplicated. Index and model-tier policy: `registry/agents.yaml`. Coordination rules: `.claude/rules/agent-coordination.md`. Used by `eos-review` (reviewers, gatekeeper) and `eos-build-loop` (task owners).
