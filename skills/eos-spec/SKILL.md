---
name: eos-spec
description: Write the design doc and get it reviewed by a fresh goldfish subagent. Use when the user says "design this", "write a spec", "technical spec", "plan the implementation", "elephant goldfish review", "review my plan before building", or when docs/eos/PRD.md exists but docs/eos/design.md does not. Stages 2 and 3, mandatory before any non-trivial implementation.
argument-hint: "[path to PRD, default docs/eos/PRD.md]"
allowed-tools: Read Write Edit Glob Grep Agent
---

# EOS spec: stages 2 and 3, design plus goldfish review

Elephant = this session (full context) drafts the design. Goldfish = a fresh subagent with no memory reads ONLY the design file and judges it cold.

## Artifacts you must write

| File | Content |
|---|---|
| `docs/eos/design.md` | design doc, template `${CLAUDE_PLUGIN_ROOT}/templates/technical-specification/tech-spec-template.md` |
| `docs/eos/test-plan.md` | acceptance criteria and tests, template `${CLAUDE_PLUGIN_ROOT}/templates/test-plan/test-plan-template.md` |
| `docs/eos/goldfish-review.md` | one section per review round: round number, verdict, reasons |

## Procedure

1. Read `docs/eos/PRD.md` and `docs/eos/project.yaml`. If the PRD is missing, stop and send the user to `/engineering-os:eos-init`.
1a. Clarify. List every requirement that is ambiguous, untestable or not in EARS form (`WHEN ... THE SYSTEM SHALL ...`). Ask the user up to 5 targeted questions in one batch, record answers in the PRD, and mark anything still open as an assumption. Do not design around a guess.
2. Draft `docs/eos/design.md`, scaled to the profile `size`. It must contain: problem, approach, at least two real alternatives with why each was rejected, risks, acceptance criteria per `REQ-n`, security requirements, data model and API contract where relevant. Write it to disk; never leave it only in chat.
3. Write `docs/eos/test-plan.md` with at least one test per acceptance criterion.
4. Count the round first: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/loops/round-counter.sh" goldfish` (exit 10 = cap reached: stop, see Stop conditions; `--reset` when a materially new design starts). Then dispatch the goldfish. Preferred: a separate Claude process with no memory, project settings or MCP servers:
   `bash "${CLAUDE_PLUGIN_ROOT}/scripts/goldfish/fresh-review.sh" docs/eos/design.md docs/eos/goldfish-review.md`
   It appends `## Round N (fresh session ...)` itself. Exit 3 means the `claude` CLI is unavailable or not signed in: say so and use the fallback below. The design text is sent to the model; it must not contain secrets.
   Fallback: one `Agent` call with a general-purpose subagent. Its prompt contains only the file path `docs/eos/design.md` and the checklist below. Do NOT pass this conversation, the PRD, or your opinion of the design. Instruct it to be read-only and to return a verdict.
   Checklist the goldfish applies:
   - Is the problem stated so a stranger understands it?
   - Is the approach the simplest that satisfies the stated requirements?
   - Are the alternatives real, and are rejections justified by evidence?
   - Are risks named with mitigations?
   - Is every acceptance criterion testable?
   - Any hidden assumption, missing failure mode, security gap or scope creep?
   Required verdict format: `VERDICT: APPROVED | REVISE | REJECT` then numbered reasons.
5. (Fallback path) Append the verdict and reasons to `docs/eos/goldfish-review.md` as `## Round N`. Quote the goldfish; do not soften it.
6. Gate:
   - `APPROVED`: tell the user the next step is `/engineering-os:eos-adr`.
   - `REVISE` or `REJECT`: revise the design, then dispatch a NEW goldfish (never the same one; it now has memory). Increment the round.
7. If `profile.risk` is `regulated`, also record in the design which compliance regime applies; the ADR must carry the compliance line.

## Before leaving this stage (analyze)

After approval and before `/engineering-os:eos-adr`, check consistency across PRD, design and test plan: every `REQ-n` has a design section and a test-plan entry, and no design element lacks a requirement. Once `docs/eos/tasks.md` exists, `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/validate/trace.py" --root .` checks this mechanically.

## Stop conditions

- Three consecutive non-approvals on the same requirement: stop revising. Either pick a materially different alternative already listed in the design, or escalate to the user. Never resubmit the same design with cosmetic rewording.
- A goldfish finds the requirement itself unviable: loop back to `/engineering-os:eos-init` with a new PRD.
- No implementation begins on a design that is rejected or not yet reviewed, regardless of time pressure.

## Notes

- Only the design is the goldfish's input. If it asks for context, that is itself a finding: the design is not self-contained.
- The goldfish is a dispatched leaf subagent. It never spawns further agents.

## Agents and policies

- Dispatch (plugin agents, as `engineering-os:<name>`): spec-writer (drafts design.md and test-plan.md), plan-reviewer (the goldfish fallback when `fresh-review.sh` exits 3: dispatch a NEW one each round). Only this main session dispatches; agents never spawn agents.
- Policies that apply, in `${CLAUDE_PLUGIN_ROOT}/policies/`: `delivery-loops` (goldfish cap 3), `definition-of-done`, `human-approval-points`.
