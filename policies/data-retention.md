# Data Retention Policy

Rule ID prefix: `RET`. Status: proposal v1. Classification, redaction and deletion rules are in `data-handling-policy.md`.

## Purpose

Keep observability and audit logs trustworthy and bounded in time.

## Scope

`observability/` logs and per-project audit logs written by `scripts/hooks/audit_event.py`.

## Rules

| ID | Rule | Enforcement | Basis | Waiver |
|---|---|---|---|---|
| RET-R1 | Logs are append-only in intent: never edit history, add a new entry. | `scripts/hooks/audit_event.py` | R-C s4 gate 13 (S7) | no |
| RET-R2 | No personal or sensitive data in audit logs; reference an external system (issue number, ticket id) instead of pasting content. | manual (owner: audit-evidence agent) | existing policy; R-C s8 | no |
| RET-R3 | Logs older than 1 year (`audit_archive_days` in `factory-thresholds.yaml`) may be archived or compressed, never silently deleted while an open project still references them. | manual (owner: audit-evidence agent) | existing policy | yes |
| RET-R4 | The hash chain over audit files verifies; a deleted or altered line is a failure. | `scripts/hooks/audit_event.py` | R-C s9 tests (audit test), s4 gate 13 | no |

## Rationale

See [R-C security and governance](../docs/research/R-C-security-governance.md) section 8 (no classification or deletion rules existed) and section 4 gate 13 (audit completeness). RET-R1 to R3 keep the earlier text; RET-R4 uses the `--verify` mode planned in the factory interface contract.

## Exceptions

Waivers per [exceptions-and-waivers-policy.md](exceptions-and-waivers-policy.md); RET-R1, R2 and R4 cannot be waived.
