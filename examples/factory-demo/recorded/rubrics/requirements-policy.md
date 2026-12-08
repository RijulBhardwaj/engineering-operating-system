# Requirements policy

Policy ID prefix: `REQ`. Status: proposal, enforced by the planned design gate. Version 1.

## Scope

Applies to every PRD (`docs/eos/PRD.md`) and to every requirement an agent derives from a user request, at all profile sizes. Size scales depth, never removes the stage.

## Rules

- **REQ-R1** Every functional requirement has a unique ID `REQ-<n>`, IDs are contiguous, and each requirement is one sentence containing `shall`.
- **REQ-R2** Requirements use an EARS pattern (`While`, `When`, `If/Then`, `Where`, or the plain `shall` form) so that actor, trigger and response are explicit. A deviation is a warning, not a failure.
- **REQ-R3** Requirement text contains no unquantified vague term (fast, easy, user-friendly, scalable, robust, secure, modern, "etc", "as needed", "appropriate") unless it carries a number or a reference.
- **REQ-R4** The PRD states goals and at least one non-goal, at least one success metric with a numeric target and unit, and an Assumptions table with an owner and status per row.
- **REQ-R5** Open questions are listed with an owner and a blocking or non-blocking flag. A blocking open question fails the gate.
- **REQ-R6** The agent reads the codebase before asking the user, and asks only behaviour or failure-mode questions. It does not guess a silent assumption: an assumption is written into the Assumptions table.
- **REQ-R7** Security requirements from policy or law are identified in the PRD once and traced onward, not restated per feature.

## Enforcement

| Rule | Mechanism | Path | Status |
|---|---|---|---|
| REQ-R1, R2, R3, R4, R5 | PRD lint | `scripts/validate/prd_lint.py` | planned (G-020) |
| REQ-R1 | Requirement to test trace | `scripts/validate/trace.py` | planned (G-021) |
| REQ-R4, R5 | Design gate runs the lint under `lite` | `scripts/gate/design-gate.sh` | planned (G-037) |
| REQ-R6 | Elicitation step in skill | `skills/eos-init/SKILL.md` | existing, edit planned (G-045) |
| REQ-R7 | Threat model lint | `scripts/validate/threat_lint.py` | planned (G-025) |

## Rationale

Underspecified tasks are rarely clarified by agents unprompted, and specific behavioural questions recover most of the loss (R-A stage A, source S21). EARS and a fixed ID scheme make requirements testable and traceable (R-A stage A, S16). Depth must match change size, otherwise spec tooling inflates small tasks (R-A stage A, S11). The gate checks come from R-A stage A, gate checks 1-8. The vague-term list is a proposal, not a measured set.

## Waivers

A rule may be waived only through a record in `docs/eos/security/waivers.jsonl` (schema `schemas/waiver.schema.json`: `id, rule, scope, owner, approver, expires`), where `rule` is the ID above, expiry is at most 90 days out, and `scripts/gate/waiver-check.py` fails the gate once it has passed.
