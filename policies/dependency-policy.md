# Dependency Policy

Rule ID prefix: `DEP`. Status: proposal v1. Pinning, SBOM, licence and provenance rules are in `supply-chain-policy.md`; skill and MCP intake is in `skill-installation-policy.md`.

## Purpose

Keep the dependency set small, justified and free of known critical vulnerabilities.

## Scope

Any package added to a project or to this plugin, direct or transitive.

## Rules

| ID | Rule | Enforcement | Basis | Waiver |
|---|---|---|---|---|
| DEP-R1 | Prefer the standard library or a native platform feature over a new dependency. | manual (owner: code-reviewer) | existing policy; R-C s8 | yes |
| DEP-R2 | When a new dependency is justified, the PR description records why. | manual (owner: code-reviewer) | existing policy; R-C s8 | yes |
| DEP-R3 | New or changed dependencies are checked before merge by the gate, not only by CI review. | `scripts/gate/deps-check.sh`, `scripts/gate/steps.d/30-deps.sh` | R-C s4 gate 3 (S22) | yes |
| DEP-R4 | No dependency with a known critical vulnerability merges without an unexpired waiver. | `scripts/gate/steps.d/62-sca.sh`, `scripts/gate/waiver-check.py` | R-C s4 gate 2 (S13) | yes |
| DEP-R5 | Pin container images by tag or digest, never `latest`; a lockfile is committed and builds are reproducible from it (see `supply-chain-policy.md`, SUPPLY-R1). | `scripts/gate/deps-check.sh` | existing policy | yes |
| DEP-R6 | Licence allowlist: MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause, ISC. Copyleft (GPL, LGPL, AGPL, MPL, SSPL), unknown and missing licences need explicit human approval (see `human-approval-points.md`, HAP-R1). | `scripts/gate/steps.d/64-licence.sh` | existing policy | yes |
| DEP-R7 | Run the audit tool for the ecosystem (`npm audit`, `pip-audit` or the equivalent) in the gate. | `scripts/gate/run.sh` | existing policy | yes |
| DEP-R8 | No unexplained install or postinstall scripts: check what a package runs at install time before adding it. | manual (owner: code-reviewer) | existing policy | yes |
| DEP-R9 | Check the package name for typosquatting and the maintainer for abandonment before adding it (see SUPPLY-R2). | `scripts/gate/deps-check.sh` | existing policy | yes |
| DEP-R10 | Do not fetch and execute remote code in build steps. | manual (owner: code-reviewer) | existing policy | no |
| DEP-R11 | Remove dependencies that a change makes unused. | manual (owner: code-reviewer) | existing policy | yes |

## Rationale

See [R-C security and governance](../docs/research/R-C-security-governance.md) section 8 (the earlier policy relied on dependency-review CI, which has since been removed) and section 5 (hallucinated dependencies, S22). DEP-R3 moves the check into the gate. DEP-R5 to R11 keep the earlier rules of this policy.

## Enforcement

- DEP-R7: Audit layer of the gate: lint, tests, dependency audit, SAST and secret scan; the report records `complete` and `skipped`. Path: `scripts/gate/run.sh` (existing).
- DEP-R3, R4: Stop hook, on by default: blocks finishing when `docs/eos/gate-report.json` is missing, failing or stale by source fingerprint. Path: `scripts/hooks/stop_gate.py` (existing).

## Exceptions

Waivers per [exceptions-and-waivers-policy.md](exceptions-and-waivers-policy.md). DEP-R10 cannot be waived. A waiver for DEP-R4 names the CVE or advisory id in its scope.
