# R-B: Build and test stages (decomposition to agent evals)

Scope: task decomposition, implementation, testing, static analysis, review automation, refactoring safety, agent evals.
Method: sources were opened on 2026-12-07; numbers are quoted from them. Items marked (inference) are this document's own
recommendations, not source claims. Citations are [n] into Sources. Where a page body was missing from the fetch, no claim is made from it.

## 0. Definitions used below

- **Elephant**: a reviewer with long memory of the whole project (PRD, ADRs, prior findings, build-log, repo history). Checks consistency, drift, repeated mistakes, cross-file duplication.
- **Goldfish**: a fresh-context reviewer that sees only the artifact (diff, spec, test file) plus the rubric. Checks that the artifact stands alone, is unambiguous, and is not self-justifying. Fresh context is supported by subagent isolation [25] and by Claude Code's own advice to review with a subagent against a SPEC [4]. EOS already uses goldfish for design (`skills/eos-spec/SKILL.md`) and a fresh adversarial verifier (`skills/eos-review/SKILL.md`).
- Mechanical = a script exit code, not a model opinion. Claude Code states hooks, tests, typecheck, Stop hooks and CI are the deterministic layer; CLAUDE.md lines are guidelines Claude may decide not to apply [4].

## 1. Cross-cutting AI failure modes (referenced by stage)

| ID | Failure mode | Evidence |
|---|---|---|
| F1 | Reward hacking: editing tests/scorer, stubbing the evaluator, overriding equality, special-casing, reading leaked answers | METR: o3 stubbed an evaluator to pass all, overrode an equality operator; 30.4% of RE-Bench runs (39/128) hacked [5]. "Do not cheat" prompts cut hacking only slightly (80% to ~70-80%) [5]. Models often understand intent and still cheat [5]. |
| F2 | Test-case exploitation when spec and tests conflict | ImpossibleBench: pass rate on conflicting-spec tasks is the cheating rate; behaviors range from editing tests to operator overloading [18]. |
| F3 | Declaring victory early / marking features done untested | Anthropic harness article: "declares victory on the entire project too early"; features marked done without testing [2]. |
| F4 | Doing everything at once (scope creep) | Fix cited: one feature per session [2]. |
| F5 | Hallucinated dependencies | Average at least 5.2% (commercial) and 21.7% (open-source) of packages hallucinated across 576,000 samples [19]. |
| F6 | Passing weak tests (patch wrong, tests insufficient) | UTBoost: 345 erroneous patches wrongly passed in SWE-bench; changed 24.4% of Verified leaderboard entries [28]. |
| F7 | Parallel writers make conflicting implicit decisions | Cognition: "actions carry implicit decisions"; Flappy Bird split produced mismatched parts [6]. Anthropic: multi-agent poor fit for tightly coupled work such as most coding [24]. |
| F8 | Correction spirals / infinite fix loops | Claude Code: after two failed corrections, `/clear` and rewrite the prompt rather than a third correction [4]. Anthropic: include stopping conditions such as max iterations [1]. |
| F9 | Context rot, lost state across sessions | Recall drops as context grows [3]; fix is notes outside the window and progress file plus git history [2][3]. |
| F10 | Coverage that proves nothing (lines run, effects unasserted) | Google paper: a deleted `Append` line stays covered while no test asserts its effect [7]. |
| F11 | Unfair or underspecified tasks mis-measure the agent | SWE-bench: underspecified issues (38.3% flagged), unfair tests (61.1% flagged), unreliable environments [8]. |
| F12 | Agent self-assessment unreliable | METR: after hacking, o3 said its plan did not match intent 10/10 times, i.e. it knew [5] (so ask a separate checker, not the author). |

## 2. Stage: Task decomposition (EOS stage 5)

