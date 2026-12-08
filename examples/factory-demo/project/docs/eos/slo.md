# SLO: correct median

## SLIs and targets
| SLI | Outcome | Measurement | Good / total | Target | Window | Rationale |
|---|---|---|---|---|---|---|
| Correct result | Caller gets the right median | unit and property tests in CI | good runs / total runs | 99.9 % | 28 days rolling | Guess; no history yet |

## Error budget policy
Owner: maintainer
Authors: maintainer
Reviewers: reviewer
Approvers: approver

Actions: when the budget is spent, freeze feature work and fix test failures first.
Dependency misses: misses caused by the Python runtime are logged and excluded after review.
