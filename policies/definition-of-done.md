# Definition of Done

Policy ID prefix: `DOD`. Status: active. Version 2.

## Scope

Every stage of the pipeline and every change that ships. A stage is done only when its artifact exists under `docs/eos/` and its criteria hold. Evidence is tool output, not assurance.

## Rules

- **DOD-R1** A stage is done only when its artifact in the table below exists and its criteria hold.
- **DOD-R2** Tests cover the happy path, edge cases and error conditions, and pass (see `testing-policy.md`, TEST-R10).
- **DOD-R3** The gate report is fresh (newer than the last code change) and complete, with no missing layers.
- **DOD-R4** `scripts/validate/trace.py` passes: every REQ-n maps to code and a test (see `requirements-policy.md`).
- **DOD-R5** The review verdict is ship, or ship with named conditions that are met.
- **DOD-R6** Docs are updated in the same change (see `documentation-policy.md`, DOC-R2).
- **DOD-R7** `SETUP_AND_RUN.md` holds the real commands that were run.
- **DOD-R8** A monitoring note exists, or its absence is flagged.
- **DOD-R9** No skipped test is reported as passing (see `testing-policy.md`, TEST-R11).

## Per stage

| Stage | Done when | Artifact |
|---|---|---|
| 1 Requirements | Every requirement has a REQ-n id in EARS form and acceptance criteria | `docs/eos/PRD.md`, `docs/eos/project.yaml` |
| 2 Plan | Approach, alternatives, risks and test plan written | `docs/eos/design.md`, `docs/eos/test-plan.md` |
| 3 Design review | Goldfish and elephant verdicts `APPROVED` for the current `design.md` (`design-gate.sh` passes) | `docs/eos/verdicts/` (`goldfish-review.md` is generated from them) |
| 4 ADR | Each significant decision has an accepted ADR | `docs/eos/adr/` |
| 5 Tasks | Tasks have dependencies, files and tests listed | `docs/eos/tasks.md` |
| 6 Build | Tests written first, passing locally | code and tests |
| 7 QA gate | Gate report fresh and complete | `docs/eos/gate-report.json` |
| 8 Review council | Verdict recorded; adversarial verifier ran | `docs/eos/review-findings.md` |
| 9 Infra and compliance | Perf, supply chain and licence checks recorded | `docs/eos/validation.md` |
| 10 Ship | Human approved; deploy verified | `docs/eos/SETUP_AND_RUN.md`, `docs/eos/ship-report.md` |
| 11 Monitor | Monitoring and alert notes exist | `docs/eos/postmortem.md`, or a "no incident" line in `ship-report.md` |
| 12 Retro | Lessons filed | `docs/eos/retro.md` |

## Rationale

Without a fixed, artifact-backed definition, "done" drifts to "it builds", and skipped tests, stale gate reports, untraced requirements and missing run instructions ship unnoticed. Tying each stage to a named artifact and fresh evidence makes completion checkable by someone who was not present.

## Enforcement

| Rule | Mechanism | Path | Status |
|---|---|---|---|
| DOD-R3 | Stop hook, on by default: blocks finishing when `docs/eos/gate-report.json` is missing, failing or stale by source fingerprint | `scripts/hooks/stop_gate.py` | existing |
| DOD-R2, R9 | Gate: lint, tests, dependency audit, SAST and secret scan; report fields `complete` and `skipped` | `scripts/gate/run.sh` | existing |
| DOD-R4 | Requirement to test trace | `scripts/validate/trace.py` | existing |
| DOD-R1, R5 to R8 | Manual review at stages 8 and 10 | n/a | existing |

## Waivers

Through `docs/eos/security/waivers.jsonl` (`schemas/waiver.schema.json`), citing the rule ID, with owner, approver and expiry of at most 90 days; `scripts/gate/waiver-check.py` rejects expired records.
