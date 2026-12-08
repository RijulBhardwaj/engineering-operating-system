# AI Code Tagging Policy

Policy ID prefix: `TAG`. Status: active. Version 2.

## Scope

Commits, pull requests, code, text and documents produced wholly or partly by an AI agent. Work produced by an agent is labelled as such, so review attention goes where AI output is weakest.

## Rules

- **TAG-R1** Every commit made by an agent ends with the attribution trailer the session provides (for example `Co-Authored-By:`; format in `commit-policy.md`, COMMIT-R5).
- **TAG-R2** Every pull request description made by an agent says it is AI-generated and carries the provided attribution line.
- **TAG-R3** Never claim human authorship of AI-written code, text or commits, and never remove an attribution line.
- **TAG-R4** Mixed work is labelled as mixed; do not label by guesswork.
- **TAG-R5** Reviewers of AI-tagged changes focus on security (input validation, authz, secrets, injection), error handling and failure paths, integration with existing modules, duplication of logic that already exists elsewhere in the repo, invented APIs, packages or options (check they exist), and tests that assert too little. Style is left to the linter, because AI code is usually well formatted but misses repo context and edge cases.
- **TAG-R6** The tag does not lower the bar: AI code passes the same gate as human code.
- **TAG-R7** The agent that wrote a change does not approve it (see `agent-orchestration.md`, ORCH-R6).

## Rationale

AI output fails in predictable places: input validation, error paths, integration with existing modules and duplicated logic. Labelling AI-authored work directs reviewer attention there, and the attribution rules keep provenance honest. The unchanged gate and the no-self-approval rule stop the tag from becoming either a free pass or a substitute for review.

## Enforcement

| Rule | Mechanism | Path | Status |
|---|---|---|---|
| TAG-R1, R2 | QA gate checklist item for tagging | `.claude/rules/ai-code-qa-gate.md` | existing |
| TAG-R6 | Same gate for all code | `scripts/gate/run.sh` | existing |
| TAG-R7 | Fresh reviewer in the stage 8 review council | `.claude/rules/release-review-passes.md` | existing |
| TAG-R3, R4, R5 | Manual review of commit trailers and PR text | n/a | existing |

## Waivers

Through `docs/eos/security/waivers.jsonl` (`schemas/waiver.schema.json`), citing the rule ID, with owner, approver and expiry of at most 90 days; `scripts/gate/waiver-check.py` rejects expired records.
