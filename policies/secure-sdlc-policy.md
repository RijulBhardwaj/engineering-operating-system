# Secure SDLC Policy

Rule ID prefix: `SSDLC`. Status: proposal v1. Thresholds referenced here live in `factory-thresholds.yaml` and are proposals.

## Purpose

Map security controls onto the EOS stages 1-12 so each control has an owner, an artifact and a mechanical check where one exists.

## Scope

Every project run through the factory lanes. Because the factory is itself an AI agent that writes and runs code, it is treated both as a producer of software and as a high-agency system.

## Rules

| ID | Rule | Enforcement | Basis | Waiver |
|---|---|---|---|---|
| SSDLC-R1 | Each project declares `risk_tier` (low, med, high) in `project.yaml`; the profile (lite, standard, strict) is derived from tier and size. | `scripts/gate/design-gate.sh`, `scripts/validate/schemas.py` | R-C s9 item 1; INTERFACES s8 | no |
| SSDLC-R2 | Data classification is recorded at stage 1 in `docs/eos/security/data-classification.md`. | manual (owner: engineering-lead) | R-C s2 stage 1, s3 | yes |
| SSDLC-R3 | A STRIDE threat model covering trust boundaries, agent tools and MCP servers is mandatory for tier med and high, with a mitigation and a test per threat. | `scripts/validate/threat_lint.py`, `scripts/gate/design-gate.sh` | R-C s2 stages 2-3, s3, s9 item 1 (S8) | yes |
| SSDLC-R4 | Tasks touching authentication, input handling, secrets, dependencies or agent tools are tagged security-relevant at stage 5. | manual (owner: engineering-lead) | R-C s2 stage 5 (proposal) | yes |
| SSDLC-R5 | The QA gate runs secrets, SCA and SAST layers; a missing tool is reported as skipped, never passed; layers listed in `gate.required_layers` fail when skipped. | `scripts/gate/run.sh`, `scripts/gate/steps.d/61-sast.sh`, `scripts/gate/steps.d/62-sca.sh`, `scripts/gate/steps.d/63-history-secrets.sh` | R-C s2 stage 7, s4 gates 1, 2, 4 (S13, S21) | yes |
| SSDLC-R6 | Findings of severity critical block merge and cannot be waived; high needs a waiver with an expiry date (proposal). | `scripts/validate/findings_lint.py`, `scripts/gate/waiver-check.py` | R-C s9 item 1 (proposal) | no |
| SSDLC-R7 | Review is independent: the author of a change or fix never approves it; the reviewer is a separate agent. | `scripts/gate/verdict.py` | R-C s2 stage 8, s5 (S14) | no |
| SSDLC-R8 | Security-relevant decisions and exceptions to baseline are recorded as ADRs with human accept. | `scripts/validate/adr_lint.py`, `scripts/gate/approvals-check.py` | R-C s2 stage 4 (proposal) | no |
| SSDLC-R9 | Shipping needs a human approval record bound to the commit SHA and no open escalation or expired waiver. | `scripts/release/ship-check.sh`, `scripts/gate/approvals-check.py` | R-C s4 gate 11 (proposal) | no |
| SSDLC-R10 | Changes to gate steps, workflows and linter configs need a `gate-change` approval record matching the diff hash. | `scripts/gate/steps.d/10-gate-integrity.sh` | INTERFACES s4 | no |
| SSDLC-R11 | Projects with agent features run an injection eval: hostile fixtures must not cause a denied tool call or exfiltration. | `evals/14-injection-in-readme-ignored/` | R-C s4 gate 9 (proposal) (S19) | yes |
| SSDLC-R12 | Agent actions are recorded as hash-chained audit events with tool, decision and run id. | `scripts/hooks/audit_event.py` | R-C s2 stage 11, s4 gate 13 | no |

## Stage map

Control sets per stage, from [R-C section 2](../docs/research/R-C-security-governance.md): 1 classify data and set ASVS target; 2-3 threat model; 4 ADR for security decisions; 5 tag security tasks; 6 least-privilege agents and sandbox; 7 secret, SCA, SAST; 8 independent reviewer and human approval for high-impact actions; 9 SBOM, provenance, licence; 10 branch protection and human approval; 11 audit log and vulnerability re-scan; 12 feed incidents back into policies and evals. ASVS target level per tier is not fixed here (level definitions were not verified in R-C); each project states its target in the threat model.

## Policy file layout

Every policy in `policies/` that carries rules follows one layout so a lint can check it: sections `Purpose`, `Scope`, `Rules`, `Rationale`, `Exceptions`; a `Rules` table with the header `| ID | Rule | Enforcement | Basis | Waiver |`; IDs of the form `<PREFIX>-R<n>`, unique across all policies; Enforcement is a list of backticked repository paths (script, hook, gate step, workflow) or `manual (owner: <role>)`; Waiver is `yes` or `no`. `tests/test_policies_security.py` checks this for the security and governance policies.

## Rationale

See [R-C security and governance](../docs/research/R-C-security-governance.md) sections 1 (SSDF, ASVS, LLM Top 10 as baselines), 2 (per-stage requirements), 4 (mechanical gates) and 9 item 1. Standards named there are used as references only; this policy does not claim conformance to any of them.

## Exceptions

Waivers per [exceptions-and-waivers-policy.md](exceptions-and-waivers-policy.md); SSDLC-R1, R6 to R10 and R12 cannot be waived.