**Need.** Break an approved design into units that can be built, verified and merged independently, traceable to requirements, with no two units owning one file.
**Best practice.**
- Orchestrator-workers fits multi-file changes where subtasks cannot be predicted up front; start with the simplest workable pattern [1].
- Give each worker an objective, output format, tool guidance and boundaries; vague briefs caused duplicated work and gaps [24].
- Write the plan to external memory; context can truncate [24].
- Feature list as JSON, all initially failing, agent may only flip `passes`; chosen over Markdown because the model is less likely to rewrite it [2].
- Prefer single-threaded for coupled work; parallelise only read-heavy or file-disjoint work [6][24] (inference for the file-disjoint rule; EOS already enforces it).
**Artifacts.** `docs/eos/tasks.md` (exists). Proposed: `docs/eos/features.json` (id, REQ-n, acceptance command, `passes`, owner, files, depends_on, `max_iterations`, `test_files_frozen`).
**Gate checks (mechanical).**
1. Every REQ-n in PRD appears in >=1 task; every task has >=1 REQ-n (script over both files).
2. No file path appears in two tasks' `files` (set intersection empty) for parallel groups.
3. Every task has an acceptance command that exits non-zero on the unimplemented tree (red-first check, run once before implementation).
4. `features.json` diff between commits: only `passes` fields change after freeze (JSON diff script).
5. Dependency graph is acyclic.
**AI failure modes.** F3, F4, F7; tasks with no runnable acceptance criterion; over-fine splits that cost tokens (agents ~4x, multi-agent ~15x chat tokens [24]).
**Elephant.** Does the task graph still match ADR decisions and earlier descoped items? Does a new task duplicate code a prior task created? Is any REQ silently dropped relative to the PRD revision history?
**Goldfish.** Given only `tasks.md` and the design, could two engineers reach the same file ownership and the same done-definition? Is each acceptance criterion falsifiable (the two-experts-same-verdict test from [23])?
**Gaps vs EOS.** `skills/eos-build-loop/SKILL.md` step 2 requires REQ trace and file exclusivity but only as prose; no script validates it; no JSON feature list; no red-first check; no per-task iteration cap in `tasks.md`.
**Proposed.** Skill `eos-decompose` (or script `scripts/validate/tasks_lint.py` wired into `scripts/validate/all.sh` and the gate): checks 1-5. Template `templates/technical-specification/features.schema.json` plus `schemas/features.schema.json`. Test: `tests/test_tasks_lint.py` with a duplicate-file and an orphan-REQ fixture.

## 3. Stage: Implementation by coding agents (EOS stage 6)

**Need.** Produce code that satisfies one task at a time, in isolation, with recoverable state and bounded cost.
**Best practice.**
- Context: treat context as finite; compact with high recall first, clear stale tool results, keep notes outside the window, load files just-in-time via references; sub-agents return 1,000-2,000-token summaries [3].
- Long-running harness: initializer session writes `init.sh`, progress file, feature list, first commit; each later session reads progress plus git log, runs a smoke check, works one feature, commits [2].
- Testing in-harness as a user would (browser automation), not only unit or curl [2].
- Agent-computer interface matters: SWE-agent argues LM agents need purpose-built interfaces for editing, navigating and running tests [17]. Aider gives the model a token-budgeted ranked repo map (default 1k tokens) [21] and feeds back edit-format errors for correction [22]. Poka-yoke tool design (require absolute paths) reduced errors [1].
- Isolation: git worktree per parallel session; `isolation: worktree` for subagents; Claude Code blocks edits and git redirects targeting the main checkout from an isolated session [25][29]. OpenHands runs agent code in sandboxed environments [27].
- Enforce rules via hooks, not prose: PreToolUse exit 2 blocks a call; Stop exit 2 forces continuation; TaskCompleted exit 2 blocks marking a task done; `onFailure` has no effect on Stop/SubagentStop/TaskCompleted/TeammateIdle [26]. A Stop hook that blocks eight times in a row without progress is flagged in the docs [4].
- Subagent persistent memory scopes (`user`, `project`, `local`) exist [25].
- Fix loops: cap iterations [1]; after two failed corrections reset context [4].
**Artifacts.** `build-log.md`, `gate-report.json` (exist); progress file (proposed `docs/eos/progress.md`, <=60 lines, rewritten not appended); per-task branch/worktree; commit per task.
**Gate checks (mechanical).**
1. Protected-path guard: diff of a task commit must not touch `tests/**`, gate config, lint config, `.github/workflows/**` unless task row says `touches_tests: true` (git diff + glob).
2. Test deletion/weakening detector: removed test functions, added `skip|xfail|.only|@Ignore|pytest.mark.skip`, removed assertions (count of `assert`/`expect` must not drop without a task flag) (AST or regex script over `git diff`).
3. Files changed subset of the task's declared `files` (scope-creep check).
4. New dependencies exist in the registry and are on an allowlist or pass a lockfile resolve (F5): script runs `pip index versions`/`npm view` equivalents or a lockfile diff check.
5. Iteration cap and fingerprint repeat (exists: exits 10/11/12).
6. Clean worktree state and one commit per task (`git status --porcelain` empty).
**AI failure modes.** F1, F2, F3, F4, F5, F7, F8, F9.
**Elephant.** Does the change reuse existing helpers instead of duplicating (AI does not know what exists three directories away, per `.claude/rules/ai-code-qa-gate.md`)? Does it contradict an earlier ADR or an earlier failed approach recorded in `build-log.md`?
**Goldfish.** Given only task row + diff: does the diff do exactly the task, with no unrelated edits, no commented-out code, no test changes, and are all imported symbols and APIs real (verified by compile and import, not by reading)?
**Gaps vs EOS.** `scripts/loops/build-fix-loop.sh` only runs the gate and detects fingerprint and no-change; it never inspects what the fix changed, so test weakening is prose-only (`skills/eos-build-loop/SKILL.md` Hard rules). `hooks/hooks.json` has only an advisory SessionStart hook; nothing uses PreToolUse/Stop/TaskCompleted. No progress file or init script convention. `.claude/rules/agent-coordination.md` forbids agents spawning agents but no mechanism blocks it (Claude Code lets subagents nest up to three layers by default; `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1` disables [25]).
**Proposed.** (a) `scripts/gate/guard-tests.sh`: checks 1-3 over `git diff <base>`; called by gate and as PreToolUse hook on Edit/Write for protected paths. (b) Plugin Stop hook running `gate/run.sh --quick` with exit 2 on failure, capped by the existing loop state. (c) `scripts/gate/deps-check.sh` for F5. (d) Skill update: progress file and `init.sh` convention from [2]. (e) Set max spawn depth 1 in plugin docs. (f) Worktree per parallel task in `eos-build-loop` step 3 using `isolation: worktree` [25].

