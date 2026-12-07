---
name: eos-review
description: Run the review council on a change. Use when the user says "review this", "code review", "is this ready to merge", "security review", "review council", "audit the diff", "adversarial review", or after the QA gate passes. Stage 8. Separate reviewers per concern run in parallel, an adversarial verifier confirms findings, and a findings table with a ship verdict is written.
argument-hint: "[base branch or diff range]"
allowed-tools: Read Write Glob Grep Bash(git diff*) Bash(git log*) Bash(git status*) Agent
---

# EOS review: stage 8, review council

Reviewers are never the session or agent that wrote the code. The orchestrating session only dispatches and records.

## Artifacts you must write

| File | Content |
|---|---|
| `docs/eos/review-findings.md` | findings table, verdict, residual-risk statement |

## Procedure

1. Precondition: `docs/eos/gate-report.json` has `"overall": "passed"`. If missing or failing, stop and send to `/engineering-os:eos-build-loop`. Tool output is stage 7's job; the council reads it and does not re-scan.
1a. Count the round: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/loops/round-counter.sh" review` (exit 10 = three council rounds already ran on this change: stop and escalate to the user with the open findings; `--reset` for a new change).
2. Scope: `git diff <base>...HEAD --stat` to identify changed domains (language, UI, infra, data, auth).
3. Dispatch in ONE message, in parallel, read-only subagents. Each reads its persona file from `${CLAUDE_PLUGIN_ROOT}/.claude/agents/` plus the diff, gate report, design and ADRs:
   - `code-reviewer`: correctness, naming, duplication, ADR compliance
   - `security-engineer`: authz, input handling, secrets, injection, trust boundaries
   - `qa-engineer`: edge cases, abuse cases, test strength
   - add `frontend-engineer`, `data-engineer`, `devops-engineer`, `cloud-engineer` or `ai-ml-engineer` when the diff touches that domain
   - for `risk: regulated`, add a domain reviewer for the named regime
   If the user has language-specific reviewer skills installed (for example `ecc:*`), they may be added; never require them.
4. Each reviewer returns findings as: `ID | severity | file:line | issue | evidence | suggested fix`.
5. Adversarial verification: send every finding rated CRITICAL or HIGH to a FRESH subagent with no knowledge of who raised it, told to try to disprove it. It returns `CONFIRMED` or `PLAUSIBLE` with reasoning.
6. Dispatch `quality-gatekeeper` last: checks lifecycle evidence exists (PRD, approved goldfish, Accepted ADR, tasks, passing gate) as files, not claims.
7. Write `docs/eos/review-findings.md`:
   - Table of all findings: `ID | severity | status (CONFIRMED/PLAUSIBLE/DISMISSED) | file:line | issue | owner`.
   - Verdict: `SHIP`, `SHIP-WITH-CONDITIONS` (list conditions), or `DO-NOT-SHIP`.
   - Residual risk: what was NOT checked (no load test, no manual accessibility audit, all reviewers share one model family, etc.). This section is mandatory.

## Severity rules

| Severity | Meaning | Effect |
|---|---|---|
| CRITICAL | exploitable security flaw, data loss, broken core requirement | CONFIRMED means mandatory fix, `DO-NOT-SHIP` |
| HIGH | wrong behavior in a main path, auth gap, ADR violation | CONFIRMED means mandatory fix |
| MEDIUM | edge-case bug, weak test, maintainability risk | fix or accept with a written reason |
| LOW | style, naming | optional |

PLAUSIBLE findings are never dropped: they stay in the table. `quality-gatekeeper` or the user decides whether one blocks.

## Stop conditions and loop-backs

- CONFIRMED CRITICAL or HIGH: verdict `DO-NOT-SHIP`; return to `/engineering-os:eos-build-loop` with the table. The reviewer does not fix it in the same pass.
- ADR violation: supersede the ADR via `/engineering-os:eos-adr`, or make the code conform.
- A review finds the plan itself wrong: back to `/engineering-os:eos-spec`.
- No human sign-off is replaced by this council on consequential or irreversible changes. Say so in the report.

## Agents and policies

- Dispatch (plugin agents, as `engineering-os:<name>`): code-reviewer, security-engineer, performance-engineer (when perf matters), then adversarial-verifier on every CONFIRMED finding; quality-gatekeeper for the verdict. Only this main session dispatches; agents never spawn agents.
- Policies that apply, in `${CLAUDE_PLUGIN_ROOT}/policies/`: `delivery-loops` (review rounds cap 3), `security-policy`, `ai-code-tagging`.
