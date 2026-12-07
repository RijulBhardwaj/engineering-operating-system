# Documentation policy

Policy ID prefix: `DOC`. Status: active, partly planned. Version 2.

## Scope

Applies to README, CLAUDE.md, setup and run guides, runbooks, ADRs, reference docs and generated docs in any project using this plugin.

## Rules

- **DOC-R1** Docs describe the actual implementation. A planned feature is never written as if done; it is marked as planned or proposed.
- **DOC-R2** README and CLAUDE.md are updated in the same PR as the behaviour change they describe, not in a follow-up.
- **DOC-R3** Every command and flag in a doc exists in the code, and every runbook command has been executed by the author. Claims of tested behaviour are backed by a run.
- **DOC-R4** Links resolve. Counts shown in docs come from the generated counts file, not hand edits.
- **DOC-R5** A doc page has one purpose: tutorial, how-to, reference or explanation (Diataxis). Pages do not mix kinds.
- **DOC-R6** A setup guide is followed verbatim in a clean checkout at release; a failing step is a defect.

## Enforcement

| Rule | Mechanism | Path | Status |
|---|---|---|---|
| DOC-R4 | Link check | `scripts/validate/links.py` | existing |
| DOC-R4 | Counts check | `scripts/validate/counts.py` | existing |
| DOC-R1, R2, R3, R5 | Technical writer persona | `.claude/agents/technical-writer.md` | existing |
| DOC-R3, R5 | Runbook template | `templates/runbook/runbook-template.md` | planned (G-062) |
| DOC-R6 | Setup and run template | `templates/setup-and-run` | existing |

DOC-R1, R2, R5 and R6 have no mechanical check. A doc-type frontmatter lint and an executable-docs test were considered in the research; the doc-type lint was cut from the plan (G-062).

## Rationale

Diataxis separates tutorials, how-to guides, reference and explanation and advises against mixing them (R-D, Documentation section, S26, S27). Docs describing features that do not exist, stale commands and untested claims are the listed agent failure modes there. The fresh-checkout walk-through is the proposed goldfish check in the same section. DOC-R1 and R2 are the earlier rules of this policy, kept as written.

## Waivers

Through `docs/eos/security/waivers.jsonl` (`schemas/waiver.schema.json`), citing the rule ID, with owner, approver and expiry of at most 90 days; `scripts/gate/waiver-check.py` rejects expired records.