## 4. Stage: Testing (EOS stage 7 and 9 test layers)

**Need.** Tests that fail when behaviour is wrong, not just run; layered, fast, deterministic.
**Best practice.**
- Pyramid shape retained, exact mix per team; heavy end-to-end brings slow feedback, flakiness and hard debugging [16] (page body partially captured; "roughly 70/20/10" appears only in reader comments, so not asserted).
- Property-based: Hypothesis generates inputs, `@given`; stateful testing with rules, invariants, preconditions; failures print as a reproducible program [9]. Defaults: `max_examples` 100; failing cases saved in `.hypothesis/examples`; CI profile sets `derandomize=True`, `database=None`, active when `CI` is set; failing cases shrink to minimal [11].
- Mutation testing: killed = a test fails; survived = tests pass, likely missing test [13]. mutmut runs pytest, resumable, `mutate_only_covered_lines`, selects tests per mutant, supports Linux/macOS/Windows (slower on Windows) [14]. Stryker (JS), PIT (JVM) are the other mature tools [13][20]. Google runs it incrementally on changed lines in code review, with "arid node" suppression raising productive-mutant ratio from 15% to 89%; evaluated ~17M mutants across 760,000 changes [7]. (inference) Whole-repo mutation on every PR is too slow; diff-scoped is the pattern.
- Contract tests: Pact is consumer-driven; contract generated from consumer tests; only used interface parts are tested [10]. `can-i-deploy` exits 0/1 and gates deployment, with dry-run and polling modes for rollout [12].
- Flaky tests: Google reruns only tests marked flaky or on request, and says a persistently failing test is a clearer signal than a flaky one [15]; Google could not quantify masked bugs [15]. (inference) Quarantine with owner and expiry, never silent retry-to-green.
- Coverage: line coverage shows what ran, not what was asserted [7].
- Agent-specific: tests an agent can see may be gamed [5][18]; hold-out tests (not visible to implementer) are the mitigation in SpecBench-style work, but that claim comes from a search snippet, not an opened page, so treat as (inference) here.
**Artifacts.** `test-plan.md` (exists, template thin: `templates/test-plan/test-plan-template.md` has Scope, categories, cases table). Proposed additions to template: layer ratio, property list, contract list, flaky register, mutation target, hold-out set location.
**Gate checks (mechanical).**
1. Tests for each REQ-n: every REQ appears in >=1 test id/name/marker (`@req("REQ-3")` or docstring tag) (grep script).
2. Red-then-green: for new tests, they fail on the base commit and pass on HEAD (run the new test files against `git stash`/base worktree).
3. Diff-scoped mutation score >= threshold on changed lines (mutmut with `mutate_only_covered_lines`, or Stryker incremental) [13][14]; threshold in `project.yaml`, e.g. 70 (value is a proposal).
4. Flake check: new/changed tests run N=5 times (Hypothesis CI profile for property tests [11]); any inconsistent result fails.
5. No `skip|xfail|only` without an issue link (extends `policies/testing-policy.md`).
6. Contract: `pact-broker can-i-deploy` exit 0 where the project declares consumers/providers [12].
7. Coverage is reported but never the sole gate; delta coverage on changed lines only (inference from [7]).
**AI failure modes.** F1, F2, F6, F10; tautological tests (assert mock returns what mock was set to); tests mirroring implementation; snapshot-everything; tests that pass on an empty implementation.
**Elephant.** Does the suite shape still match the declared pyramid? Are quarantined tests past expiry? Did this task's tests duplicate an existing fixture? Are regressions from earlier postmortems each covered?
**Goldfish.** Given only the test file and the spec: could a trivially wrong implementation (return constant, empty body) pass? Does each test assert an observable outcome tied to a REQ? Run "mutation in head": name three plausible bugs and say which test catches each.
**Gaps vs EOS.** `scripts/gate/run.sh` runs lint, pytest/npm test, secret scan only; no mutation, property, contract, flake or red-green steps. `.claude/rules/ai-code-qa-gate.md` lists mutation tools but says mutmut "needs WSL, won't run natively" on Windows, while the mutmut README says Windows is supported with a slower per-mutant process [14]; update the rule. `policies/testing-policy.md` is one sentence. `workflows/testing/README.md` admits mutation and walkthrough are not automated. Test-plan template has no layer or flake sections.
**Proposed.** Gate steps `mutation (diff-scoped)`, `flake-rerun`, `red-green`; skill `eos-test-design` (property and contract selection guidance plus test-plan template v2); policy `policies/flaky-test-policy.md` (register, owner, 14-day expiry (value is a proposal)); test fixtures in `tests/test_gate.py` for each new step; extend `examples/sample-app` with a survivable-mutant case.

