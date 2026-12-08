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
- **DOC-R7** Every project has a `SETUP_AND_RUN.md` with the exact commands that were run to set up, run, test, deploy and verify it, with no generic placeholders.
- **DOC-R8** Significant architecture decisions get an ADR (see `architecture-policy.md`). Specs are version controlled and change before the code does.
- **DOC-R9** Comments explain why, not what; comments that restate the code or have gone stale are deleted.
- **DOC-R10** Config, environment variables (names only, never values) and rollback steps are documented.
- **DOC-R11** Link, do not copy: one source of truth per fact. Docs contain no secrets and no real personal data (see `data-handling-policy.md`, DATA-R2).
- **DOC-R12** Checkpoints and retros are filed under `docs/eos/` so later sessions need not re-derive them.

## Enforcement

| Rule | Mechanism | Path | Status |
|---|---|---|---|
| DOC-R4 | Link check | `scripts/validate/links.py` | existing |
| DOC-R4 | Counts check | `scripts/validate/counts.py` | existing |
| DOC-R1, R2, R3, R5 | Technical writer persona | `.claude/agents/technical-writer.md` | existing |
| DOC-R3, R5 | Runbook template | `templates/runbook/runbook-template.md` | planned (G-062) |
| DOC-R6, R7 | Setup and run template | `templates/setup-and-run` | existing |
| DOC-R7 | Stop gate and definition of done require the setup-and-run file (see `policies/definition-of-done.md`) | `scripts/hooks/stop_gate.py`, `templates/setup-and-run/setup-and-run-template.md` | existing |

DOC-R1, R2, R5, R6 and R8 to R12 have no mechanical check. A doc-type frontmatter lint and an executable-docs test were considered in the research; the doc-type lint was cut from the plan (G-062).

## Rationale

Diataxis separates tutorials, how-to guides, reference and explanation and advises against mixing them (R-D, Documentation section, S26, S27). Docs describing features that do not exist, stale commands and untested claims are the listed agent failure modes there. The fresh-checkout walk-through is the proposed goldfish check in the same section. DOC-R1, R2 and R7 to R12 are the earlier rules of this policy, kept as written.

## Waivers

Through `docs/eos/security/waivers.jsonl` (`schemas/waiver.schema.json`), citing the rule ID, with owner, approver and expiry of at most 90 days; `scripts/gate/waiver-check.py` rejects expired records.
