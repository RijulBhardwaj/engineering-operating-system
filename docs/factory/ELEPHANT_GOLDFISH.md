# Elephant and goldfish reviewers

The factory uses two kinds of reviewer subagent. A goldfish sees one artifact and nothing else. An elephant sees the project: requirements, accepted decisions and a memory file. Their verdicts are files bound to the bytes they reviewed, so an edit after approval is detected mechanically. This page describes the pattern, how the repository binds it, what each reviewer catches, and where it stops working. Overview: [FACTORY.md](FACTORY.md). Attacks on this mechanism: [THREAT_MODEL.md](THREAT_MODEL.md).

## The pattern

Definitions come from [R-D](../research/R-D-delivery-ops.md) ("Definitions") and [R-A](../research/R-A-discovery-design.md) stage E.

- **Goldfish**: a fresh-context reviewer. It gets the artifact and a brief, with no history. Claude Code non-fork subagents work this way: they do not see the conversation history, only the delegation message plus `CLAUDE.md` (R-D, source S17). Its question: is this artifact correct and self-contained on its face?
- **Elephant**: a long-memory, whole-project reviewer. The mechanism available today is the subagent `memory: project` setting, which persists `.claude/agent-memory/<name>/MEMORY.md` across sessions (R-D). Its question: is this artifact consistent with everything already decided, promised or learned?

R-D's rule of thumb, adopted here: goldfish checks answer "correct on its face"; elephant checks answer "consistent with the project". Both should be mechanical wherever a script can decide, and the factory runs lints before any model review (DREV-R1).

## Why

R-B section 6 and failure mode F12 record that agent self-assessment is unreliable and that an author who reviews its own work rubber-stamps it: ask a separate checker, not the author. R-A stage E records the anchoring problem: a reviewer given the author's summary reviews the summary. Omitting the author's reasoning is the cheap way to avoid that; keeping project memory in a second reviewer covers the drift a fresh reader cannot see. The policy statement is [design-review-policy](../../policies/design-review-policy.md) DREV-R2 to R4; the broader rule that review is independent is SSDLC-R7 and AIGOV-R8.

## How it is bound mechanically

| Property | Mechanism | Where |
|---|---|---|
| Read-only reviewers | Agent frontmatter `tools: Read, Grep, Glob`; `agents_lint.py --require-readonly` fails if a reviewer lists an edit or shell tool | `.claude/agents/design-goldfish.md`, `design-elephant.md`, `code-goldfish.md`, `plan-goldfish.md`, `requirements-analyst.md`; AGENT-PERM-R7 |
| Fresh each round | The skill dispatches a new Agent call every round; an elephant keeps only its memory file | `skills/eos-spec/SKILL.md`, `eos-init`, `eos-adr`, `eos-review` |
| Goldfish input | One artifact path and one rubric path; no author summary, no context files (`verdict.py write` refuses `--context` for goldfish) | skill text, `verdict.py` |
| Elephant input | Artifact, rubric, and only these hashed context classes: `PRD.md`, `docs/eos/adr/ADR-*.md` with `Status: Accepted`, `docs/eos/glossary.md`. Verdicts, `build-log.md` and agent memory are refused as inputs (exit 2) | `verdict.py write --context` |
| Reply format | One JSON object first (`verdict` APPROVED, REVISE or REJECTED; findings with id, severity, check id, evidence, status), optional prose after | agent files; [`schemas/verdict.schema.json`](../../schemas/verdict.schema.json) |
| Who writes the verdict | The skill pipes the reply to `verdict.py write`. The reviewer cannot write files, and the command has no author, reviewer or hash arguments; it computes `artifact_sha256`, `rubric_sha256`, `reply_sha256`, input hashes and the round itself | `scripts/gate/verdict.py` |
| Identity | `verdict.py write` looks for a hash-chained `subagent_stop` audit event whose `reply_sha256` equals the stdin hash. Found: `reviewer_agent`, `reviewer_id` and `author` come from the event and `attestation` is `audit`. Not found: values come from `EOS_REVIEWER_AGENT`, `EOS_REVIEWER_ID`, `EOS_SESSION_ID` and `attestation` is `self-asserted` | `scripts/hooks/subagent_stop.py`, `verdict.py` |
| Right agent for the role | `role_agents` in `stages.yaml` maps role to agent types; a mismatch is `WRONG_AGENT` | `scripts/factory/stages.yaml` |
| Staleness | `verdict.py check` recomputes the artifact hash and every input hash; any difference is `STALE` | `verdict.py check` |
| Self-review | `reviewer_id` equal to `author` is `SELF_REVIEW` | `verdict.py check` |
| Round cap | Three non-APPROVED rounds for a role: `check` exits 10 `ROUNDS_EXCEEDED`, and `spec-review-loop.sh` opens an escalation (DREV-R6) | `verdict.py`, `spec-review-loop.sh` |
| Attestation floor | `--min-attestation audit` is required by the strict profile; `UNATTESTED` blocks otherwise-valid self-asserted verdicts | `design-gate.sh`, `verdict.py` |
| Tamper evidence | Audit events carry `prev_hash`; `audit_event.py --verify` finds a deleted or altered line; `CHAIN_BROKEN` when a verdict's `audit_ref` no longer verifies | `scripts/hooks/audit_event.py` |
| Human readable view | `verdict.py render` prints the newest rounds; the `eos-spec` skill redirects it to `docs/eos/goldfish-review.md`, which is generated and not a source | `verdict.py render` |

