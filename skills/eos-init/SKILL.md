---
name: eos-init
description: Start a project in the Engineering Operating System. Use when the user says "start a new project", "new feature", "write a PRD", "gather requirements", "scope this idea", "set up EOS for this repo", or hands over a vague idea that needs discovery before any design or code. Runs discovery and an ambiguity pass, writes docs/eos/PRD.md and the project profile, lints the PRD and gets a fresh requirements review.
argument-hint: "[idea or feature description]"
allowed-tools: Read Write Edit Glob Grep Bash(mkdir *) Bash(git *) Bash(python3 *) AskUserQuestion Agent
---

# EOS init: stage 1, requirements

Turn an idea into a PRD plus a project profile. Works in any repo; it needs no personal profile, accounts or global CLAUDE.md. Rules: `${CLAUDE_PLUGIN_ROOT}/policies/requirements-policy.md`.

## Artifacts you must write (in the user's project)

| File | Content |
|---|---|
| `docs/eos/PRD.md` | PRD from `${CLAUDE_PLUGIN_ROOT}/templates/PRD/prd-template.md`, every section filled, no placeholder left |
| `docs/eos/project.yaml` | project entry with the profile fields (below) |
| `docs/eos/verdicts/PRD.goldfish.<round>.json` | review verdict, written only by `verdict.py` |

## Procedure

1. Run `mkdir -p docs/eos`. If `docs/eos/PRD.md` exists, read it and ask whether to extend or replace. Never overwrite silently.
2. Triviality check: a typo, one-line fix or mechanical rename needs no PRD. Say so and stop. Project size never exempts anything else.
3. Read the repo first (README, manifests, existing docs, `docs/eos/`) so you do not ask what the code already answers.
4. Discovery questions, one batch of at most 6 via AskUserQuestion: the problem and who has it, target users, goals and explicit non-goals, hard constraints (stack, deadline, budget), non-functional needs, how success is measured.
5. Ambiguity pass (mandatory, before writing). Scan the answers and the idea for each item below and turn every hit into one specific question. A specific question names the requirement, quotes the ambiguous words, and offers 2 to 4 concrete options with your suggested default. Never ask "can you clarify?".
   - Vague words with no number ("fast", "scalable", "secure", "easy", "real-time"): ask for the number, unit and percentile (for example "p95 under 300 ms for 1,000 users?").
   - A user group, role or system named without saying what it does: ask who it is and what it needs.
   - Two requirements or constraints that can conflict: quote both and ask which wins.
   - No stated non-goal, success number, or deadline: propose one and ask to confirm.
   - Data the system stores or sends (personal data, payments, credentials): ask what it is, where it comes from and how long it is kept.
   - A UI: ask whether accessibility or a device class is required.
   Ask at most two follow-up batches. Whatever stays unanswered goes into the PRD, never into a guess: either an Assumptions row (owner, status `unconfirmed`) or an Open questions row (owner, Blocking `yes` or `no`). A blocking open question stops the pipeline.
6. Profile, agreed with the user. These fields scale depth, they never remove a stage:
   - `size`: small | medium | large
   - `risk_tier`: low | med | high (high adds strict review: audit-attested verdicts; use it for regulated domains, payments, auth or personal data)
   - `ui`: none | basic | rich (anything but none requires an accessibility or usability NFR)
   - `team`: solo-agent | multi-agent
7. Write `docs/eos/PRD.md` from the template: functional requirements as `REQ-1`, `REQ-2`, ... one EARS sentence each with a priority; an NFR table row per relevant ISO/IEC 25010 characteristic with a number, unit, measurement method and a verification (percentile for latency, never an average); non-goals; numeric success metrics; Assumptions and Open questions tables; a Glossary. Later stages trace to these ids.
8. Write `docs/eos/project.yaml`:
   ```yaml
   project_id: <kebab-case>
   name: "<name>"
   status: planned
   technology_stack: []
   size: small
   risk_tier: low
   ui: none
   team: solo-agent
   enforce_gate: true   # Stop hook blocks finishing on a missing, failing or stale QA gate; false = warn only
   ```
9. Lint: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/validate/prd_lint.py --root . --prd docs/eos/PRD.md`. Fix every error and re-run until exit 0. Also run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/validate/nfr_lint.py --root . --file docs/eos/PRD.md` and fix its errors. Do not start a model review of a PRD that fails a lint.
10. Fresh review: dispatch the `prd-goldfish` agent (read-only) with only the path `docs/eos/PRD.md`. Pass nothing from this conversation. Pipe its reply, unedited, to the verdict writer:
    ```
    python3 ${CLAUDE_PLUGIN_ROOT}/scripts/gate/verdict.py write --artifact docs/eos/PRD.md --role goldfish --rubric ${CLAUDE_PLUGIN_ROOT}/policies/requirements-policy.md <<'REPLY'
    <the reply, verbatim>
    REPLY
    ```
    Then `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/gate/verdict.py check --artifact docs/eos/PRD.md --require goldfish`. On `REVISE` or `REJECTED`, fix the findings, re-run step 9, and dispatch a new `prd-goldfish`. After 3 non-approved rounds `verdict.py check` exits 10: stop and tell the user; do not reword and resubmit.
11. Show the user the PRD summary and ask for explicit approval or edits. Requirements are not final on silence. If the user edits the PRD, repeat steps 9 and 10 (the verdict is bound to the file hash).
12. Next step: `/engineering-os:eos-spec`. Its first stage gate is `bash ${CLAUDE_PLUGIN_ROOT}/scripts/gate/design-gate.sh --no-verdict --root . --docs docs/eos`, which re-runs `prd_lint.py` together with the design checks.

## Stop conditions

- The user cannot state a problem or a success measure: stop after writing the open questions; do not fabricate a PRD.
- Requirements conflict with each other or with a stated constraint: list the conflict, stop, ask.
- A blocking open question remains: stop.
- Do not start design or code in this skill.

## Notes

- Optional owner-specific registry (`projects/project-registry.yaml` in the EOS repo itself) is not required. Use it only if the project lives in that repo.
- Optional audit trail: if `${CLAUDE_PLUGIN_ROOT}/scripts/hooks/audit-event.sh` exists, run it with `--help` and record a `stage_complete` event. Skip silently if absent.

## Agents and policies

- Dispatch (plugin agents, as `engineering-os:<name>`): requirements-analyst (discovery and EARS requirements, writes the PRD draft), prd-goldfish (cold PRD review), codebase-explorer (read the repo before asking). Only this main session dispatches; agents never spawn agents.
- Policies that apply, in `${CLAUDE_PLUGIN_ROOT}/policies/`: `requirements-policy`, `definition-of-done`, `data-handling-policy`.
