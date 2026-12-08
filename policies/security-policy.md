# Security Policy (baseline, all projects inherit)

Rule ID prefix: `SEC`. Status: proposal v1. The condensed day-to-day version is `.claude/rules/security.md`; reporting and disclosure are in `SECURITY.md`.

## Purpose

State the baseline every project inherits. A project may add stricter requirements and may not weaken this baseline without an ADR and human sign-off (SEC-R7).

## Scope

Every repository bootstrapped from this system, and the plugin itself. Lifecycle controls are in `secure-sdlc-policy.md`; agent controls in `agent-permissions.md`; dependencies in `dependency-policy.md` and `supply-chain-policy.md`.

## Rules

| ID | Rule | Enforcement | Basis | Waiver |
|---|---|---|---|---|
| SEC-R1 | No secrets in the repository or its history. Secrets are scanned on the working tree and on the PR range. | `scripts/gate/steps.d/63-history-secrets.sh`, `scripts/gate/run.sh`, `.github/workflows/security.yml` | R-C s4 gate 1 (S21) | no |
| SEC-R2 | Projects ship `.env.example` with placeholders only. | manual (owner: code-reviewer) | R-C s8 | yes |
| SEC-R3 | A secret found in a repo is rotated at the provider first, then scrubbed from history; never left in place. | manual (owner: security-engineer) | R-C s9 item 8 | no |
| SEC-R4 | Tokens are least-privilege, scoped, with separate dev and prod credentials. | manual (owner: security-engineer) | R-C s2 (S9) | yes |
| SEC-R5 | Code handling user input, authentication or external APIs meets an OWASP baseline (validation, output encoding, authz checks, rate limiting, encrypted transit, audit logging of sensitive actions); the ASVS target level is set per risk tier in `secure-sdlc-policy.md`. | manual (owner: security-engineer) | R-C s1, s2 (S3) | yes |
| SEC-R6 | AI agents have scoped tool permissions and treat tool output as data (see AGENT-PERM-R1 to R10). | `scripts/validate/permissions_lint.py` | R-C s5 (S14, S19) | no |
| SEC-R7 | A project may not weaken this baseline without an ADR that records why and a human approval record for that ADR. | `scripts/validate/adr_lint.py`, `scripts/gate/approvals-check.py` | R-C s2 stage 4 (proposal), s6 item 5 | no |
| SEC-R8 | A skipped security step (tool missing) is reported as skipped and is never a pass; a required layer that is skipped fails unless a waiver covers it. | `scripts/gate/run.sh`, `scripts/gate/waiver-check.py` | R-C s2 stage 7, s5 last row | yes |
| SEC-R9 | Input is validated, output encoded and authorisation checked on every access path; sensitive logic (pricing, entitlements, keys) stays server-side. | manual (owner: security-engineer) | existing policy | yes |
| SEC-R10 | Database access is scoped per tenant or user (row-level security or equivalent) wherever one table holds data of more than one user. | manual (owner: security-engineer) | existing policy; R-C s8 | no |
| SEC-R11 | The Stop gate blocks finishing while the gate report is missing, failing or stale by source fingerprint, so a security step is not skipped by ending the session. | `scripts/hooks/stop_gate.py` | existing policy | no |

## Rationale

See [R-C security and governance](../docs/research/R-C-security-governance.md): section 8 records the gaps this rewrite closes (the previous policy had no scanning, severity or exception-expiry rules), section 4 gate 1 for secret scanning, section 5 for skipped-tool and self-approval failure modes. SEC-R1 to R7, R9 and R10 keep the intent of the earlier two-paragraph baseline.

## Enforcement

- SEC-R1, R8: Gate: lint, tests, dependency audit, SAST, secret scan; report fields `complete` and `skipped`. Path: `scripts/gate/run.sh` (existing).
- SEC-R11: Stop hook, on by default: blocks finishing when `docs/eos/gate-report.json` is missing, failing or stale. Path: `scripts/hooks/stop_gate.py` (existing).
- SEC-R3, R6: PreToolUse hook, on by default: denies force-push, `--no-verify` and `rm -rf` of root, home or `.git`; asks before push to main, merges, deploy and publish. Path: `scripts/hooks/guard_bash.py` (existing).
- SEC-R2, R4, R5, R9, R10: Stage 8 review council. Path: `.claude/rules/release-review-passes.md` (existing).

## Exceptions

Waivable rules (Waiver = yes) may be excepted only by a waiver under [exceptions-and-waivers-policy.md](exceptions-and-waivers-policy.md). SEC-R1, R3, R6, R7, R10 and R11 cannot be waived.
