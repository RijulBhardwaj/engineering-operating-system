# Dependency Policy

## Rules

1. Prefer the standard library or platform feature over a new dependency. When one is justified, record why in the PR description.
   Why: each dependency adds supply-chain, upgrade and licence risk.
2. Commit a lockfile. Builds are reproducible from it.
3. Pin versions: exact versions or a lockfile-resolved range. Pin container images by tag or digest, never `latest`.
4. Licence allowlist: MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause, ISC. Anything else needs approval.
5. Copyleft (GPL, LGPL, AGPL, MPL, SSPL) and unknown or missing licences need explicit human approval (see `human-approval-points.md`).
6. Run the audit tool for the ecosystem: `npm audit`, `pip-audit`, or the equivalent. No known critical vulnerability merges without a documented, approved exception.
7. No unexplained install or postinstall scripts. Check what a package runs at install time before adding it.
8. Check the package name for typosquatting and the maintainer for abandonment before adding it.
9. Do not fetch and execute remote code in build steps.
10. Remove dependencies a change makes unused.

## Checked by

- Audit layer in `scripts/gate/run.sh`.
- Stage 9 supply-chain pass: lockfile, licences, install scripts, image pins.
- Rules 1, 7, 8: manual review.
