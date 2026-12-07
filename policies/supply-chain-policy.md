# Supply Chain Policy

Rule ID prefix: `SUPPLY`. Status: proposal v1. Extends `dependency-policy.md`. Numeric values (such as `dep_min_age_days`) are proposals in `factory-thresholds.yaml`.

## Purpose

Know what a project depends on, keep it verifiable, and catch hallucinated or malicious packages that an AI agent may introduce.

## Scope

Package dependencies, build outputs and release artifacts of any project run through the factory. Skills, MCP servers and plugins are covered by `skill-installation-policy.md` and `mcp-and-tool-governance-policy.md`.

## Rules

| ID | Rule | Enforcement | Basis | Waiver |
|---|---|---|---|---|
| SUPPLY-R1 | A lockfile is required and versions are pinned. | `scripts/gate/deps-check.sh` | R-C s9 item 5 | yes |
| SUPPLY-R2 | Every added package exists in its registry and is not near-named to a popular package (typosquat check). | `scripts/gate/deps-check.sh`, `scripts/gate/steps.d/30-deps.sh` | R-C s4 gate 3, s5 (S22) | no |
| SUPPLY-R3 | A new package must be older than `dep_min_age_days` or have a recorded maintainer signal (proposal). | `scripts/gate/steps.d/30-deps.sh` | R-C s4 gate 3 (proposal) | yes |
| SUPPLY-R4 | Lockfiles are scanned for known vulnerabilities; critical and high findings fail without an unexpired waiver. | `scripts/gate/steps.d/62-sca.sh`, `scripts/gate/waiver-check.py` | R-C s4 gate 2 (S13) | yes |
| SUPPLY-R5 | A CycloneDX SBOM is produced per release, is schema-valid, has a non-zero component count, and its hash is recorded. | `scripts/gate/steps.d/65-sbom.sh` | R-C s4 gate 5 (S15) | yes |
| SUPPLY-R6 | Every dependency licence is on the allow list; an unknown licence fails (proposal). | `scripts/gate/steps.d/64-licence.sh` | R-C s4 gate 6 (proposal) | yes |
| SUPPLY-R7 | Released artifacts carry build provenance; the target is SLSA Build L2 and the level reached is recorded in the ship report. | manual (owner: devops-engineer) | R-C s9 item 5 (S16) | yes |
| SUPPLY-R8 | A vulnerability accepted for a release is recorded as a VEX statement next to the SBOM. | manual (owner: security-engineer) | R-C s9 item 5 (S15) | yes |

## Rationale

See [R-C security and governance](../docs/research/R-C-security-governance.md) section 5 (a study reports hallucinated package rates of at least 5.2 percent for commercial and 21.7 percent for open-source models, S22), section 4 gates 2, 3, 5, 6 and 10, and section 9 item 5. Gate step names are those in the factory interface contract; the third-party tool formats they parse are unverified.

## Exceptions

Waivers per [exceptions-and-waivers-policy.md](exceptions-and-waivers-policy.md); SUPPLY-R2 cannot be waived.
