# Error budget policy: <service>

<!-- Longer form of the "Error budget policy" section of docs/eos/slo.md (policies/nfr-slo-policy.md NFR-R6).
     The section heading below is what scripts/validate/nfr_lint.py looks for; keep the four role lines, the actions
     and the dependency note. Thresholds here are proposals for the team to set; none come from the policy files. -->

## Error budget policy

Owner: <budget_owner>
Authors: <budget_authors>
Reviewers: <budget_reviewers>
Approvers: <budget_approvers>

Budget: one minus the SLO target over the SLO window, for each SLI in `docs/eos/slo.md`.

### Actions by budget state

| Budget state | Actions |
|---|---|
| More than <healthy_threshold> remaining | Ship as normal. Actions: <healthy_actions> |
| Less than <low_threshold> remaining | Actions: <low_actions> |
| Spent | Actions: <spent_actions>. Feature releases wait until the budget recovers or the Approvers record an exception. |

### Dependency misses

Dependency: misses caused by a dependency outside our control are <dependency_policy>. Each exclusion is reviewed and
recorded in the postmortem for the incident.

### Review

This policy is reviewed every <review_period> by the Reviewers; changes are approved by the Approvers.
