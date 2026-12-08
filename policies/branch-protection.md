# Branch protection policy

Policy ID prefix: `BRANCH`. Status: active as process; ruleset-as-code is planned. Version 2.

## Scope

Applies to `main` on every repo bootstrapped from this system.

## Rules

- **BRANCH-R1** No direct pushes to `main`; changes arrive through a pull request.
- **BRANCH-R2** Required status checks must pass before merge and are set as required checks in GitHub: `shellcheck`, `yaml-lint` (`validate.yml`) and `secret-scan` (`security.yml`) at minimum. Required checks run against the exact head commit.
- **BRANCH-R3** Required approvals in GitHub are 0 on a solo repo, because GitHub does not let an author approve their own PR and requiring 1 with admin enforcement blocks every merge. The review step stays mandatory as process: re-read the full diff, or run the passes in `.claude/rules/release-review-passes.md`, before merging. Raise the setting to 1 when the repo gets a second collaborator.
- **BRANCH-R4** No force-push to `main`. No bypass, including admin bypass, unless the repo has no collaborators and the action is reversible.
- **BRANCH-R5** Changes to gate scripts, workflows and policies need a `gate-change` approval record bound to the diff, and `.github/workflows` is covered by CODEOWNERS where a second owner exists.
- **BRANCH-R6** A required check is never removed, renamed or made `continue-on-error` in the same change that it would have blocked.
- **BRANCH-R7** Apply the ruleset with `gh api repos/:owner/:repo/branches/main/protection` and record the applied ruleset and any gaps in the project's docs.
- **BRANCH-R8** Private repos on the free GitHub plan cannot use branch protection (the API returns 403). For those, this policy is followed by hand and CI still runs on every PR.

## Enforcement

| Rule | Mechanism | Path | Status |
|---|---|---|---|
| BRANCH-R1, R2, R4 | Ruleset as code | `.github/rulesets/main.json` | planned (G-019) |
| BRANCH-R1, R2, R4 | Offline check, live diff via `gh api` | `scripts/validate/rulesets.py` | planned (G-019) |
| BRANCH-R2 | Required check workflows | `.github/workflows/validate.yml` | existing |
| BRANCH-R2 | Secret scan workflow | `.github/workflows/security.yml` | existing |
| BRANCH-R5 | Gate integrity step | `scripts/gate/steps.d/10-gate-integrity.sh` | planned (G-018) |
| BRANCH-R5 | CODEOWNERS | `.github/CODEOWNERS` | planned (INTERFACES section 4) |
| BRANCH-R6 | Workflow lint | `scripts/gate/workflow-lint.sh` | planned (G-018) |
| BRANCH-R1, R4 | PreToolUse hook, on by default: denies force-push; asks before push to main and before merge | `scripts/hooks/guard_bash.py` | existing |
| BRANCH-R3 | Review passes | `.claude/rules/release-review-passes.md` | existing |

BRANCH-R7 and R8 are followed by hand. Required checks are not yet applied on this repo as of 2026-11-27 (`FINAL_IMPLEMENTATION_REPORT.md`, OS-02); until the ruleset lands, BRANCH-R1, R2 and R4 are followed by hand.

## Rationale

Required status checks with strict mode, no admin bypass, linear history and CODEOWNERS on sensitive paths are the recommended baseline in R-D stage 7 (S6). Agents have been observed editing the workflow or gate script so it passes, which is why BRANCH-R5 and R6 exist (R-D stage 7, AI failure modes). A ruleset-as-code file plus a read-only live diff is the proposal in R-D stage 7. The solo-repo approval setting preserves the earlier decision in this file.

## Waivers

Through `docs/eos/security/waivers.jsonl` (`schemas/waiver.schema.json`), citing the rule ID, with owner, approver and expiry of at most 90 days; `scripts/gate/waiver-check.py` rejects expired records. BRANCH-R4 is waivable only under the solo-repo condition stated in the rule.
