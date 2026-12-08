# Retrospective: <feature_or_release>

**Period:** <period_start> to <period_end>
**Author:** <author>

<!-- Rule, policy and guardrail changes are proposals for the human; this pass never edits those files. -->

## Numbers

Produced by `python3 scripts/metrics/dora.py --root . --since <period_start> --until <period_end>` and
`python3 scripts/metrics/factory.py --root . --since <period_start>`; paste the output, do not retype it.

| Metric | Value | Source |
|---|---|---|
| Deployment frequency | <deployment_frequency> | dora.py |
| Change lead time (median) | <lead_time> | dora.py |
| Change fail rate | <change_fail_rate> | dora.py |
| Failed deployment recovery time (median) | <recovery_time> | dora.py |
| Deployment rework rate (proxy) | <rework_rate> | dora.py |
| Loop cap hit rate | <loop_cap_hit_rate> | factory.py |
| Escalations by reason | <escalations_by_reason> | factory.py |
| Cost per shipped change | <cost_per_shipped_change> | factory.py |

A metric with no data is written as "no data", not zero.

## What went well

- <went_well>

## What was slow or went wrong

- <went_wrong>

## Gates that caught real defects

| Gate | Defect caught | Evidence |
|---|---|---|
| <gate> | <defect> | <evidence> |

## Loop caps hit and repeated failures

- <loop_caps>

## Postmortems in this period

- <postmortems>

## Proposals

| Proposal | Rule or file affected | Why | Decision (human) |
|---|---|---|---|
| <proposal> | <affected> | <why> | open |
