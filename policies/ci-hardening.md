# CI Hardening Policy

Rule ID prefix: `CI`. Status: proposal v1. Rules marked proposal in Basis are good practice not taken from an opened source in the research report.

## Purpose

Keep the pipeline that runs the gate from being weakened, bypassed or used to leak credentials.

## Scope

`.github/workflows/**`, `.github/rulesets/**`, `.github/CODEOWNERS`, and project-local gate steps.

## Rules

| ID | Rule | Enforcement | Basis | Waiver |
|---|---|---|---|---|
| CI-R1 | Workflows declare least-privilege `permissions` explicitly. | `scripts/gate/workflow-lint.sh` | proposal | yes |
| CI-R2 | Third-party actions are pinned to a full commit SHA. | `scripts/gate/workflow-lint.sh` | proposal | yes |
| CI-R3 | No `pull_request_target` job checks out and runs untrusted pull request code, and no workflow echoes secrets. | `scripts/gate/workflow-lint.sh` | proposal | no |
| CI-R4 | A change to workflows, gate steps or linter configs needs a `gate-change` approval record matching the diff hash. | `scripts/gate/steps.d/10-gate-integrity.sh` | R-C s4 gate 7 (analogy); INTERFACES s4 | no |
| CI-R5 | The default branch is protected by a ruleset requiring review and passing checks; agents cannot push to it. | `scripts/validate/rulesets.py`, `.github/rulesets/main.json` | R-C s2 stage 10 (S9, S16) | no |
| CI-R6 | Secret scanning runs on pull requests and on pushes to the default branch. | `.github/workflows/security.yml` | R-C s4 gate 1 (S21) | no |
| CI-R7 | `.github/CODEOWNERS` covers policies, the approvals and waivers files, workflows and gate scripts. | `.github/CODEOWNERS` | R-C s3 (approvals) | yes |
| CI-R8 | Agent sessions in CI use short-lived, scoped credentials kept outside the working environment, with audit logging of operations. | manual (owner: devops-engineer) | R-C s2 (S9) | yes |

## Rationale

See [R-C security and governance](../docs/research/R-C-security-governance.md) section 2 (cloud-session pattern: credentials behind a proxy, push restrictions through branch protection, SLSA build levels) and section 4 gates 1 and 7. CI-R1 to R3 are proposals added by this policy; `workflow-lint.sh` is a planned gate script and its checks are defined by its own tests.

## Exceptions

Waivers per [exceptions-and-waivers-policy.md](exceptions-and-waivers-policy.md); CI-R3 to R6 cannot be waived.
