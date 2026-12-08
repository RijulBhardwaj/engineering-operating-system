# Factory stages (12-stage pipeline)

One section per stage in [`scripts/factory/stages.yaml`](../../scripts/factory/stages.yaml), the table that `scripts/factory/run.py` enforces. The runner checks exit commands and records state in `docs/eos/run-state.json`; the orchestrating session invokes the skills and agents named under "Runs". Where this page and `stages.yaml` differ, `stages.yaml` wins. Index and stage map: [../README.md](../README.md). Contract and as-built flags: [../../docs/factory/INTERFACES.md](../../docs/factory/INTERFACES.md).

Placeholders in commands: `{root}` project root, `{docs}` `docs/eos`, `{profile}` project profile, `{commit}` commit under review (approval checks use the literal `--commit approved`: the commit in the newest approval record, valid while HEAD or an ancestor and only approval-flow files or documents changed), `{today}` date, `{base}` base ref, `{n}` ADR number. Script paths are relative to `scripts/`. Exit 0 passes, 1 means findings, 2 usage, 3 skipped; skipped is never a pass.

## Rules common to every stage

- **Advance rule.** `run.py advance` marks a stage passed only when its exit entries all pass, caps are not breached and no escalation is open.
- **Caps.** Defaults come from [`policies/factory-thresholds.yaml`](../../policies/factory-thresholds.yaml): `review_max_rounds` 3, `loop_max_iterations` 5, `max_seconds` 3600, `max_cost_usd` 5. All values are proposals. Policy: [`policies/budget-and-cost-policy.md`](../../policies/budget-and-cost-policy.md) (BUDGET-R1, BUDGET-R2).
- **Escalation.** A breached cap or repeated failure runs `escalate.py --stage N --reason R --detail T`; reasons are loop_cap, repeat_failure, no_progress, wall_clock, cost, oscillation, review_rounds, manual. An open escalation blocks `advance` and the ship check until a human runs `escalate.py resolve --id ESC-n`.
- **Fix lane.** Stages 1 to 4 are skipped; stage 4 stays when `features.json` has a task with `needs_adr: true`. Stages 9, 11 and 12 are optional and recorded `skipped_by_lane` with a reason.
- **Reviewer roles.** Goldfish reviewers (requirements-analyst, design-goldfish, code-goldfish, plan-goldfish) see one artifact and no author reasoning. The elephant (design-elephant) sees project context: PRD, ADRs, prior reviews. Verdicts are written by `gate/verdict.py write` and bound to the artifact hash. Run both where a stage lists both; the allocation is judgement from [R-A](../../docs/research/R-A-discovery-design.md) stage E.
- **Evidence as files.** Fabricated "tests pass" claims are a named failure mode ([R-C](../../docs/research/R-C-security-governance.md) section 5); every exit is a script exit code or a file, not a statement.

## Stage 1: requirements

- **Purpose.** Turn the idea into a testable PRD with traceable requirement IDs and acceptance criteria.
- **Runs.** Skill `eos-init`, agent `requirements-analyst` (goldfish).
- **Entry.** Run initialised (`run.py init`).
- **Exit.**
  ```
  validate/prd_lint.py --root {root} --docs {docs}
  gate/verdict.py check --artifact {docs}/PRD.md --require goldfish
  ```
- **Artifacts.** `docs/eos/PRD.md`, `project.yaml`, goldfish verdict on the PRD.
- **Loop edges.** Goldfish REVISE returns to PRD edit; cap `review_max_rounds` 3, a fresh reviewer each round.
- **Escalation.** reason `review_rounds` on the third non-approval.
- **Human approval.** Product owner accepts scope in the PRD; no machine approval substitutes.
- **Review points.** Goldfish only: untestable acceptance criteria, undefined terms, hidden assumptions.
- **Failure modes.** Vague NFRs and orphan requirements ([R-A](../../docs/research/R-A-discovery-design.md) stages A and B); reviewer anchored by the author's summary; stale approval after PRD edits (hash-bound verdict catches it).

## Stage 2: design

- **Purpose.** Produce the design, threat model and NFR/SLO set that the PRD requires.
- **Runs.** Skill `eos-spec`.
- **Entry.** Stage 1 passed.
- **Exit.**
  ```
  gate/design-gate.sh --profile {profile} --no-verdict --root {root} --docs {docs}
  ```
  Lint-only: design, threat model, NFR and trace lints. A missing lint script fails, not passes.
