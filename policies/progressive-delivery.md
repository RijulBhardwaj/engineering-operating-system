# Progressive delivery and release policy

Policy ID prefix: `PD`. Status: proposal. Version 1. Covers deployment, rollback, feature flags, versioning and the changelog.

## Scope

Applies to every release of a project that has a deploy step, and to this plugin's own releases for the versioning and changelog rules. Flag expiry days come from `policies/factory-thresholds.yaml` (`flag_expiry_days`, default 14, a proposal).

## Rules

- **PD-R1** A release has a written rollback plan with the command, explicit numeric trigger thresholds set before deploy, and an owner. Without it, ship is refused.
- **PD-R2** Verification is the pasted, timestamped output of a real request against the target environment. A 200 from a health endpoint alone is not verification.
- **PD-R3** A canary or staged rollout is compared against a control, uses a dozen or fewer user-visible metrics (error ratio, latency) and not noisy ones such as CPU, and pauses for a human when it diverges.
- **PD-R4** Each new feature flag has an owner, an expiry date and a removal task, and defaults to off. Flags are listed in a register; a flag past expiry fails the audit.
- **PD-R5** An agent never deploys on its own authority. Deploy requires a human approval record bound to the commit.
- **PD-R6** Versions follow SemVer. A public API is declared; released versions are immutable and a tag is never moved or reused.
- **PD-R7** The bump level derived from Conventional Commits (`fix` PATCH, `feat` MINOR, `BREAKING CHANGE` or `!` MAJOR) must not be lower than the declared version bump.
- **PD-R8** `CHANGELOG.md` follows Keep a Changelog: dated heading per version, grouped Added, Changed, Deprecated, Removed, Fixed, Security, latest first. Entries describe changes in the diff, not the commit log, and a removal follows an earlier deprecation. A MAJOR release has migration notes.

## Enforcement

| Rule | Mechanism | Path | Status |
|---|---|---|---|
| PD-R1, R2 | Ship readiness lines | `scripts/release/ship-check.sh` | planned (G-070) |
| PD-R1, R2 | Ship report template | `templates/release/ship-report-template.md` | planned (G-053) |
| PD-R4 | Flag audit | `scripts/release/flag-audit.sh` | planned (G-052) |
| PD-R5 | Approval record check | `scripts/gate/approvals-check.py` | planned (G-007) |
| PD-R6, R7 | Bump check | `scripts/release/bump-check.sh` | planned (G-052) |
| PD-R8 | Changelog validator | `scripts/validate/changelog.py` | planned (G-052) |
| PD-R3 | Ship skill guidance | `skills/eos-ship/SKILL.md` | existing, edit planned (G-051) |

## Rationale

Canary guidance (small, representative, compared with control, human on divergence) and flag lifecycle (inventory, expiry, all-off fallback) are in R-D stage 10b (S14, S15). A missing rollback plan and declaring success from a health endpoint are the listed agent failure modes there. SemVer immutability, the Conventional Commits mapping and Keep a Changelog structure are in R-D stage 10a (S11, S12, S13); a wrong bump and invented changelog entries are the listed failure modes. Trunk-based short-lived branches support small releases (R-D cross-cutting evidence, S4). The 14-day flag expiry is a proposal.

## Waivers

Through `docs/eos/security/waivers.jsonl` (`schemas/waiver.schema.json`), citing the rule ID, with owner, approver and expiry of at most 90 days; `scripts/gate/waiver-check.py` rejects expired records. PD-R5 and PD-R6 are not waivable.