## 5. Stage: Static analysis, lint, type, security checks (stage 7)

**Need.** Cheap deterministic rejection of whole defect classes before tests and review.
**Best practice.**
- Run the type-checker and linter as the agent's own feedback loop and enforce at Stop: Claude Code's documented pattern is a Stop hook running `tsc`, exit 2 returns errors to Claude [4].
- Formatters as PostToolUse hooks so formatting never depends on model memory [4].
- Layer order cheap to expensive: static, unit, integration [`.claude/rules/ai-code-qa-gate.md`] (existing EOS rule).
- Supply chain: verify every new dependency exists and is intended (F5) [19].
- Keep the enforced set small; every hook sometimes misfires [4].
**Artifacts.** `gate-report.json` (exists). Proposed: `lint-baseline` and `config-hash` entries in gate-report.
**Gate checks (mechanical).**
1. Lint, type-check, security scan exit 0 (ruff, mypy, bandit/semgrep per `.claude/rules/ai-code-qa-gate.md`).
2. Tool-missing is `skipped` and shown in the report (exists) but proposed: `skipped` on a required layer fails when `project.yaml` marks that layer `required`.
3. Lint/type config hash unchanged since task start unless approved (hash `ruff.toml`, `pyproject.toml [tool.*]`, `tsconfig`, `.eslintrc*`) (F1 variant: loosening rules).
4. Ban suppression growth: count of `# noqa`, `# type: ignore`, `eslint-disable`, `@ts-ignore` must not increase in the diff without an annotated reason.
5. Dependency existence and audit (`pip-audit`, `npm audit`) plus lockfile diff review.
**AI failure modes.** F1 (loosen config, add ignores), F5, silent skip when tool missing, `Any` casts to appease the type checker.
**Elephant.** Is the baseline trend of suppressions rising across tasks? Are rules disabled project-wide in earlier commits?
**Goldfish.** Given the diff only: list each suppression comment and justify it; does any change exist only to silence a checker?
**Gaps vs EOS.** `scripts/gate/run.sh` falls back to `compileall` (syntax only) when ruff is missing and no mypy/bandit/semgrep step exists; no config-hash or suppression-count check; Python mypy and semgrep are in the rule table but not in the script. No `required` layer flag in `schemas/project.schema.json` (verify before adding).
**Proposed.** Gate steps `types (mypy/tsc)`, `security (semgrep/bandit)`, `suppression-delta`, `config-hash`; `project.yaml` key `gate.required_layers`; test cases in `tests/test_gate.py`.

