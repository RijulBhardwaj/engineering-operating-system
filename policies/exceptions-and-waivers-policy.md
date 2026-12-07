# Exceptions and Waivers Policy

Rule ID prefix: `WAIVER`. Status: proposal v1. The waiver limit is `waiver_max_days` in `factory-thresholds.yaml` (proposal: 90).

## Purpose

Make every exception to a policy rule explicit, owned, approved by a human and time-limited, so an exception cannot become permanent by neglect.

## Scope

Any rule in `policies/*.md` whose Waiver column is `yes`. Rules marked `no` cannot be waived; the route for those is changing the policy through an ADR.

## Rules

| ID | Rule | Enforcement | Basis | Waiver |
|---|---|---|---|---|
| WAIVER-R1 | Every exception is a record in `docs/eos/security/waivers.jsonl` (project) or `.eos/waivers.jsonl` (plugin repo) that validates against `schemas/waiver.schema.json`: id, rule, scope, owner, approver, expires, reason. | `scripts/gate/waiver-check.py`, `schemas/waiver.schema.json` | R-C s9 item 7 | no |
| WAIVER-R2 | `expires` is at most `waiver_max_days` after the approval date. | `scripts/gate/waiver-check.py` | R-C s9 item 7 | no |
| WAIVER-R3 | An expired waiver is a gate failure; it is never silently extended. | `scripts/gate/waiver-check.py`, `scripts/release/ship-check.sh` | R-C s9 item 7 | no |
| WAIVER-R4 | The `rule` field names an existing rule ID, and the rule's Waiver column is `yes`. | `scripts/validate/policies_lint.py` | R-C s9 tests (rule IDs cited exist) | no |
| WAIVER-R5 | The approver is a human and not the owner or the author of the change; the approval is recorded with `eos-approve`. | `scripts/gate/approvals-check.py` | R-C s3 (approvals), s5 self-approval | no |
| WAIVER-R6 | A renewal is a new record with a new id and a fresh approval; a repeat of a previously rejected waiver is flagged by the long-memory reviewer. | manual (owner: design-elephant) | R-C s6 item 2 (proposal) | no |
| WAIVER-R7 | A gate layer that is skipped but required fails unless a waiver names that layer. | `scripts/gate/run.sh`, `scripts/gate/workflow-lint.sh` | R-C s5 last row | no |

## Rationale

See [R-C security and governance](../docs/research/R-C-security-governance.md) section 9 item 7 (waiver schema and 90-day default), section 3 (`exceptions.md` and `approvals.jsonl` artifacts) and section 6 item 2 (exception ledger review). The 90-day figure is a proposal in that report, not a sourced standard. WAIVER-R4 is only mechanical once `policies_lint.py` lands; until then the long-memory reviewer checks it.

## Exceptions

This policy has no waivers of its own. Changing it needs an ADR with human accept.