## What each catches

From the agent files and [R-D](../research/R-D-delivery-ops.md) per-stage lists. These are the checks the personas are instructed to make; whether a live reviewer makes them well is not verified ([LIMITATIONS.md](LIMITATIONS.md)).

| Stage | Goldfish (artifact only) | Elephant (project context) |
|---|---|---|
| 1 requirements | Untestable acceptance criteria, undefined terms, hidden assumptions (`requirements-analyst`) | Not scheduled by the stage table |
| 3 design | Problem statement, real alternatives, rationale follows drivers, honest consequences, diagram labels, failure modes, jargon, name consistency (`design-goldfish` default checks G-PROBLEM to G-CONSISTENCY) | Contradiction with an Accepted ADR, rebuilt existing components, boundary violations, data model against migrations, cumulative complexity, security continuity (`design-elephant` default checks E-ADR to E-SECURITY) |
| 4 adr | Options, drivers, consequences of one ADR | Consistency with earlier ADRs, when stage 3 ran it |
| 7 gate (retro-time question) | Does a diff of workflows or gate scripts reduce what is enforced (R-D stage 7) | Has any required check been removed, renamed or made non-blocking since the last release (R-D stage 7) |
| 8 review | The review findings document (or a diff summary) against a rubric, with no author reasoning (`code-goldfish`); the stage page says goldfish sees the diff only | Drift from the design and prior ADRs |
| 9 validate | Plan output without author context (`plan-goldfish`) | Contradiction with earlier ADRs or compliance decisions (R-D stage 9) |
| 11, 12 | Postmortem blame and missing causes (proposal); metrics recomputed from audit events (R-D) | Repeat root causes, loop-cap trends, repeated `--reset` use (R-D) |

Two further roles use the same machinery: `threat` (`threat-modeler`, rubric `policies/secure-sdlc-policy.md`, context `design.md`) and `sre` (`sre-reviewer`).

## Limits

These are stated in [INTERFACES.md](INTERFACES.md) section 5, [GAP_REGISTER.md](GAP_REGISTER.md) section 1.1, the `README.md` Limitations and [R-B](../research/R-B-build-test.md) section 10.

- **Same model family.** Reviewers and the author are Claude models. A shared blind spot can pass all of them (README Limitations; R-B). The reviewer count is not an independence guarantee. Deterministic gates are primary; human sign-off stays on ADR accept, permission changes and ship.
- **Isolation by omission, not sandboxing.** A goldfish is "fresh" because its prompt is small and contains no history. It has `Read, Grep, Glob`, so it can open any file in the repository. The verdict records what it was handed, not what it read, and that cannot be checked offline. If it reads `design-elephant` notes or earlier verdicts, nothing in the file records it.
- **Elephant memory is unversioned.** `.claude/agent-memory/` is not part of the hashed inputs: its hash is recorded in the verdict as `memory_sha256` but never checked. An elephant verdict is therefore not reproducible. Stale or poisoned memory can steer later reviews; the agent text says memory is context, not authority.
- **Whether `memory: project` adds write tools is not documented in the research.** The register records this as needing live verification; if it does, `agents_lint.py` must whitelist only memory paths.
- **Tamper-evident, not tamper-proof.** A session that controls its own audit directory and environment can fabricate a `self-asserted` verdict and, with effort, a chained one. Mitigations: the git history of `docs/eos/verdicts/` and the audit log make rewriting visible in the PR diff; `UNATTESTED` blocks at high risk; human approval of the ship, covered by CODEOWNERS, is the root of trust. The audit chain does not detect removal of the last line (`hooks/README.md`).
- **SubagentStop payload fields are unverified against a live Claude Code run.** Attestation as `audit` depends on them. Tests only exercise `self-asserted` verdicts.
- **Rounds are capped, not converged.** Three rounds stop the loop and open an escalation; they do not guarantee the final artifact is good, only that a human looks.
- **Quality not measured.** No eval has measured whether the personas find planted defects. The case is authored under the evals README plan; see LIMITATIONS.md.
