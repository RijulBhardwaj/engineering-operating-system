# Testing policy

Policy ID prefix: `TEST`. Status: active, partly planned. Version 2. Day-to-day guidance stays in `.claude/rules/testing.md`.

## Scope

Applies to every change that adds or alters behaviour, human or agent authored. Thresholds are read from `policies/factory-thresholds.yaml` (`mutation_threshold`, `flake_runs`), where values are proposals.

## Rules

- **TEST-R1** Every REQ is covered by at least one test that names it by ID.
- **TEST-R2** A new test fails on the base commit and passes on HEAD (red then green).
- **TEST-R3** Tests assert observable outcomes. A trivially wrong implementation (constant return, empty body) must not pass. Tests are not deleted or weakened to turn a gate green.
- **TEST-R4** A PR cannot merge with a known-failing test marked skip, xfail or only without a linked issue explaining why and when it will be fixed.
- **TEST-R5** Diff-scoped mutation score meets `mutation_threshold` (default 70, a proposal) where the tool is available. Where the tool or platform is unavailable the layer is reported as skipped with the reason, never as passed.
- **TEST-R6** New or changed tests are rerun for flakiness under `policies/flaky-test-policy.md`.
- **TEST-R7** Coverage is reported, never the sole gate. Where consumers and providers are declared, a contract check gates deploy.
- **TEST-R8** Follow the test pyramid: many unit tests, fewer integration tests, few end-to-end tests; add security, regression and performance tests where the risk justifies them.
- **TEST-R9** New behaviour is tested first; for a bug, a test that reproduces it is written before the fix (see TEST-R2).
- **TEST-R10** Every non-trivial logic path (branch, loop, parser, money or security path) has a runnable test, covering empty and null input, boundary values, malformed data, concurrent access and error conditions.
- **TEST-R11** A skipped, flaky-skipped or xfail test is never reported as passing; skips are reported as skips.
- **TEST-R12** Tests use synthetic data and depend on neither network nor execution order (see `data-handling-policy.md`, DATA-R4).
- **TEST-R13** Integration tests prove new code works with existing modules, not only in isolation. Coverage targets are set per project in its registry entry, not as a blanket number.

## Enforcement

| Rule | Mechanism | Path | Status |
|---|---|---|---|
| TEST-R1 | Requirement to test trace | `scripts/validate/trace.py` | planned (G-021) |
| TEST-R2 | Red-green gate step | `scripts/gate/steps.d/40-red-green.sh` | planned (G-015) |
| TEST-R3 | Guard tests | `scripts/gate/guard-tests.sh` | planned (G-013) |
| TEST-R4 | Guard tests (skip and xfail scan) | `scripts/gate/guard-tests.sh` | planned (G-013) |
| TEST-R5 | Mutation gate step | `scripts/gate/steps.d/50-mutation.sh` | planned (G-016) |
| TEST-R6 | Flake gate step | `scripts/gate/steps.d/41-flake.sh` | planned (G-015) |
| TEST-R1..R7 | Test design guidance | `skills/eos-test-design/SKILL.md` | planned (G-059) |
| TEST-R10, R11, R13 | Gate runs lint, type check, tests, dependency audit, SAST and secret scan; the report records `complete` and `skipped` | `scripts/gate/run.sh` | existing |
| TEST-R11 | Stop hook, on by default: blocks finishing when `docs/eos/gate-report.json` is missing, failing or stale | `scripts/hooks/stop_gate.py` | existing |
| TEST-R3, R5 | QA gate rules | `.claude/rules/ai-code-qa-gate.md` | existing |

## Rationale

Line coverage shows what ran, not what was asserted, so mutation testing and red-green checks target test strength (R-B section 4, S7, S13). Google runs mutation testing incrementally on changed lines, so diff scope is used (S7). A tautological test that passes on an empty implementation is a listed agent failure mode, as is gaming visible tests (R-B section 4, S5, S18). TEST-R8 to R13 keep the earlier rules of this policy. The no-skip-without-issue rule extends this policy's earlier rule (R-B section 4, gate check 5). The 70 threshold is a proposal in the research. Contract gating with `can-i-deploy` is from S12.

## Waivers

Through `docs/eos/security/waivers.jsonl` (`schemas/waiver.schema.json`), citing the rule ID, with owner, approver and expiry of at most 90 days; `scripts/gate/waiver-check.py` rejects expired records. TEST-R3 is not waivable.
