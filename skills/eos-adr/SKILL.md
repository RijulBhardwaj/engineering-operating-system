---
name: eos-adr
description: Choose an architecture and record it as an ADR. Use when the user says "which architecture", "compare options", "write an ADR", "architecture decision", "pick a stack", "should we use X or Y", or when the design is approved and no accepted ADR exists. Stage 4. Also decides whether a change is trivial enough to skip the ADR.
argument-hint: "[decision topic]"
allowed-tools: Read Write Edit Glob Grep Bash(mkdir *) Bash(python3 *) Bash(bash *) AskUserQuestion Agent
---

# EOS adr: stage 4, architecture and decision record

Rules: `${CLAUDE_PLUGIN_ROOT}/policies/architecture-policy.md` (ARCH-R2 to R4).

## Artifacts you must write

| File | Content |
|---|---|
| `docs/eos/adr/ADR-NNNN-<slug>.md` | one ADR per significant decision, from `${CLAUDE_PLUGIN_ROOT}/templates/architecture-decision-record/adr-template.md` |
| `docs/eos/verdicts/ADR-NNNN-<slug>.goldfish.<round>.json` | review verdict, written only by `verdict.py` |

Number ADRs sequentially from the highest existing `ADR-NNNN` in `docs/eos/adr/` (start at 0001).

## Trivial-change exemption (the only one)

No ADR is needed for: a typo, a one-line fix, or a mechanical rename. Say which exemption applies and stop. Project size, "it is small", "it is a prototype" and deadlines are NOT exemptions. A new service, a new dependency with lock-in, a data-model change, an auth or trust-boundary change, or a meaningful refactor always needs an ADR.

## Procedure

1. Check the design review is current: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/gate/verdict.py check --artifact docs/eos/design.md --require goldfish,elephant`. If it exits non-zero (`STALE`, `MISSING`, `NOT_APPROVED`), stop and send the user to `/engineering-os:eos-spec`.
2. Ambiguity pass. Read `docs/eos/design.md` and `docs/eos/PRD.md`. If the decision depends on a number the PRD does not give (users, data volume, budget, team skills, deadline), ask one specific question per number with options and a default. Do not assume.
3. List only the alternatives that are actually relevant (for example modular monolith, microservices, event-driven, serverless, layered, hexagonal). At least two; do not pad.
4. Decision drivers: write each driver as a measurable requirement and cite its `REQ-n` or `NFR-n`. Score each option against the drivers and against functional fit, scalability, performance, reliability, security, maintainability, complexity, dev speed, ops overhead, cost and lock-in. Default to the simplest option that meets the real requirement.
5. Where uncertainty is material, run a spike or prototype and record the result under "Validation evidence". An attractive but unvalidated option is marked as such.
6. If the decision is large, dispatch the `software-architect` agent to draft alternatives; you remain the author and write the file.
7. Write the ADR with every template field. Status is `Proposed`, one value only. The Alternatives table gives every rejected option a "Rejected because" reason. Consequences include at least one negative. Fill Confirmation: how compliance will be checked (a test id, a lint or a review check). For `risk_tier: high`, add a compliance line (regime, what the decision does to meet it, who signs off) under Rationale.
8. Lint: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/validate/adr_lint.py --root . --file docs/eos/adr/<file>.md`. Fix errors and re-run until exit 0.
9. Fresh review: dispatch `design-goldfish` with only the ADR path. Pipe its reply, unedited:
   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/gate/verdict.py write --artifact docs/eos/adr/<file>.md --role goldfish --rubric ${CLAUDE_PLUGIN_ROOT}/policies/architecture-policy.md <<'REPLY'
   <the reply, verbatim>
   REPLY
   ```
   On `REVISE` or `REJECTED`, fix and dispatch a new agent. At three non-approved rounds `verdict.py check --artifact docs/eos/adr/<file>.md --require goldfish` exits 10: stop and tell the user.
10. Ask the user to accept. Only on explicit human approval: set `Status: Accepted` and `Approver:` to that person (the author may not approve their own ADR), ask the user to commit the file, then run `/engineering-os:eos-approve` with scope `adr:<n>` to record the approval against HEAD. Never write the approval record yourself. Without approval leave `Proposed`.
11. Re-run `bash ${CLAUDE_PLUGIN_ROOT}/scripts/gate/design-gate.sh --no-verdict --root . --docs docs/eos` so `adr_lint.py`, `trace.py` and the other lints see the accepted ADR. If the ADR changed design decisions, update `design.md`; that makes the design verdicts stale, so return to `/engineering-os:eos-spec`.
12. Next step: `/engineering-os:eos-build-loop`.

## Superseding

An Accepted ADR is authoritative. If the plan or code contradicts it, do not drift. Write a new ADR with `Supersedes: ADR-NNNN`, set the old one to `Superseded by ADR-NNNN`, and get approval. Two Accepted ADRs on the same topic fail `adr_lint.py`.

## Stop conditions

- Review finds the plan unworkable under any alternative: loop back to `/engineering-os:eos-spec`; do not patch the ADR around a bad plan.
- The user declines every alternative: record `Rejected` and ask for direction.
- Do not start implementation here.

## Agents and policies

- Dispatch (plugin agents, as `engineering-os:<name>`): software-architect (alternatives, scoring, ADR). Only this main session dispatches; agents never spawn agents.
- Policies that apply, in `${CLAUDE_PLUGIN_ROOT}/policies/`: `definition-of-done`, `human-approval-points` (superseding an ADR).
