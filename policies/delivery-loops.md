# Delivery Loops Policy

Policy ID prefix: `LOOP`. Status: active. Version 2.

## Scope

Every iterative loop in the delivery pipeline: build and fix, goldfish plan review, review council rounds and deploy verification. An uncapped loop is a defect. Numeric caps come from `policies/factory-thresholds.yaml` (`loop_max_iterations`, `review_max_rounds`); this policy does not restate different numbers (see `budget-and-cost-policy.md`, BUDGET-R2).

## Rules

- **LOOP-R1** Never retry identically. Each retry changes something: the spec, the input, the approach or the tier (see `model-routing.md`, ROUTE-R2).
- **LOOP-R2** Each iteration carries the previous failure evidence forward.
- **LOOP-R3** Every loop has the cap in the table below and escalates to a human on reaching it (BUDGET-R3). Raising a cap needs human approval (BUDGET-R6, HAP-R1).
- **LOOP-R4** A loop stops early, before the cap, when the same failure appears twice (build-fix loop exits 11), when an iteration makes no progress, meaning no new passing check and no diff (exit 12), or when the cap is reached (exit 10). Repeating an identical failing action burns budget and teaches nothing.
- **LOOP-R5** A fresh reviewer is used for each goldfish round, because the previous one now has memory (see `agent-orchestration.md`, ORCH-R7).
- **LOOP-R6** A patch pass fixes only approved findings.
- **LOOP-R7** A defect returns to the stage that owns it (loop-back table below). Patching a plan error in code is the failure this rule prevents.

## Caps

| Loop | Cap | On cap |
|---|---|---|
| Build and fix (stage 7 to 6) | `loop_max_iterations` (5) | stop, escalate to human |
| Goldfish plan review (stage 3) | `review_max_rounds` (3) | stop, escalate to human |
| Review council rounds (stage 8) | `review_max_rounds` (3) | stop, escalate to human |
| Deploy verification (stage 10) | 1 retry | roll back, escalate |

## Loop-back table

| Defect found | Returns to |
|---|---|
| Missing or ambiguous requirement | 1 requirements |
| Wrong plan or design | 2 plan, then new goldfish at 3 |
| Decision contradicts an accepted ADR | 4 ADR (supersede explicitly) |
| Task too big or wrongly split | 5 tasks |
| Failing test or gate check | 6 build |
| Review finding in code | 6 build, approved IDs only |
| Infra, supply chain, perf finding | 9 (fix at 6 if code) |
| Post-ship incident | 11 monitor, then 1 or 6 |

## Rationale

Unbounded retry loops burn budget and repeat the same failure. Caps, early exits on repeated failure or no progress, and a changed input on every retry force escalation to a human instead of thrashing. Sending each defect back to the stage that owns it, with fresh reviewers each round, prevents plan errors being patched over in code.

## Enforcement

| Rule | Mechanism | Path | Status |
|---|---|---|---|
| LOOP-R3, R4 | Build-fix loop with caps and exit codes 10, 11, 12 | `scripts/loops/build-fix-loop.sh` | existing |
| LOOP-R3, R5 | Goldfish and review round caps | `scripts/loops/spec-review-loop.sh`, `scripts/factory/run.py` (`caps --add-round`) | existing |
| LOOP-R1, R2, R6, R7 | Deploy retry and loop-back routing, manual review | n/a | existing |

## Waivers

Through `docs/eos/security/waivers.jsonl` (`schemas/waiver.schema.json`), citing the rule ID, with owner, approver and expiry of at most 90 days; `scripts/gate/waiver-check.py` rejects expired records.
