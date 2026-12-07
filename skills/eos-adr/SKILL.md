---
name: eos-adr
description: Choose an architecture and record it as an ADR. Use when the user says "which architecture", "compare options", "write an ADR", "architecture decision", "pick a stack", "should we use X or Y", or when the design is goldfish-approved and no accepted ADR exists. Stage 4. Also decides whether a change is trivial enough to skip the ADR.
argument-hint: "[decision topic]"
allowed-tools: Read Write Edit Glob Grep Bash(mkdir *) Agent
---

# EOS adr: stage 4, architecture and decision record

## Artifacts you must write

| File | Content |
|---|---|
| `docs/eos/adr/ADR-NNNN-<slug>.md` | one ADR per significant decision, from `${CLAUDE_PLUGIN_ROOT}/templates/architecture-decision-record/adr-template.md` |

Number ADRs sequentially from the highest existing `ADR-NNNN` in `docs/eos/adr/` (start at 0001).

## Trivial-change exemption (the only one)

No ADR is needed for: a typo, a one-line fix, or a mechanical rename. Say which exemption applies and stop. Project size, "it is small", "it is a prototype" and deadlines are NOT exemptions. A new service, a new dependency with lock-in, a data-model change, an auth or trust-boundary change, or a meaningful refactor always needs an ADR.

## Procedure

1. Read `docs/eos/design.md` and `docs/eos/goldfish-review.md`. If the latest verdict is not `APPROVED`, stop and send the user to `/engineering-os:eos-spec`.
2. List only the alternatives that are actually relevant (for example modular monolith, microservices, event-driven, serverless, layered, hexagonal). Do not pad.
3. Score each against: functional fit, scalability, performance, reliability, security, maintainability, complexity, dev speed, ops overhead, cost, lock-in. Default to the simplest option that meets the real requirement and realistic growth.
4. Where uncertainty is material, run a spike or prototype and record the result under "Validation evidence". An attractive but unvalidated option is marked as such.
5. For `profile.risk: regulated`, add an explicit compliance line (regime, what the decision does to meet it, who signs off).
6. If the decision is large, dispatch the `software-architect` persona (read `${CLAUDE_PLUGIN_ROOT}/.claude/agents/software-architect.md` and pass its contract to a general-purpose subagent) to draft alternatives; you remain the one who decides and writes the file.
7. Write the ADR with every template field: ID, title, date, status, context, problem, requirements, alternatives (table), evaluation criteria, decision, rationale, trade-offs, risks, consequences, validation evidence, related specs/ADRs.
8. Ask the user to accept. Set `Status: Accepted` only on explicit user approval; otherwise leave `Proposed`.
9. Next step: `/engineering-os:eos-build-loop`.

## Superseding

An Accepted ADR is authoritative. If the plan or code contradicts it, do not drift. Write a new ADR, set the old one to `Superseded by ADR-NNNN`, and get sign-off.

## Stop conditions

- Review finds the plan unworkable under any alternative: loop back to `/engineering-os:eos-spec`; do not patch the ADR around a bad plan.
- The user declines every alternative: record `Rejected` and ask for direction.
- Do not start implementation here.

## Agents and policies

- Dispatch (plugin agents, as `engineering-os:<name>`): software-architect (alternatives, scoring, ADR). Only this main session dispatches; agents never spawn agents.
- Policies that apply, in `${CLAUDE_PLUGIN_ROOT}/policies/`: `definition-of-done`, `human-approval-points` (superseding an ADR).