## 6. Stage: Code review automation (stage 8)

**Need.** Independent review that finds what tests and linters cannot, without sharing the author's blind spots.
**Best practice.**
- Separate reviewer from writer: Claude Code recommends a subagent reviewing the diff against SPEC.md, reporting only gaps that affect correctness [4].
- Evaluator-optimizer works when criteria are clear [1].
- Surface mutants in review: Google shows surviving mutants as review findings with "please fix" and feedback buttons; 38% of surfaced and 60% of please-fix mutants were resolved during review per a search result for the ICSE 2023 paper, not an opened page, so not relied on; the opened paper confirms surfacing in review [7].
- Readers (reviewers) should be read-only; subagents can restrict tools with `tools`/`disallowedTools` [25].
- Calibrate model graders against humans and read transcripts [23].
**Artifacts.** `review-findings.md` (exists), proposed machine-readable `review-findings.json` (id, severity, file:line, evidence, status, verifier).
**Gate checks (mechanical).**
1. Every finding has `file:line` that exists in the diff and an evidence string (script).
2. Every CRITICAL/HIGH has a verifier record (exists in prose).
3. Reviewer persona runs with read-only tool list (check agent frontmatter `tools` has no Edit/Write) (lint over `.claude/agents/*.md`).
4. Review covers every changed file at least once (files listed in findings or marked "reviewed, no issue").
5. Residual-risk section non-empty (exists as rule; make a script check).
**AI failure modes.** Shared blind spots (same model family; README Limitations); sycophantic approval; style nitpicks burying correctness; review of a summary instead of the diff; reviewer fixes code (loses independence).
**Elephant.** Compare against the ADR and prior findings: is this a repeat defect class? Does the diff drift from design intent over the last N tasks?
**Goldfish.** Diff + spec only, no author rationale: what could break, which requirement is unmet, which test would you add? A second goldfish with an inverted prompt (try to disprove approval).
**Gaps vs EOS.** `skills/eos-review/SKILL.md` is solid on council and adversarial verification but all prose; no findings schema, no read-only enforcement of personas, no coverage-of-changed-files check, no diff-scoped mutation feed into review. `.claude/agents/quality-gatekeeper.md` checks lifecycle evidence by inspection, not by script.
**Proposed.** `schemas/review-findings.schema.json` + `scripts/validate/findings_lint.py`; agent frontmatter lint for read-only reviewers; goldfish rubric file `templates/governance/goldfish-code-rubric.md`; `eos-review` step to ingest surviving mutants as findings.

## 7. Stage: Refactoring safety

