# Ship report: correct median

**Version:** 0.1.1
**Commit:** the commit the ship approval is bound to (see `docs/eos/security/approvals.jsonl`)
**Target environment:** none (library example; nothing is deployed)
**Date:** 2026-12-08

## Readiness

Output of `bash scripts/release/ship-check.sh --root . --commit HEAD --json`, one row per line.

| Line | Result | Evidence |
|---|---|---|
| approval (scope ship, this commit) | pass after the human approval is recorded | `docs/eos/security/approvals.jsonl` |
| verdicts on design.md and review-findings.md | pass | `docs/eos/verdicts/` |
| waivers | pass, none exist | no `waivers.jsonl` |
| open escalations | pass, none | no `escalations.jsonl` |
| version bump and changelog | pass | 0.1.1, `CHANGELOG.md` |
| flag audit | pass, no flags | `docs/eos/flags.json` |
| gate report overall passed, SBOM | pass | `docs/eos/gate-report.json`, `docs/eos/security/sbom.cdx.json` |
| rollback plan | pass | this report |

## Feature flags

No flags. `docs/eos/flags.json` is an empty list.

## Rollback plan

- Command: `git revert <fix commit>`
- Trigger: any failing test in the sample app after the release, held for one run of the quick gate
- Owner: maintainer
- Verified: the revert restores the previous behaviour, which fails `test_median_even_averages_the_middle_pair` by design (the seeded bug)

## Deploy and verify

Command approved by the human for this environment:

```
none: library example, nothing is deployed
```

## Monitoring

No monitors cover the changed path. This is a finding, not a pass: the example has no runtime.

## Incident status

no incident (recorded for the dry-run walk; no deployment and no monitoring window took place)

## Release notes

`CHANGELOG.md` entry 0.1.1.
