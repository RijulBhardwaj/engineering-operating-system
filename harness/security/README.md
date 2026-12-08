# Security

**Status: implemented.** Standards: `.claude/rules/security.md`, `policies/security-policy.md`. CI: `.github/workflows/security.yml` (gitleaks). The project gate (`scripts/gate/run.sh`) runs gitleaks if installed, else a simple regex scan. Dependency review was tried and removed because this repo has no package manifests.