- **Artifacts.** `design.md`, threat model, `slo.md`, test plan, trace links to PRD IDs.
- **Loop edges.** Lint failure returns to design edit; no cap at this stage beyond the run caps.
- **Escalation.** `wall_clock` or `cost` caps only.
- **Human approval.** None here; design sign-off happens after review (stage 3).
- **Review points.** None; mechanical only, so the later reviewers see lint-clean input.
- **Failure modes.** Orphan requirements, missing STRIDE line, vague NFRs, `TBD` left in the design ([R-A](../../docs/research/R-A-discovery-design.md) stages C to E).

## Stage 3: design review

- **Purpose.** Independent review of the design before any code, the cheapest place to catch defects.
- **Runs.** Script `loops/spec-review-loop.sh`, agents `design-goldfish` and `design-elephant`.
- **Entry.** Stage 2 passed.
- **Exit.**
  ```
  gate/design-gate.sh --profile {profile} --root {root} --docs {docs}
  ```
  Adds the hash-bound verdict check; `design-gate.sh` exits 10 when verdict rounds are exceeded.
- **Artifacts.** Goldfish and elephant verdicts (`verdict.py`), `docs/eos/.spec-loop.state`.
- **Loop edges.** REVISE returns to stage 2 edit then re-review; cap 3 rounds (`review_max_rounds`), new goldfish each round.
- **Escalation.** `review_rounds` on the third REVISE.
- **Human approval.** Design sign-off line by a human after approval verdicts; elevated and regulated profiles require threat-model review ([`policies/design-review-policy.md`](../../policies/design-review-policy.md)).
- **Review points.** Goldfish for self-containedness; elephant for contradictions with prior ADRs, duplicated components and scope creep.
- **Failure modes.** Rubber-stamp self-review, style-only findings, cosmetic-rewording loops, approval of an earlier version after edits ([R-A](../../docs/research/R-A-discovery-design.md) stage E).

## Stage 4: adr

- **Purpose.** Record each significant decision with real alternatives, and obtain human acceptance.
- **Runs.** Skill `eos-adr`, agent `design-goldfish`, human approval `adr accept (adr:<n>)`.
- **Entry.** Stage 3 passed.
- **Exit.**
  ```
  validate/adr_lint.py --root {root} --docs {docs}
  for_each_adr: gate/approvals-check.py --root {root} --scope adr:{n} --commit approved
  ```
  The second entry runs once per accepted ADR and fails if none is accepted.
- **Artifacts.** `docs/eos/adr/*.md`, approval records bound to a commit.
- **Loop edges.** Goldfish REVISE returns to ADR edit; cap 3 rounds.
- **Escalation.** `review_rounds`.
- **Human approval.** Yes: `approve.py write --scope adr:<n>` by a human; the approval must match the commit prefix.
- **Review points.** Goldfish on each ADR (options, drivers, consequences). Elephant checks consistency with earlier ADRs when stage 3 ran it.
- **Failure modes.** Single-option ADRs, self-approval by the author, ADR missing a compliance line for regulated risk ([R-A](../../docs/research/R-A-discovery-design.md) stage C; [R-C](../../docs/research/R-C-security-governance.md) section 5).

## Stage 5: tasks

- **Purpose.** Decompose the design into small, traceable, testable tasks in `features.json`.
- **Runs.** Skill `eos-build-loop` (planning mode).
- **Entry.** Stage 4 passed.
- **Exit.**
  ```
  validate/tasks_lint.py --root {root} --docs {docs}
  validate/trace.py --root {root} --docs {docs} --tasks {docs}/features.json
  ```
- **Artifacts.** `docs/eos/features.json` (task list with acceptance tests and requirement links).
- **Loop edges.** Lint or trace failure returns to task edit.
- **Escalation.** `no_progress` or cost caps.
- **Human approval.** None required; the frozen task list is compared at build time (`tasks_lint.py --frozen-from`).
- **Review points.** Optional plan-goldfish pass on the task list when the profile asks for it.
- **Failure modes.** Scope creep and tasks too large for one session; tightly coupled tasks split across parallel writers ([R-B](../../docs/research/R-B-build-test.md) F4, F7, section 2).

## Stage 6: build

