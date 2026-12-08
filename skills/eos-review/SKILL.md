---
name: eos-review
description: Run the review council on a change. Use when the user says "review this", "code review", "is this ready to merge", "security review", "review council", "audit the diff", "adversarial review", or after the QA gate passes. Stage 8. Separate reviewers per concern run in parallel, an adversarial verifier confirms findings, a goldfish and an elephant review the result, and a findings file with a ship verdict is written.
argument-hint: "[base branch or diff range]"
allowed-tools: Read Write Glob Grep Bash(git diff*) Bash(git log*) Bash(git status*) Bash(python3 *) Bash(bash *) Agent
---

# EOS review: stage 8, review council

Reviewers are never the session or agent that wrote the code. The orchestrating session only dispatches and records.

## Artifacts you must write

| File | Content |
|---|---|
| `docs/eos/review-findings.json` | findings (`schemas/review-findings.schema.json`): artifact, base, findings (id, persona, severity, file, line, description, status, plus `verifier` on critical and high), `files_reviewed`, `residual_risk` |
| `docs/eos/review-findings.md` | table, verdict, residual-risk statement (human view of the JSON) |
| `docs/eos/verdicts/review-findings.json.goldfish.<n>.json` and `.elephant.<n>.json` | written by `verdict.py`, not by hand |

## Procedure

1. Precondition: `docs/eos/gate-report.json` has `"overall": "passed"`. If missing or failing, stop and send to `/engineering-os:eos-build-loop`. The council reads tool output and does not re-scan. Note surviving mutants listed in the gate output; they are inputs to the reviewers (below).
2. Scope: `git diff <base>...HEAD --stat` to identify changed domains (language, UI, infra, data, auth).
3. Dispatch in ONE message, in parallel, read-only subagents, each given its persona file from `${CLAUDE_PLUGIN_ROOT}/.claude/agents/`, the diff, gate report, design and ADRs:
   - `code-reviewer`: correctness, naming, duplication, ADR compliance
   - `security-engineer`: authz, input handling, secrets, injection, trust boundaries
   - `qa-engineer`: edge cases, abuse cases, test strength, and each surviving mutant (ask for a test that would kill it or a reason it is equivalent)
   - add `frontend-engineer`, `data-engineer`, `devops-engineer`, `cloud-engineer` or `ai-ml-engineer` when the diff touches that domain
   - for `risk: regulated`, add a domain reviewer for the named regime
4. Each reviewer returns findings as `ID | severity | file:line | issue | evidence | suggested fix`. Merge them into `docs/eos/review-findings.json`.
5. Adversarial verification: send every finding rated critical or high to a FRESH `adversarial-verifier` with no knowledge of who raised it, told to try to disprove it. It returns `CONFIRMED` or `PLAUSIBLE`; record its reasoning in the finding's `verifier` field.
6. Lint the findings against the diff: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/validate/findings_lint.py" --findings docs/eos/review-findings.json --base <base>`. It fails on a `file:line` not in the diff, a critical or high finding with no verifier, a changed file that no finding or `files_reviewed` entry mentions (coverage), a critical or high finding still `open`, and a missing `residual_risk`. Exit 1: fix the file and rerun; do not edit the diff to match.
7. Goldfish and elephant, each a separate dispatch bound to the findings artifact:
   - Goldfish: dispatch `code-goldfish` (fresh, read-only) with `${CLAUDE_PLUGIN_ROOT}/templates/governance/goldfish-code-rubric.md`, the diff range, `features.json`, the design and the ADRs. It gets no history of who wrote or reviewed what.
   - Elephant: dispatch `design-elephant` (project memory, `memory: project`) with the same rubric path, so it can apply what earlier reviews of this project taught it.
   - Bind each reply: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/gate/verdict.py" write --artifact docs/eos/review-findings.json --role goldfish --rubric "${CLAUDE_PLUGIN_ROOT}/templates/governance/goldfish-code-rubric.md"` with the reply on stdin (and `--role elephant` for the other). The tool refuses a wrong agent or an unparsable reply; do not write verdict files by hand.
   - Check: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/gate/verdict.py" check --artifact docs/eos/review-findings.json --require goldfish,elephant --max-rounds 3`. Exit 0 required. A STALE result means the findings changed after review: re-review, do not edit the verdict.
8. Dispatch `quality-gatekeeper` last: checks lifecycle evidence exists (PRD, approved goldfish, Accepted ADR, `features.json`, passing gate) as files, not claims.
9. Write `docs/eos/review-findings.md`: the table (`ID | severity | status | file:line | issue | owner`), the verdict `SHIP`, `SHIP-WITH-CONDITIONS` (list them) or `DO-NOT-SHIP`, and residual risk (what was NOT checked: no load test, no manual accessibility audit, reviewers share one model family, and so on). The residual-risk section is mandatory.

## Severity rules

| Severity | Meaning | Effect |
|---|---|---|
| critical | exploitable security flaw, data loss, broken core requirement | CONFIRMED means mandatory fix, `DO-NOT-SHIP` |
| high | wrong behavior in a main path, auth gap, ADR violation | CONFIRMED means mandatory fix |
| medium | edge-case bug, weak test, maintainability risk | fix or accept with a written reason |
| low | style, naming | optional |

PLAUSIBLE findings are never dropped; `quality-gatekeeper` or the user decides whether one blocks.

## Loop-backs and caps

- CONFIRMED critical or high: `DO-NOT-SHIP`; return to `/engineering-os:eos-build-loop` with the findings. The reviewer does not fix it in the same pass. A fix is followed by a new review round with a NEW goldfish.
- Review rounds are capped at 3 (`review_max_rounds` in `policies/factory-thresholds.yaml`, a proposal). Record each with `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/factory/run.py" caps --add-round`. On `verdict.py check` exit 10 (ROUNDS_EXCEEDED) or the cap, do not start another round: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/factory/escalate.py" --stage 8 --reason review_rounds --detail "<open findings>"`, then stop.
- ADR violation: supersede the ADR via `/engineering-os:eos-adr`, or make the code conform.
- The plan itself is wrong: back to `/engineering-os:eos-spec`.
- A council never replaces human sign-off on consequential or irreversible changes. Say so in the report.

## Agents and policies

- Dispatch (plugin agents, as `engineering-os:<name>`): code-reviewer, security-engineer, qa-engineer, performance-engineer (when performance matters), adversarial-verifier on every critical or high finding, code-goldfish and design-elephant for the bound verdicts, quality-gatekeeper last. Only this main session dispatches.
- Policies that apply, in `${CLAUDE_PLUGIN_ROOT}/policies/`: `delivery-loops` (3 review rounds), `security-policy`, `secure-sdlc-policy`, `ai-code-tagging`.
