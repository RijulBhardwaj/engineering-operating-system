# Delivery Loops Policy

Every loop has a cap and an escalation path. An uncapped loop is a defect.

## Caps

| Loop | Cap | On cap |
|---|---|---|
| Build/fix (stage 7 to 6) | 5 iterations | stop, escalate to human |
| Goldfish plan review (stage 3) | 3 rounds | stop, escalate to human |
| Review council rounds (stage 8) | 3 rounds | stop, escalate to human |
| Deploy verification (stage 10) | 1 retry | roll back, escalate |

Raising a cap needs human approval (see `human-approval-points.md`).

## Circuit breaker

Stop the loop early, before the cap, when:
1. The same failure appears twice (build-fix loop exits 11).
2. An iteration makes no progress: no new passing check, no diff (exit 12).
3. The cap is reached (exit 10).

Why: repeating an identical failing action burns budget and teaches nothing.

## Rules

1. Never retry identically. Each retry changes something: the spec, the input, the approach, or the tier (see `model-routing.md`).
2. Each iteration carries the previous failure evidence forward.
3. A fresh reviewer is used for each goldfish round; the previous one now has memory.
4. A patch pass fixes only approved findings.

## Loop-back table: which defect returns to which stage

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

Fix defects at the stage that owns them. Patching a plan error in code is the failure this table prevents.

## Checked by

- `scripts/loops/build-fix-loop.sh` (cap 5, exit codes 10/11/12).
- `scripts/loops/round-counter.sh` (goldfish and review round caps, default 3).
- Deploy retry and loop-back routing: manual review.