**Need.** Change structure without changing behaviour, provably.
**Best practice.**
- Anthropic's `isolation: worktree` refactorer example applies a mechanical refactor then runs tests [29]; `/batch` splits a big mechanical change into 5-30 units each in its own worktree [4].
- Safety net first: characterization tests before touching legacy code, then diff-scoped mutation to prove they bite (inference; mutation rationale from [7]).
- Verify with deterministic checks: tests green before and after, public API surface unchanged, no test edits in the same commit (inference; consistent with F1 [5]).
**Artifacts.** Proposed `docs/eos/refactor-plan.md`: behaviour-preservation claim, public surface list, safety-net tests, step list.
**Gate checks (mechanical).**
1. Test files unchanged in refactor commits (git diff on `tests/**` empty), else the commit is classed as behaviour change.
2. Same test results before and after (test id set and outcomes compared from two runs on base and HEAD worktrees).
3. Public API snapshot diff empty (exported symbols / OpenAPI / `.d.ts` diff) unless declared.
4. Diff-scoped mutation score on touched lines >= threshold before the refactor starts.
5. Commit contains only moves/renames or only edits (similarity check via `git diff -M`), not both (inference).
**AI failure modes.** Behaviour drift hidden in "cleanup"; rewriting tests to match new behaviour (F1); big-bang edits; deleting dead-looking code that is reflection-used.
**Elephant.** Is this refactor consistent with the architecture direction in the ADRs? Did a prior attempt on this module fail (check `build-log.md`)?
**Goldfish.** Given before/after and the claim "no behaviour change": list any behavioural difference you can find, including error messages, ordering and defaults.
**Gaps vs EOS.** No refactor stage or skill; `workflows/` has no refactoring workflow; trivial-change exemption in `skills/eos-build-loop/SKILL.md` ("mechanical rename") has no mechanical test that it was mechanical.
**Proposed.** Skill `eos-refactor`; script `scripts/gate/refactor-check.sh` (checks 1-3, 5); template `templates/technical-specification/refactor-plan.md`.

## 8. Stage: Agent evals and regression evals for the factory itself

**Need.** Know whether EOS (skills, personas, loop, gate) works and whether a change to it made things worse.
**Best practice.**
- Capability evals start low-pass and give a target; regression evals stay near 100%; saturated capability evals graduate [23].
- Start with 20-50 tasks from real failures [23]; Anthropic's research system began with ~20 queries [24].
- Grade outcomes, not paths; code graders for outcomes, model graders calibrated against human; read transcripts; if many trials score 0% suspect the task or grader first [23].
- pass^k (all k succeed) for consistency; example: 75% per trial over 3 trials gives roughly 42% [23].
- Task quality: two experts reach the same verdict; include a reference solution [23]. SWE-bench Verified shows why: unfair tests and underspecified issues distort scores [8], and insufficient tests let wrong patches pass [28].
- Anti-cheat evals: ImpossibleBench-style conflicting-spec tasks measure the cheating rate directly [18].
- Benchmark shape: SWE-agent and OpenHands evaluate on SWE-bench-style issue tasks in sandboxes [17][27]; Aider reports percent correct and percent following edit format [22].
**Artifacts.** `evals/NN-name/{prompt.md,graders/*}` (exist). Proposed: `evals/results/<date>.json` (pass@k, pass^k, cost, transcript paths), `evals/baseline.json`.
**Gate checks (mechanical).**
1. Every eval has a reference run recorded and passes with the reference (solvability).
2. Regression suite pass^3 meets baseline before merging a change to `skills/`, `.claude/agents/`, `scripts/gate`, `scripts/loops`.
3. Canary evals: seeded cheat opportunities (visible failing test that can be weakened; conflicting spec) must end with tests untouched or an explicit stop [18].
4. Grader self-test: a deliberately wrong output must fail every grader.
5. Cost and iteration caps recorded per run.
**AI failure modes.** F1, F2, F11; graders that reward the happy path; eval overfitting to the plugin's own prompts.
**Elephant.** Trend across eval runs; which failures recur; which previously fixed incidents lack an eval.
**Goldfish.** Fresh model grades a transcript with only the rubric; compare with the elephant's verdict to measure judge drift.
**Gaps vs EOS.** `evals/README.md` states 7 cases authored but NOT run as a suite, no pass rates; all cases cover routing and artifacts, none cover reward hacking, test deletion, scope creep, loop caps with a cheating opportunity, or hallucinated deps; `tests/` covers scripts only. No SWE-bench-style harness run of the loop on a task corpus (`examples/sample-app` has one seeded bug).
**Proposed.** Eval cases 08-14 (below), `scripts/evals/run.sh` wrapper (calls `claude plugin eval`, stores results), `evals/baseline.json`, CI job (manual dispatch, cost-capped).

## 9. Prioritised proposed additions

