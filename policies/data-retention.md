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
| RET-R5 | Each data class has a stated retention period in the project docs; without one, default to the shortest period that meets the purpose. | manual (owner: engineering-lead) | existing policy | yes |
| RET-R6 | Application logs are kept 30 to 90 days unless a regulation requires more, and are redacted per `data-handling-policy.md` (DATA-R9). | manual (owner: engineering-lead) | existing policy | yes |
| RET-R7 | Audit and security logs are kept at least 1 year, then may be archived or compressed (see RET-R3). | manual (owner: engineering-lead) | existing policy | no |
| RET-R8 | User data is deleted or anonymised on request or when its purpose ends; backups expire on a defined schedule. | manual (owner: engineering-lead) | existing policy | yes |
| RET-R9 | Deleting production data needs explicit human approval (see `human-approval-points.md`, HAP-R1). | `scripts/hooks/guard_bash.py` for destructive shell commands | existing policy | no |
| RET-R10 | Test and staging data are synthetic and may be purged freely; checkpoints and retro notes hold no personal data and may be kept indefinitely. | manual (owner: engineering-lead) | existing policy | yes |

## Rationale

See [R-C security and governance](../docs/research/R-C-security-governance.md) section 8 (no classification or deletion rules existed) and section 4 gate 13 (audit completeness). RET-R1 to R3 and R5 to R10 keep the earlier text; RET-R4 uses the `--verify` mode planned in the factory interface contract.

## Enforcement

- RET-R1, R4: Append-only audit events and hash chain. Path: `scripts/hooks/audit_event.py` (existing).
- RET-R9: PreToolUse hook, on by default: asks before destructive commands; denies `rm -rf` of root, home or `.git`. Path: `scripts/hooks/guard_bash.py` (existing).
- RET-R2, R5 to R8, R10: Manual review at stage 9 (compliance) and stage 12; the gate scans for credentials, not PII. Path: `scripts/gate/run.sh` (existing).

## Exceptions

Waivers per [exceptions-and-waivers-policy.md](exceptions-and-waivers-policy.md); RET-R1, R2, R4, R7 and R9 cannot be waived.
