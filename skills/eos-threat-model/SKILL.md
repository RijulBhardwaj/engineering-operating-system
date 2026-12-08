---
name: eos-threat-model
description: Write and lint a STRIDE threat model for the design. Use when the user says "threat model", "STRIDE", "security review of the design", "what could go wrong with auth", or when the design touches authentication, personal data, payments or a new trust boundary, or project risk_tier is med or high. Part of stage 2, called from eos-spec.
argument-hint: "[design path, default docs/eos/design.md]"
allowed-tools: Read Write Edit Glob Grep Bash(python3 *) AskUserQuestion Agent
---

# EOS threat model: STRIDE pass for the design

Rules: `${CLAUDE_PLUGIN_ROOT}/policies/design-review-policy.md` (DREV-R7: mandatory for `risk_tier` med or high, or auth, personal data, payments, a new trust boundary) and `${CLAUDE_PLUGIN_ROOT}/policies/secure-sdlc-policy.md`.

## Artifacts you must write

| File | Content |
|---|---|
| `docs/eos/threat-model.md` | from `${CLAUDE_PLUGIN_ROOT}/templates/governance/THREAT-MODEL-template.md`, no placeholder left |

## Procedure

1. Read `docs/eos/design.md`, `docs/eos/PRD.md` and `docs/eos/project.yaml`. If `design.md` has no components or data model table, stop and send the user to `/engineering-os:eos-spec`.
2. Ask specific questions for anything the design does not state, in one AskUserQuestion batch of at most 6, each with options and a default. Typical ones: which data is personal, secret or financial; which diagram arrows cross a trust boundary (browser to server, service to third party); how callers authenticate and what each role may do; where logs and backups are stored and who reads them; what an unauthenticated caller can reach. Unanswered points are written as `Open` threat rows, not guessed.
3. Fill the template: assets, adversaries, then the six STRIDE lines (Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege). A category that does not apply says `N/A` plus a reason; an empty line fails the lint. Add a threat row for every trust boundary arrow in the design diagram, and threats for storage, transit and logs of each personal or secret data item.
4. Threat table: columns Threat, Mitigation, Status, Reason. Status is one of Done, Planned, Open, Mitigated, Accepted risk. Every row has a mitigation unless it is an accepted risk. Where a mitigation is a requirement, task or test, cite its `REQ-n`, `NFR-n` or `TC-n`.
5. Accepted risk: do not accept a risk yourself. Ask the user, and write the reason and the named owner in the Reason cell. A risk with no reason fails `threat_lint.py`.
6. Lint: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/validate/threat_lint.py --root . --file docs/eos/threat-model.md`. Fix errors and re-run until exit 0.
7. Review: dispatch the `threat-modeler` agent (read-only) with the threat model path and `docs/eos/design.md`. Apply every finding of severity medium or higher, then re-run step 6 and dispatch a new `threat-modeler` for the next round. After three rounds without approval, stop and tell the user. Write each reply with `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/gate/verdict.py" write --artifact docs/eos/threat-model.md --role threat --rubric policies/secure-sdlc-policy.md --context docs/eos/design.md < reply.txt`; the persisted gate is `design-gate.sh`, which runs `threat_lint.py`, and the `design-elephant` check on security continuity during stage 3.
8. If the threat model changed the design (a new control, component or data flow), edit `design.md`; the earlier design verdicts then become stale and `/engineering-os:eos-spec` re-runs the review. Run `bash ${CLAUDE_PLUGIN_ROOT}/scripts/gate/design-gate.sh --no-verdict --root . --docs docs/eos` to confirm all lints pass together.

## Stop conditions

- A threat with no feasible mitigation and no user willing to accept it: stop, record it as `Open`, and tell the user the design cannot proceed.
- Do not weaken a STRIDE line to pass the lint.
- Revisit this skill whenever the attack surface changes (new integration, data type or auth flow).
