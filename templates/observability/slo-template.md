# SLO: <service>

<!-- The single SLO template (policies/nfr-slo-policy.md NFR-R5, NFR-R6). Save as docs/eos/slo.md.
     Linted by python3 scripts/validate/nfr_lint.py --file docs/eos/PRD.md --slo docs/eos/slo.md.
     At most five SLIs; each in good / total form, target below 100 percent, with a window and a written rationale
     (data-based or a stated guess). Prefer percentiles over averages for latency. -->

## SLIs and targets

| SLI | Outcome | Measurement | Good / total | Target | Window | Rationale |
|---|---|---|---|---|---|---|
| <sli_name> | <sli_outcome> | <sli_measurement> | good <good_events> / total <total_events> | <sli_target> | <sli_window> | <sli_rationale> |

## Error budget policy

Owner: <budget_owner>
Authors: <budget_authors>
Reviewers: <budget_reviewers>
Approvers: <budget_approvers>

Actions: <budget_actions>
Dependency misses: <dependency_policy>

See `templates/observability/error-budget-policy-template.md` for the longer form of this section.
