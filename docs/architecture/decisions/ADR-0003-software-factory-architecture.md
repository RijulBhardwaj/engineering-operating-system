# ADR-0003: Software factory architecture

**Date:** 2026-12-08
**Status:** Accepted (2026-12-08: shipped in 1.2.0 via merged PRs #59 and #60)

## Context
ADR-0002 packaged the lifecycle as a plugin whose skills are prompts. A prompt can be skipped, and a model's statement that a stage is done is not evidence. The research under `docs/research/` (R-B section 6 and failure mode F12 on unreliable self-assessment; R-C section 5 on fabricated evidence) points to checks that do not depend on the author. The factory adds scripts, a stage runner and reviewer personas around the existing skills (`docs/factory/FACTORY.md`).

## Problem statement
How should a 12-stage AI development lifecycle decide that a stage is done, who may approve, and how much of that can be checked without a model or network?

## Requirements
- A stage exit is a script exit code or a file, not a claim.
- A reviewer cannot approve its own work, and an edit after review is detected.
- A check that cannot run never counts as a pass.
- Every loop has a cap that ends in a human decision.
- Enforcement must not block a stranger's session by default (ADR-0002).
- Most of the system must be testable offline.

## Alternatives considered
| Option | Pros | Cons |
|---|---|---|
| Skills only, model judges completion | Least code | A skipped step is invisible; self-assessment is unreliable (R-B) |
| One reviewer with full project context | Simple dispatch | Anchors on the author's summary; no fresh-eyes check (R-A stage E) |
| Elephant and goldfish reviewers, hash-bound verdicts, runner with exit commands, opt-in hooks (chosen) | Mechanical evidence; staleness detected; separable roles | More scripts to maintain; reviewer judgement still unverified |
| Mandatory enforcement hooks in `hooks.json` | Stronger against skipped steps | Can block users; hook payload fields unverified inside Claude Code |

## Evaluation criteria
Evidence strength, independence of review, safe default for adopters, offline testability, maintenance cost for one maintainer.

## Decision
1. **Elephant and goldfish binding.** A goldfish reviews one artifact and a rubric with no history; an elephant also reads the PRD, accepted ADRs and a memory file. Reviewers are read-only agents. `verdict.py write` is the only verdict writer and computes the artifact, rubric, reply and input hashes itself; `verdict.py check` reports `STALE` on any change (`docs/factory/ELEPHANT_GOLDFISH.md`).
2. **Fail-closed gates.** Exit 3 (skipped) is never a pass; a missing script is `unavailable` and fails the stage; a required layer that is skipped fails the gate. Human approvals are written only by `approve.py`, bound to a commit and the artifact hash; `--commit approved` reads the commit from the record and tolerates later commits of approval files and documents only.
3. **Runner state machine.** `scripts/factory/run.py` holds the stage table (`stages.yaml`) and is the only writer of `docs/eos/run-state.json`. A stage advances only when its exit commands pass and no escalation is open. Entering a stage re-checks its predecessor. Caps (rounds, iterations, wall clock, cost) open escalations that only a human resolves. `resume` compares a tree hash that excludes files the runner itself writes.
4. **Opt-in enforcement hooks.** `hooks.json` keeps only the advisory `SessionStart` hook. Pre-tool guard, config-change approval, stop gate and subagent-stop attestation ship as `hooks/enforce.hooks.example.json` and are enabled by copying them into project settings.
5. **Offline versus live verification.** Scripts, lints, gate, runner and a recorded 12-stage demo walk are tested offline with fixtures. Model behaviour, reviewer quality, hook semantics inside Claude Code and `claude plugin eval` results are not verified and are documented as such (`docs/factory/LIMITATIONS.md`).

## Rationale
Putting the decision in files and exit codes lets CI and a second person recheck it. Separating author, goldfish and elephant addresses self-review and anchoring. Fail-closed handling of skipped checks removes the commonest way a gate passes by not running. Keeping hooks opt-in preserves the ADR-0002 rule that the plugin does not block strangers.

## Trade-offs
- Many scripts and schemas to maintain; `docs/factory/INTERFACES.md` is the contract and must change with them.
- Hash binding makes a trivial edit after review force a re-review.
- Reviewers share a model family; a shared blind spot can pass all of them.
- Without the SubagentStop audit event, verdict attestation is `self-asserted`.
- `--commit approved` does not bind documents other than the approved artifact.

## Risks
- Hook payload names and Stop semantics may differ from what the scripts parse (not verified offline).
- Thresholds in `policies/factory-thresholds.yaml` are proposals, not sourced standards.
- No live run has shown that a model follows the skills end to end.

## Consequences
New `scripts/factory/`, `scripts/gate/`, `scripts/evals/`, ten more schemas, reviewer personas listed in `plugin.json`, and CI jobs for offline evals and the demo walk. Version 1.1.0. Moving this ADR to Accepted needs a maintainer decision and, ideally, a live session and eval run recorded in `docs/factory/LIMITATIONS.md`.

## Validation evidence
Offline only: `python3 -m pytest -q tests`, `bash scripts/validate/all.sh`, `python3 scripts/evals/offline.py` and the demo walk in `examples/factory-demo/`. No live Claude Code run and no `claude plugin eval` run.

## Related
ADRs: ADR-0002. Docs: `docs/factory/FACTORY.md`, `docs/factory/INTERFACES.md`. Research: R-A, R-B, R-C, R-D under `docs/research/`.
