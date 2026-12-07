# Data Handling Policy

Rule ID prefix: `DATA`. Status: proposal v1. Extends `data-retention.md`. The classification levels below are a proposal.

## Purpose

Stop personal data and secrets leaking into prompts, logs, fixtures and telemetry (OWASP LLM02), and make deletion a defined procedure.

## Scope

Data used or produced by factory runs and by projects: prompts, logs, audit events, test fixtures, telemetry.

## Rules

| ID | Rule | Enforcement | Basis | Waiver |
|---|---|---|---|---|
| DATA-R1 | Data is classified at stage 1 in `docs/eos/security/data-classification.md` using the levels public, internal, confidential, restricted (proposal), listing PII fields, retention, residency and lawful basis. | manual (owner: engineering-lead) | R-C s3 (proposal) | yes |
| DATA-R2 | No personal data or secrets in prompts, logs, fixtures or telemetry; secrets are also scanned mechanically. | `scripts/gate/steps.d/63-history-secrets.sh` | R-C s9 item 6; s5 (S4, S21) | no |
| DATA-R3 | Restricted data is not sent to a model provider unless an accepted ADR allows it. | manual (owner: security-engineer) | proposal | no |
| DATA-R4 | Tests use synthetic data, not copies of production data. | manual (owner: qa-engineer) | R-C s9 item 6 | yes |
| DATA-R5 | Audit events carry the `redacted` flag when content was masked; sensitive content is referenced by id, not pasted. | `scripts/hooks/audit_event.py` | R-C s9 item 6, s9 schema list | no |
| DATA-R6 | Each project documents a deletion procedure (who, how, how verified) in the data-classification file. | manual (owner: engineering-lead) | R-C s9 item 6 | yes |
| DATA-R7 | Elephant review checks that PII classes in the classification match what logs, prompts, telemetry and tests carry. | manual (owner: design-elephant) | R-C s6 item 4 | yes |

## Rationale

See [R-C security and governance](../docs/research/R-C-security-governance.md) section 8 (the retention policy had no classification, prompt, telemetry or deletion rules), section 6 item 4 (data-flow continuity) and section 9 item 6. No legal basis or residency requirement is asserted here; those come from each project's own classification.

## Exceptions

Waivers per [exceptions-and-waivers-policy.md](exceptions-and-waivers-policy.md); DATA-R2, R3 and R5 cannot be waived.
