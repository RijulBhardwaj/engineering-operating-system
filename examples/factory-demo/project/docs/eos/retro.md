# Retrospective: correct median

**Period:** 2026-12-08 to 2026-12-08
**Author:** maintainer

## Numbers

Produced by `python3 scripts/metrics/dora.py --root .` and `python3 scripts/metrics/factory.py --root .`; both report no data for a one-commit walk.

| Metric | Value | Source |
|---|---|---|
| Deployment frequency | no data | dora.py |
| Change lead time (median) | no data | dora.py |
| Change fail rate | no data | dora.py |
| Failed deployment recovery time (median) | no data | dora.py |
| Deployment rework rate (proxy) | no data | dora.py |
| Loop cap hit rate | no data | factory.py |
| Escalations by reason | none | factory.py |
| Cost per shipped change | no data | factory.py |

## What went well

- Every stage exit command ran from recorded inputs without a network or a model.

## What was slow or went wrong

- Nothing to report: the walk replays recorded text, so it has no timing signal.

## Gates that caught real defects

| Gate | Defect caught | Evidence |
|---|---|---|
| tests (stage 7 on the base) | seeded median bug | `examples/sample-app/expected/README.md` |

## Loop caps hit and repeated failures

- None.

## Postmortems in this period

- None.

## Proposals

| Proposal | Rule or file affected | Why | Decision (human) |
|---|---|---|---|
| Record a real model-run walk next to this one | `examples/factory-demo/` | this walk uses hand-authored reviewer replies | open |
