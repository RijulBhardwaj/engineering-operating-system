# Specification-driven development (stages 1-3)

Plugin skill: `/engineering-os:eos-spec`. Pipeline position: stages 1 (requirements), 2 (plan, "elephant") and 3 (goldfish plan review) in [`../end-to-end-development/README.md`](../end-to-end-development/README.md). Rule source: `.claude/rules/architecture.md` (Spec-driven, Gate 0).

| | |
|---|---|
| Inputs | A user request, or the PRD from `eos-init`. |
| Steps | 1. Write requirements, scaled to the project profile (`size`). 2. Write a design doc: problem, approach, alternatives, risks, acceptance criteria. 3. Dispatch a fresh subagent with no chat history to review the design doc cold (goldfish). 4. Record the verdict next to the doc. |
| Outputs | Requirements doc, design doc, goldfish verdict (approve, revise with reasons, reject with reasons), all under the project's `docs/eos/`. Templates: `templates/PRD/`, `templates/technical-specification/`. |
| Loop edges | Goldfish rejects: redraft (stage 2) and use a new goldfish, never the same one. Plan found unviable at stage 2/3: back to stage 1. |
| Exit criteria | A goldfish approval is recorded. Without it, do not start `eos-adr` or `eos-build-loop`. |
| Exemption | Typo, one-line fix, mechanical rename (the trivial-change rule in `architecture.md`). |
| Limits | The goldfish is the same model family as the author. It catches framing blind spots, not model-wide ones. Final sign-off on consequential decisions stays human. |

Factory stage detail (entry, exit commands, caps, escalation): [factory-stages](../factory-stages/README.md#stage-3-design-review). Index: [workflows](../README.md).