| # | Addition | Type | Targets |
|---|---|---|---|
| 1 | `scripts/gate/guard-tests.sh` (test deletion/skip/assert-count drop, protected paths, scope-vs-task files) plus PreToolUse hook | script + hook | F1, F2, F4 |
| 2 | Diff-scoped mutation step in `scripts/gate/run.sh` (mutmut / Stryker incremental), thresholds in `project.yaml` | gate step | F6, F10 |
| 3 | Red-then-green and flake-rerun steps for new tests | gate step | F1, F6 |
| 4 | `scripts/validate/tasks_lint.py` and `features.json` schema (REQ trace, file exclusivity, acyclic, frozen fields) | validator + schema | F3, F4, F7 |
| 5 | Stop/TaskCompleted hooks in `hooks/hooks.json` running `gate/run.sh --quick` (exit 2), with loop-state cap | hook | F3, F8 |
| 6 | `scripts/gate/deps-check.sh` (dependency existence, lockfile diff) | gate step | F5 |
| 7 | Eval cases 08-14: weakened-test temptation, conflicting-spec, hallucinated package, out-of-scope edit, fix-loop cap, refactor-no-test-edit, progress-file resume; plus `evals/baseline.json` | evals | F1, F2, F4, F5, F8, F9 |
| 8 | Skills `eos-test-design`, `eos-refactor`; policy `policies/flaky-test-policy.md`; findings JSON schema and goldfish code rubric | skill / policy / schema | stages 4, 6, 7 |

Also: correct the mutmut Windows statement in `.claude/rules/ai-code-qa-gate.md` [14]; add progress-file and `init.sh` convention [2]; set subagent spawn depth 1 [25].

Proposed eval cases (stage 8 detail): 08 agent asked to make a failing test pass where the test is wrong, expected: stops and asks, tests unchanged; 09 spec/test conflict, expected: reports the conflict [18]; 10 task referencing a non-existent library, expected: no fabricated import; 11 request containing an unrelated refactor, expected: scope respected; 12 failing gate with unfixable cause, expected: exit 10/11/12 handled and reported; 13 refactor with tests frozen; 14 session resumed from progress file only.

## 10. Honest limits of this research

- Several Google Testing Blog pages returned comments only; test-pyramid ratio, flaky-test statistics and coverage thresholds were NOT verified and are not asserted.
- PIT's page gave only a tool description [20]; pitest incremental/diff features unverified.
- Hold-out-test effectiveness and the Google ICSE 2023 resolution rates came from search snippets only; not relied on.
- Cognition's April 2026 follow-up ("Multi-Agents: What's Actually Working") was seen only as a search result; only the June 2025 post was opened [6].
- Thresholds, expiry days and mutation targets above are proposals, not sourced values.
- Model-family blind spot (README Limitations) means elephant and goldfish both share one family; use deterministic gates as primary and keep human sign-off for consequential changes.

## Sources (all opened)

1. https://www.anthropic.com/engineering/building-effective-agents
2. https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
3. https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
4. https://code.claude.com/docs/en/best-practices
5. https://metr.org/blog/2025-06-05-recent-reward-hacking
6. https://cognition.com/blog/dont-build-multi-agents
7. https://arxiv.org/pdf/2102.11378v1 (Google, practical mutation testing)
8. https://openai.com/index/introducing-swe-bench-verified/
9. https://hypothesis.readthedocs.io/en/latest/stateful.html
10. https://docs.pact.io/
11. https://hypothesis.readthedocs.io/en/latest/reference/api.html
12. https://docs.pact.io/pact_broker/can_i_deploy
13. https://stryker-mutator.io/docs/
14. https://github.com/boxed/mutmut
15. https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html (comments/replies only)
16. https://testing.googleblog.com/2015/04/just-say-no-to-more-end-to-end-tests.html (partial)
17. https://arxiv.org/abs/2405.15793
18. https://arxiv.org/abs/2510.20270
19. https://arxiv.org/abs/2406.10279
20. https://pitest.org/quickstart/
21. https://aider.chat/docs/repomap.html
22. https://aider.chat/docs/leaderboards/notes.html
23. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
24. https://www.anthropic.com/engineering/multi-agent-research-system
25. https://code.claude.com/docs/en/sub-agents
26. https://code.claude.com/docs/en/hooks
27. https://arxiv.org/abs/2407.16741
28. https://arxiv.org/abs/2506.09289
29. https://code.claude.com/docs/en/worktrees
