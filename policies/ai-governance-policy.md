# AI Governance Policy

Rule ID prefix: `AIGOV`. Status: proposal v1. This policy sets internal controls. It does not assert legal compliance with any regulation or conformance to any standard.

## Purpose

Keep the human in control of high-impact actions, keep a record of which model did what, and keep AI risks tracked.

## Scope

The factory itself and projects that include AI features. Frameworks referenced: NIST AI RMF 1.0 (Govern, Map, Measure, Manage) and, for applicability checks only, EU AI Act Articles 12 and 14.

## Rules

| ID | Rule | Enforcement | Basis | Waiver |
|---|---|---|---|---|
| AIGOV-R1 | Each project keeps `docs/eos/security/ai-risk-register.md` with entries organised by Govern, Map, Measure, Manage: risk, owner, control, evidence. | manual (owner: engineering-lead) | R-C s3, s9 item 4 (S5) | yes |
| AIGOV-R2 | The risk tier is declared in `project.yaml` and drives the profile. | `scripts/validate/schemas.py` | R-C s9 item 4 | no |
| AIGOV-R3 | Human oversight points are exactly: ADR accept, ship, gate-change, escalation resolve, waiver approver, permission-config change. Each needs an approval record. | `scripts/gate/approvals-check.py`, `scripts/gate/approve.py` | R-C s9 item 4 (S6); INTERFACES s6 | no |
| AIGOV-R4 | The model id is recorded on audit events for each run. | `scripts/hooks/audit_event.py` | R-C s9 item 4 | no |
| AIGOV-R5 | Run logs are kept for the life of the run record and are tamper-evident through the hash chain. | `scripts/hooks/audit_event.py` | R-C s1, s9 item 4 (S7) | no |
| AIGOV-R6 | At stage 1 the team assesses whether the EU AI Act or another AI regulation applies and records the result; the dates in the research report (Annex III from 2 December 2027, Annex I from 2 August 2028) are rechecked against the current text. | manual (owner: engineering-lead) | R-C s1 (S6, S7) | yes |
| AIGOV-R7 | A model and tool inventory is maintained in the registries. | `scripts/validate/schemas.py` | R-C s8 (gap) | yes |
| AIGOV-R8 | AI-generated artifacts pass an independent reviewer (goldfish, and elephant where the profile requires it) before the stage advances. | `scripts/gate/verdict.py` | R-C s2 stage 8, s6, s7 | no |
| AIGOV-R9 | At retro, incidents and near-misses are fed back into the risk register, policies and evals. | manual (owner: engineering-lead) | R-C s2 stage 12 (proposal) | yes |

## Rationale

See [R-C security and governance](../docs/research/R-C-security-governance.md) section 1 (NIST AI RMF, EU AI Act Articles 12 and 14; ISO/IEC 42001 content was not verified there and is not used), section 3 (risk register artifact), section 8 (no AI-governance artifacts existed) and section 9 item 4.

## Exceptions

Waivers per [exceptions-and-waivers-policy.md](exceptions-and-waivers-policy.md); AIGOV-R2 to R5 and R8 cannot be waived.
