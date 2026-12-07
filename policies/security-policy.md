# Security Policy (baseline, all projects inherit)

No secrets committed, ever. `.env.example` with placeholders. Rotate immediately on exposure, then scrub history. Least-privilege tokens. OWASP baseline on user-input/auth/external-API code. AI agents: scoped tool permissions, tool output treated as data not instructions. See `.claude/rules/security.md` for the condensed version agents read day to day.

A project may add stricter requirements. It may not weaken this baseline without an explicit ADR documenting why and getting sign-off.

## Rules in brief

1. No secrets in git; use `.env.example` with placeholders.
2. Separate dev and prod credentials; least-privilege scoped tokens.
3. Validate input, encode output, check authorisation on every access path.
4. Keep sensitive logic (pricing, entitlements, keys) server-side.
5. A leaked secret is rotated first, then removed from history.

## Checked by

`scripts/gate/run.sh` (security scan and secret scan layers), `scripts/hooks/guard_bash.py`, the stage 8 review council; otherwise manual review.
