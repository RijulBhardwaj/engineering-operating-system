# Design review policy

Policy ID prefix: `DREV`. Status: proposal. Version 1.

## Scope

Applies to review of the PRD, design, ADRs, threat model and plans before code is written. Reviewer roles: goldfish (sees one artifact only) and elephant (sees project context). Loop caps come from `policies/factory-thresholds.yaml` (`review_max_rounds`).

## Rules

- **DREV-R1** Mechanical lints run before any model reviewer. A model review is not started on an artifact that fails its lint.
- **DREV-R2** The reviewer is a fresh agent each round with read-only tools (`Read, Grep, Glob`) and is a different identity from the author. Self-review is invalid.
- **DREV-R3** A review verdict is a file bound by sha256 to the exact artifact and its declared inputs. An approval of an earlier version is stale and does not count.
- **DREV-R4** Both roles run for the design: goldfish for self-containedness, elephant for consistency with prior ADRs, specs and the repository.
- **DREV-R5** The reviewer is told to skip style and cosmetic issues. Findings carry a severity and a check ID.
- **DREV-R6** A review loop stops after three rounds without approval and opens an escalation to a human. It does not continue by rewording.
- **DREV-R7** Threat-model review is mandatory when the project risk profile is elevated or regulated, or the design touches auth, PII, payments or a new trust boundary.
- **DREV-R8** The agent never approves its own escalation. Human approval points are those listed in `docs/factory/INTERFACES.md` section 6.

## Enforcement

| Rule | Mechanism | Path | Status |
|---|---|---|---|
| DREV-R1 | Design gate runs lints, then verdict check | `scripts/gate/design-gate.sh` | planned (G-037) |
| DREV-R2 | Read-only reviewer agents | `.claude/agents/design-goldfish.md` | planned (G-047) |
| DREV-R2, R3 | Hash binding and identity checks | `scripts/gate/verdict.py` | planned (G-003) |
| DREV-R4 | Elephant reviewer | `.claude/agents/design-elephant.md` | planned (G-047) |
| DREV-R5 | Rubric and findings schema | `schemas/verdict.schema.json` | existing |
| DREV-R6 | Three-round cap | `scripts/loops/spec-review-loop.sh` | planned (G-037) |
| DREV-R7 | Threat lint | `scripts/validate/threat_lint.py` | planned (G-025) |
| DREV-R8 | Approval records | `scripts/gate/approvals-check.py` | planned (G-007) |

## Rationale

SSDF PW.2.1 asks for review by people or processes not involved in the design, with findings recorded (R-A stage E, S1). A reviewer that has not seen the author's reasoning, with pinned read-only tools, is what improves results, not delegation alone (R-A stage E, S15). A reviewer asked for problems always finds some, so cosmetic findings are excluded (S15). Stale approval and rubber-stamp self-review are named failure modes (R-A stage E). The goldfish/elephant allocation table is judgement in the research, not measured. Review capacity can become a bottleneck, so mechanical checks go first (R-A stage E, S10).

## Waivers

A waiver of a rule uses `docs/eos/security/waivers.jsonl` (`schemas/waiver.schema.json`), owner and approver distinct, expiry at most 90 days, checked by `scripts/gate/waiver-check.py`. DREV-R2 and DREV-R3 are not waivable for ship decisions.
