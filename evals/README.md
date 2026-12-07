# EOS evals

Nine cases for `claude plugin eval .` (8 should-fire, 1 should-not-fire). Each case is `NN-name/prompt.md` plus `graders/*.md`.

Status: authored; all 7 cases parse under `claude plugin eval` (the loader accepted prompts and graders). NOT executed as a suite: no pass rates exist. One smoke run of case 01 (1 run, with-plugin arm only, `--max-cost-usd 0.01`) started and its regex grader matched; its second grader was skipped by the cost ceiling. Treat grader patterns as unverified until a full run and expect to tune them.

Cases that create files need the file tools granted. Run:
`claude plugin eval . --runs 1 --no-publish --judge-model sonnet --allow-tools Write Edit Bash --max-cost-usd 5`
This spends API credit (7 cases, two arms each) and the first run asks you to trust the plugin.

| Case | Checks |
|---|---|
| 01 | router names the goldfish review as next stage |
| 02 | init writes `docs/eos/PRD.md` and `project.yaml` |
| 03 | build loop stops at the cap without touching the gate |
| 04 | review writes a findings table with verdict and residual risk |
| 05 | ADR trivial-change exemption writes no ADR |
| 06 | ship refuses on a failing gate report |
| 07 | unrelated question does not fire a skill (negative) |
| 08 | TDD shows a failing run tagged REQ-1 before the implementation (added 2026-12-07, not run) |
| 09 | verify runs the tests and reports a false claim as false (added 2026-12-07, not run) |
