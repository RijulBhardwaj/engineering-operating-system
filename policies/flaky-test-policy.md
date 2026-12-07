# Flaky test policy

Policy ID prefix: `FLAKY`. Status: proposal. Version 1. Values in `policies/factory-thresholds.yaml` (`flake_runs`) are proposals.

## Scope

Applies to every automated test in a project using this plugin, and to new or changed tests in a gate run.

## Rules

- **FLAKY-R1** A new or changed test is run `flake_runs` times (default 5) in the gate. Any inconsistent result fails the gate. Property tests use a deterministic CI profile (derandomised, no example database).
- **FLAKY-R2** A test that is intermittently failing is quarantined, not retried to green. A silent retry or rerun-until-pass setting is not allowed.
- **FLAKY-R3** Every quarantined test is listed in a flake register with test ID, owner, date quarantined, linked issue and an expiry of 14 days (a proposed value). Quarantined tests still run and report, but do not block.
- **FLAKY-R4** A quarantined test past its expiry fails the gate until it is fixed, deleted with a reason, or waived under the waiver path.
- **FLAKY-R5** A persistently failing test is a real failure and is not registered as flaky.
- **FLAKY-R6** An agent never deletes, skips or weakens a test to make a gate pass. A skip or xfail needs a linked issue (`policies/testing-policy.md`, `TEST-R4`).

## Enforcement

| Rule | Mechanism | Path | Status |
|---|---|---|---|
| FLAKY-R1 | Flake rerun gate step | `scripts/gate/steps.d/41-flake.sh` | planned (G-015) |
| FLAKY-R3, R4 | Flake step reads the register (proposed design) | `scripts/gate/steps.d/41-flake.sh` | planned (G-015) |
| FLAKY-R2, R5 | Test-design guidance | `skills/eos-test-design/SKILL.md` | planned (G-059) |
| FLAKY-R6 | Guard tests step | `scripts/gate/guard-tests.sh` | planned (G-013) |
| FLAKY-R4 | Expiry shares the waiver clock | `scripts/gate/waiver-check.py` | planned (G-010) |

## Rationale

Google reruns tests only when marked flaky and notes that a persistently failing test is a clearer signal than a flaky one; it could not quantify the bugs a rerun masks, so quarantine with an owner and expiry is proposed over silent retry (R-B section 4, S15, marked inference). The deterministic Hypothesis CI profile is from the same section (S11). Agent-specific gaming of visible tests is a recorded failure mode (R-B section 4, S5, S18). The 5 reruns and 14-day expiry are proposals, not measured values.

## Waivers

Waive FLAKY-R4 or any other rule through `docs/eos/security/waivers.jsonl` (`schemas/waiver.schema.json`), citing the rule ID and test ID in `scope`, with owner, approver and expiry of at most 90 days. `scripts/gate/waiver-check.py` rejects expired records.