- **Purpose.** Implement one task at a time with tests, inside capped loops.
- **Runs.** Skill `eos-build-loop`, script `loops/build-fix-loop.sh`.
- **Entry.** Stage 5 passed.
- **Exit.**
  ```
  gate/guard-tests.sh --base {base} --features {docs}/features.json
  gate/run.sh {root} --quick
  ```
  `{base}` is origin/HEAD, else HEAD~1; unresolvable base fails closed (exit 3).
- **Artifacts.** Source and tests, `build-fix-loop` state file, audit events.
- **Loop edges.** Gate failure returns to fix, then re-run; cap `loop_max_iterations` 5. Loop exits 11 to 15 cover same fingerprint, no tree change, wall clock, cost and oscillation.
- **Escalation.** `loop_cap`, `repeat_failure`, `no_progress`, `wall_clock`, `cost`, `oscillation`. `--reset` to escape a cap is a violation to audit, not a fix ([R-D](../../docs/research/R-D-delivery-ops.md), loop termination).
- **Human approval.** None; humans act only on escalation.
- **Review points.** None in-loop; the author does not judge its own work (stage 8).
- **Failure modes.** Reward hacking and test edits (F1, F2), declaring victory early (F3), hallucinated dependencies (F5), correction spirals (F8), weak tests passing (F6) ([R-B](../../docs/research/R-B-build-test.md) section 1). `guard-tests.sh` detects removed tests or assertions.

## Stage 7: qa gate

- **Purpose.** Run the full mechanical gate on the exact commit and record a report.
- **Runs.** Script `gate/run.sh`.
- **Entry.** Stage 6 passed.
- **Exit.**
  ```
  gate/run.sh {root} --report {docs}/gate-report.json
  json_prefix: gate-report.json key overall prefix pass
  ```
  The overall field must start with `pass`; a skipped required layer is not a pass.
- **Artifacts.** `docs/eos/gate-report.json` (adds `base_ref`, `config_hash`, `required_layers`, `profile`, `layer` per step).
- **Loop edges.** Gate failure returns to stage 6 fix; the same caps apply.
- **Escalation.** `loop_cap`, `repeat_failure`.
- **Human approval.** None.
- **Review points.** Elephant question at retro time: has any required check been removed or made non-blocking since the last release ([R-D](../../docs/research/R-D-delivery-ops.md) stage 7).
- **Failure modes.** Weakening tests or gate scripts to go green, stale report passed as fresh, skipped tool treated as pass ([R-D](../../docs/research/R-D-delivery-ops.md) stage 7; [R-C](../../docs/research/R-C-security-governance.md) section 5).

## Stage 8: review

- **Purpose.** Independent code review of the diff against the PRD, design and security expectations.
- **Runs.** Skill `eos-review`, agents `code-goldfish` and `design-elephant`.
- **Entry.** Stage 7 passed.
- **Exit.**
  ```
  validate/findings_lint.py --root {root} --docs {docs} --findings {docs}/review-findings.md
  gate/verdict.py check --artifact {docs}/review-findings.md --require goldfish
  ```
- **Artifacts.** `docs/eos/review-findings.md` with severity and finding IDs, verdicts.
- **Loop edges.** Blocking findings return to stage 6 fix then stage 7 and a fresh review; cap 3 rounds.
- **Escalation.** `review_rounds`.
- **Human approval.** Humans resolve disputed findings; a finding cannot be closed by its author alone.
- **Review points.** Goldfish on the diff only; elephant on drift from the design and prior ADRs.
- **Failure modes.** Self-approval and rubber-stamping, style-only reviews, anchoring on the author's summary ([R-B](../../docs/research/R-B-build-test.md) section 6, F12; [R-C](../../docs/research/R-C-security-governance.md) section 5).

## Stage 9: validate

- **Purpose.** Check the delivered change against the original requirements and run waiver checks. Optional in the fix lane.
- **Runs.** Skill `eos-validate`, agent `plan-goldfish`.
- **Entry.** Stage 8 passed.
- **Exit.**
  ```
  exists: validation.md
  gate/waiver-check.py --root {root} --today {today}
  ```
- **Artifacts.** `docs/eos/validation.md`; waivers under the exceptions policy.
- **Loop edges.** Gaps return to stage 6 or stage 1 depending on whether the requirement or the code was wrong.
- **Escalation.** `manual`; waiver expiry beyond `waiver_max_days` 90 fails the check.
- **Human approval.** Waivers need a named human approver ([`policies/exceptions-and-waivers-policy.md`](../../policies/exceptions-and-waivers-policy.md)).
- **Review points.** Plan-goldfish compares validation to the PRD without author context.
- **Failure modes.** Validating against the implementation instead of the requirement; expired or open-ended waivers ([R-C](../../docs/research/R-C-security-governance.md) section 5).

