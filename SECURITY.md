# Security Policy

This repo holds engineering *configuration, process and plugin skills*, not application secrets. No real credentials, API keys, tokens, or production environment files are committed here. See [`policies/security-policy.md`](policies/security-policy.md).

## Reporting a vulnerability

Please report privately; do not open a public issue for a vulnerability.

1. Use GitHub's private vulnerability reporting: the **Security** tab of https://github.com/RijulBhardwaj/engineering-operating-system, then **Report a vulnerability**. (If that button is missing, open a minimal public issue asking for a private contact channel, without details.)
2. Include what you found, the file or script involved, steps to reproduce, and the impact you see.
3. Expect an acknowledgement; this is a solo-maintained project, so there is no response-time guarantee.

In scope: the plugin's skills, hooks and scripts (`skills/`, `hooks/`, `scripts/`), the bootstrap scripts, and the CI workflows. Notable cases: a script that writes outside its target directory, runs untrusted input, or leaks environment data; a hook that blocks or alters a session without opt-in.

Out of scope: vulnerabilities in vendored third-party skills (report upstream; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)) and in Claude Code itself.

## If you find a committed secret

Rotate it at the provider immediately, then strip it from history (`git filter-repo` or BFG) and force-push with explicit awareness that this rewrites history, never silently.

## Scope

Covers this repo only. Per-project security policy lives in that project's own `SECURITY.md`, inheriting the baseline in `policies/security-policy.md`.
