# Definition of Done

A stage is done only when its artifact exists under `docs/eos/` and its criteria hold. Evidence is tool output, not assurance.

## Per stage

| Stage | Done when | Artifact |
|---|---|---|
| 1 Requirements | Every requirement has a REQ-n id in EARS form and acceptance criteria | `docs/eos/PRD.md`, `docs/eos/project.yaml` |
| 2 Plan | Approach, alternatives, risks and test plan written | `docs/eos/design.md`, `docs/eos/test-plan.md` |
| 3 Goldfish review | Fresh reviewer verdict `APPROVED` recorded | `docs/eos/goldfish-review.md` |
| 4 ADR | Each significant decision has an accepted ADR | `docs/eos/adr/` |
| 5 Tasks | Tasks have dependencies, files and tests listed | `docs/eos/tasks.md` |
| 6 Build | Tests written first, passing locally | code and tests |
| 7 QA gate | Gate report fresh and complete | `docs/eos/gate-report.json` |
| 8 Review council | Verdict recorded; adversarial verifier ran | `docs/eos/review-findings.md` |
| 9 Infra/compliance | Perf, supply chain, licence checks recorded | `docs/eos/validation.md` |
| 10 Ship | Human approved; deploy verified | `docs/eos/SETUP_AND_RUN.md`, `docs/eos/ship-report.md` |
| 11 Monitor | Monitoring and alert notes exist | `docs/eos/postmortem.md`, or a "no incident" line in `ship-report.md` |
| 12 Retro | Lessons filed | `docs/eos/retro.md` |

## Overall DoD for a change

1. Tests cover happy path, edge cases and error conditions, and pass.
2. Gate report is fresh (newer than the last code change) and complete (no missing layers).
3. `scripts/validate/trace.py` passes: every REQ-n maps to code and a test.
4. Review verdict is ship, or ship with named conditions that are met.
5. Docs updated in the same change.
6. `SETUP_AND_RUN.md` holds the real commands that were run.
7. A monitoring note exists, or its absence is flagged.
8. No skipped test is reported as passing.

## Checked by

- Items 2 and gate completeness: `scripts/hooks/stop_gate.py` (blocks finishing on a missing, failing or stale report).
- Item 3: `scripts/validate/trace.py`.
- Item 1: `scripts/gate/run.sh`.
- Remaining items: manual review at stage 8 and 10.