## Stage 10: ship

- **Purpose.** Release the exact reviewed commit with rollback ready.
- **Runs.** Skills `eos-ship` and `eos-approve`, human approval of the ship (bound to commit SHA).
- **Entry.** Stage 9 passed.
- **Exit.**
  ```
  release/ship-check.sh --root {root} --commit approved
  ```
  Checks approvals, verdicts, waivers, version bump, flags, migrations and a "Rollback plan" section (command, trigger, owner) in `ship-report.md`.
- **Artifacts.** `docs/eos/ship-report.md`, `docs/eos/flags.json`, changelog entry, approval record.
- **Loop edges.** Ship-check failure returns to the failing stage. The approval is invalid if HEAD moves.
- **Escalation.** Scope `ship` also fails on any open escalation.
- **Human approval.** Yes, mandatory, via `approve.py write --scope ship --commit <HEAD>`; an agent cannot approve its own ship.
- **Review points.** None new; ship-check re-reads the earlier verdicts.
- **Failure modes.** Approval for a different commit, unexpired feature flags, destructive migrations without expand/contract, missing rollback ([R-D](../../docs/research/R-D-delivery-ops.md) stages 10a and 10b, database migrations). Skills [`eos-approve`](../../skills/eos-approve/SKILL.md) and [`eos-incident`](../../skills/eos-incident/SKILL.md) are named in `stages.yaml`.

## Stage 11: monitor

- **Purpose.** Watch the release, and write a postmortem if an incident occurred. Optional in the fix lane.
- **Runs.** Skill `eos-ship` (monitor mode), skill `eos-incident`.
- **Entry.** Stage 10 passed.
- **Exit.** Branch on whether `postmortem.md` exists.
  ```
  validate/postmortem.py --root {root} --file {docs}/postmortem.md
  contains: ship-report.md pattern "no incident"
  ```
  The first applies when `postmortem.md` exists; otherwise the second applies.
- **Artifacts.** `docs/eos/postmortem.md` (Summary, Timeline, Root cause, Impact, Action items; fields Detected, Mitigated, Resolved, Trigger, Author, Reviewer), or a "no incident" line in `ship-report.md`.
- **Loop edges.** An incident triggers rollback per the ship-report plan and opens fix-lane work.
- **Escalation.** `manual`; see [`policies/incident-policy.md`](../../policies/incident-policy.md).
- **Human approval.** Postmortem reviewer must differ from the author.
- **Review points.** Goldfish read of the postmortem for blame and missing causes (proposal). Reviewer agents: [`sre-reviewer`](../../.claude/agents/sre-reviewer.md) for observability and runbooks, [`threat-modeler`](../../.claude/agents/threat-modeler.md) for the threat model (stage 2), [`code-goldfish`](../../.claude/agents/code-goldfish.md) and [`design-elephant`](../../.claude/agents/design-elephant.md) for code and design verdicts. The `threat` and `sre` roles of `verdict.py write` map to the first two.
- **Failure modes.** Missing detection time, action items without owners, alerts that never fire ([R-D](../../docs/research/R-D-delivery-ops.md) stages 11 and 11b).

## Stage 12: retro

- **Purpose.** Record lessons and compute delivery metrics. Optional in the fix lane.
- **Runs.** Script `metrics/dora.py`.
- **Entry.** Stage 11 passed.
- **Exit.**
  ```
  exists: retro.md
  metrics/dora.py --root {root}
  ```
- **Artifacts.** `docs/eos/retro.md`, DORA JSON on stdout (`dora.py` reads Release, Detected and Resolved from postmortems); factory metrics from `metrics/factory.py`.
- **Loop edges.** Retro actions feed the next run's PRD or backlog.
- **Escalation.** None.
- **Human approval.** None.
- **Review points.** Elephant view: cost per merged change, stages whose cost grows without defect yield, repeated `--reset` use ([R-D](../../docs/research/R-D-delivery-ops.md) elephant allocation).
- **Failure modes.** Metrics treated as targets, retros with no owner for actions ([R-D](../../docs/research/R-D-delivery-ops.md) stage 12).
