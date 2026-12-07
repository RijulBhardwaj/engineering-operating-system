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

## Rationale

See [R-C security and governance](../docs/research/R-C-security-governance.md) section 8 (the earlier policy relied on dependency-review CI, which has since been removed) and section 5 (hallucinated dependencies, S22). DEP-R3 moves the check into the gate.

## Exceptions

Waivers per [exceptions-and-waivers-policy.md](exceptions-and-waivers-policy.md). A waiver for DEP-R4 names the CVE or advisory id in its scope.
