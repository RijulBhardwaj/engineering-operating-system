# Architecture policy

Policy ID prefix: `ARCH`. Status: proposal. Version 1.

## Scope

Applies to `design.md`, ADRs (`adr/ADR-NNNN-*.md`), diagrams, API contracts and data models produced for any project that uses this plugin. Complements `.claude/rules/architecture.md`, which holds the day-to-day guidance.

## Rules

- **ARCH-R1** An ADR is required for any architecturally significant decision: a new datastore, queue or service boundary, a new third-party dependency, a change of public interface, or a reversal of an Accepted ADR.
- **ARCH-R2** An ADR lists at least two real options with a rejection reason each, decision drivers, a decision with justification, honest consequences (at least one negative), a status, and a Confirmation line stating how compliance will be verified.
- **ARCH-R3** Every ADR links at least one REQ or ASR. An ADR with status Accepted names a human approver. No two Accepted ADRs cover the same topic; supersession is explicit.
- **ARCH-R4** The author of a design or ADR does not approve it. Review follows `policies/design-review-policy.md`.
- **ARCH-R5** Diagrams are text (Mermaid, PlantUML or Structurizr DSL), have a title and legend, every element has a name and type, and every arrow is labelled. Component names in `design.md` match diagram node names.
- **ARCH-R6** An externally visible interface has a machine-lintable contract (OpenAPI or equivalent) with error responses and an auth scheme per operation.
- **ARCH-R7** Each entity in the data model has an owner, a PII flag and a retention note consistent with `policies/data-retention.md`. A schema change carries a rollback or forward-fix note and follows `policies/migration-safety.md`.
- **ARCH-R8** Choose the simplest design that meets the stated requirements. Added complexity is justified in the ADR.
- **ARCH-R9** Claims about a library or version rest on current documentation or a spike result, not on recall.

## Enforcement

| Rule | Mechanism | Path | Status |
|---|---|---|---|
| ARCH-R2, R3 | ADR lint | `scripts/validate/adr_lint.py` | planned (G-022) |
| ARCH-R5, R7 | Design lint | `scripts/validate/design_lint.py` | planned (G-023) |
| ARCH-R4 | Hash-bound verdict check | `scripts/gate/verdict.py` | planned (G-003) |
| ARCH-R1, R9 | ADR skill | `skills/eos-adr/SKILL.md` | existing, edit planned (G-045) |
| ARCH-R2 | ADR template drivers and Confirmation | `templates/architecture-decision-record/adr-template.md` | existing, edit planned (G-044) |
| ARCH-R6 | Contract lint at design gate | `scripts/gate/design-gate.sh` | planned (G-037) |
| ARCH-R8 | Architect persona | `.claude/agents/software-architect.md` | existing |

## Rationale

An ADR captures one significant decision with its rationale and trade-offs; MADR makes options, drivers and Confirmation the core fields (R-A stage C, S17). Alternatives are among the most important design-doc sections (R-A stage C, S12). Diagram checklists and C4 give the review criteria for ARCH-R5 (R-A stage C, S3, S18). Independent review of designs is an SSDF PW.2.1 expectation (R-A stage E, S1). ARCH-R8 follows the "simplest solution that works" guidance (R-A stage C, S7). Spectral and data classification checks are partly judgement in the research and are proposals here.

## Waivers

Waive a rule through `docs/eos/security/waivers.jsonl` (`schemas/waiver.schema.json`), citing the rule ID, with owner, approver and expiry of at most 90 days. `scripts/gate/waiver-check.py` rejects expired records. Weakening this policy for a project requires an ADR with sign-off.
