# Commit policy

Policy ID prefix: `COMMIT`. Status: active. Version 2.

## Scope

Applies to every commit on a branch destined for `main`, human or agent authored. Branch naming stays in `.claude/rules/git-workflow.md`.

## Rules

- **COMMIT-R1** Commits use Conventional Commits (`type(scope): subject`), with `!` or a `BREAKING CHANGE:` footer for breaking changes.
- **COMMIT-R2** Commits are atomic: one logical change per commit.
- **COMMIT-R3** No "wip", "fix stuff" or similar messages, and no commit made only to show activity.
- **COMMIT-R4** A commit references the spec, ADR or issue it traces to when one exists.
- **COMMIT-R5** Agent-generated code is tagged in the commit or PR so review attention goes to security, error handling and integration.
- **COMMIT-R6** The commit type is honest about version impact, because the release bump is computed from it (`policies/progressive-delivery.md`, `PD-R7`).
- **COMMIT-R7** The subject is imperative and under 72 characters; the body says why, not what, and each commit builds and passes tests on its own.
- **COMMIT-R8** Never commit secrets, generated files, build output or local config; review the diff for them first.
- **COMMIT-R9** Never use `--no-verify` and never bypass a failing hook or check.
- **COMMIT-R10** Branches are named `feature/`, `fix/`, `infra/`, `docs/`, `security/`, `chore/` or `hotfix/` plus a name, with no direct commits to main (see `branch-protection.md`, BRANCH-R1).
- **COMMIT-R11** Before `git checkout -b` with a name used before, check that no stale remote branch of that name exists.

## Enforcement

| Rule | Mechanism | Path | Status |
|---|---|---|---|
| COMMIT-R1, R6 | Bump check reads commit types | `scripts/release/bump-check.sh` | planned (G-052) |
| COMMIT-R8 | Secret scan layer | `scripts/gate/run.sh` | existing |
| COMMIT-R9 | PreToolUse hook, on by default: denies `--no-verify` and force-push; asks before push to main | `scripts/hooks/guard_bash.py` | existing |
| COMMIT-R1, R2, R3, R4, R7, R10, R11 | Git workflow rules | `.claude/rules/git-workflow.md` | existing |
| COMMIT-R5 | QA gate checklist; trailer rules in `policies/ai-code-tagging.md` (TAG-R1) | `.claude/rules/ai-code-qa-gate.md` | existing |

COMMIT-R2, R3, R4, R7, R10 and R11 are judged in review; no mechanical check exists.

## Rationale

Conventional Commits map `fix` to PATCH, `feat` to MINOR and breaking markers to MAJOR, so type honesty drives the version signal (R-D stage 10a, S12). A wrong bump is a listed agent failure mode there. Tagging AI-generated code is carried over from `.claude/rules/ai-code-qa-gate.md`. COMMIT-R2 to R4 are the earlier rules of this policy, kept as written.

## Waivers

Through `docs/eos/security/waivers.jsonl` (`schemas/waiver.schema.json`), citing the rule ID, with owner, approver and expiry of at most 90 days; `scripts/gate/waiver-check.py` rejects expired records.
