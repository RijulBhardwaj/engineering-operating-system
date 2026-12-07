# EOS software factory: merged gap register and build plan

Source: the four research docs `docs/research/R-{A-discovery-design,B-build-test,C-security-governance,D-delivery-ops}.md` (cited as RA, RB, RC, RD plus section) read against the repo as it is now. Nothing here was run. Thresholds, paths and field names below are design decisions of this plan, not sourced facts, unless a research doc is cited. Wave sizes, counts and the cut list are at the end.

## 1. Product statement

EOS is an enterprise software factory delivered as a Claude Code plugin: a 12-stage lifecycle (requirements, plan, goldfish review, ADR, tasks, build, QA gate, review council, infra/compliance/perf, ship, monitor, retro) in which every stage writes a file under the project's `docs/eos/`, every loop has a cap, and every "approved" claim is a machine-checkable record bound to the exact bytes it approved.

| Stage | Who does the work | Who checks it | Mechanical exit criterion |
|---|---|---|---|
| 1 requirements | `eos-init` (main session + architect persona) | PRD goldfish (`requirements-analyst`) | `prd_lint` exit 0 |
| 2-3 plan, review | `eos-spec` author session | `design-goldfish` + `design-elephant` | `design-gate.sh` exit 0 (lints + fresh verdicts) |
| 4 ADR | `eos-adr` | `design-goldfish` on the ADR, human accept via `eos-approve` | `adr_lint` + approval record |
| 5-6 tasks, build | `eos-build-loop` (implementers, worktree per parallel task) | guard steps in the gate | `tasks_lint`, `guard-tests.sh` exit 0 |
| 7 QA gate | `scripts/gate/run.sh` | none (deterministic) | exit 0, no required layer skipped |
| 8 review council | `eos-review` personas (read-only) + adversarial verifier | `findings_lint`, code goldfish, elephant | exit 0, no open CONFIRMED CRITICAL/HIGH |
| 9 infra/compliance/perf | `eos-validate` | `cloud-engineer` as plan goldfish | layers pass |
| 10 ship | `eos-ship` | human approval bound to commit SHA | readiness lines all pass (G-051) |
| 11-12 monitor, retro | `eos-ship`, `eos-incident` | `postmortem.py`, `dora.py` | validators exit 0 |

### 1.1 Elephant and goldfish, defined mechanically

Both are Claude Code subagents (Agent tool). They differ in what they are given, which tools they have, and whether they persist.

| | Goldfish | Elephant |
|---|---|---|
| Purpose | Is the artifact correct and self-contained on its face (RA stage E, RD "Definitions") | Is the artifact consistent with everything already decided, promised or learned |
| Subagent kind | Non-fork subagent, so it does not see conversation history, only the delegation message plus CLAUDE.md (RD S17) | Non-fork subagent with `memory: project`, so `.claude/agent-memory/<name>/MEMORY.md` (first 200 lines / 25KB) persists across sessions (RD S17) |
| Agent file frontmatter | `tools: Read, Grep, Glob`; no `memory`; `maxTurns` set; model pinned | `tools: Read, Grep, Glob`; `memory: project`; `maxTurns` set. Whether `memory:` adds write tools is NOT stated in the research: needs live Claude to verify; if it does, `agents_lint` (G-031) must whitelist only memory paths |
| Input given by the orchestrating skill | One artifact path + one rubric path (e.g. `templates/governance/goldfish-code-rubric.md`). No author summary (anchoring, RA stage E) | Artifact path + fixed context list: PRD, accepted ADRs, glossary, prior verdicts, `build-log.md`, postmortems |
| Fresh each round | Yes, a new Agent call every round (existing eos-spec rule) | Memory persists; the invocation is still a new Agent call |
| Output | Reply text containing one JSON object matching `schemas/verdict.schema.json` (reviewer cannot write files) | Same schema, `reviewer_role: elephant`, plus `inputs[]` hashes |
| Who persists the verdict | The calling skill pipes the reply to `scripts/gate/verdict.py write` (G-003), which computes the hashes itself; the reviewer never supplies a hash | Same |

Verdict binding (the stale-verdict rule). A verdict file `docs/eos/verdicts/<artifact-slug>.<role>.<round>.json` records `artifact_path`, `artifact_sha256` (sha256 of bytes after CRLF to LF normalisation), `inputs[] {path, sha256}` (context files the elephant was told to read; empty for goldfish), `reviewer_role`, `reviewer_agent`, `author`, `round`, `verdict` (`APPROVED|REVISE|REJECTED`), `findings[] {id, severity, check_id, evidence, status}`, `created_at`. `verdict.py check --artifact P --require goldfish,elephant` recomputes the artifact hash and every input hash and exits 1 with `STALE` if any differs, `MISSING` if a required role has no verdict, `NOT_APPROVED` if the newest round per role is not APPROVED, and `SELF_REVIEW` if `reviewer_agent == author`. Human approvals use the same hash binding in `docs/eos/security/approvals.jsonl` (G-006). Three non-APPROVED rounds stop the loop (existing eos-spec rule, enforced by G-037).

Honest limits. Goldfish isolation is by omission (small prompt, no history), not sandboxing: with `Read, Grep, Glob` it could still open other repo files. Only the verdict manifest can show what it was told, not what it read; that cannot be checked offline. Both reviewers share one model family and may share blind spots (README Limitations; RB section 10): deterministic gates are primary, human sign-off stays on ADR accept, permission changes and ship.

## 2. Conventions every deliverable follows

- Skills: `skills/<name>/SKILL.md` with frontmatter that passes `scripts/validate/skills_lint.py`. Agents: `.claude/agents/<name>.md`, listed in `.claude-plugin/plugin.json`. Counts: any new file under `.claude/agents`, `policies`, `templates`, `schemas`, `skills`, `workflows` changes `docs/generated/COUNTS.md` and the README counts block (`scripts/validate/counts.py --check`).
- CLI contract for every new script: `--root DIR` (project root, default cwd), `--docs DIR` (default `<root>/docs/eos`), `--json` (machine output matching `schemas/lint-result.schema.json`: `{tool, status: passed|failed|skipped, findings:[{id, severity, path, line, message}]}`), `-h`. Exit codes: 0 pass, 1 findings/fail, 2 usage error, 3 skipped (external tool missing; reason on stderr and in JSON; never reported as passed). Existing loop codes 10/11/12 are kept; new: 13 wall-clock cap, 14 cost cap, 15 oscillation (repeat of any earlier fingerprint).
- Gate step plug-ins: `scripts/gate/steps.d/NN-name.sh`, executable, run by `run.sh` in name order. Env in: `EOS_PROJECT_DIR`, `EOS_BASE_REF`, `EOS_STEP_OUT` (file to write one JSON object `{status, detail}`). Exit 0 passed, 1 failed, 3 skipped. `run.sh` treats `skipped` on a layer listed in `project.yaml gate.required_layers` as failed.
- Shared libs (G-002, owner 1B), import as `from scripts.lib import ...`: `eos_artifact.py` (`sha256_file`, `normalize_bytes`), `eos_md.py` (`headings`, `tables`, `req_ids`, `vague_terms`), `eos_result.py` (`Result`, `emit`, exit-code constants), `eos_git.py` (`diff_files(base)`, `diff_text(base)`).
- Rule IDs: each new policy numbers its rules `<POLICY>-R<n>` (e.g. `AGENT-PERM-R2`) so gate steps and `policies_lint` can cite them.
- Offline means: runnable with bash, python3 + pytest + PyYAML + jsonschema (`tests/requirements.txt`), git, and fixtures. A tool-backed step is tested offline only for its skip/report behaviour and output parsing against canned tool output.

## 3. Gap register

Legend. Evidence: RA/RB/RC/RD + section or stage name. Severity: B blocker, H high, M med, L low. Types: skill, agent, policy, script, schema, hook, test, eval, template, doc. W = wave + owner builder (section 4). "Live" = needs live Claude to verify; "Ext" = needs an external tool or network to verify beyond skip behaviour. Acceptance is always a command exiting 0 unless stated.

| ID | Stage | Gap | Evidence | Sev | Type | Exact paths | Mechanical acceptance test | Dep | W |
|---|---|---|---|---|---|---|---|---|---|
| G-001 | X | No verdict record bound to an artifact hash; stale approval undetectable | RA stage E gates, Gaps; RC section 3 approvals | B | schema | `schemas/verdict.schema.json` | `tests/test_schemas.py`: valid fixture passes, missing `artifact_sha256` fails | none | 1A |
| G-002 | X | No shared hashing, markdown, result and git helpers; every script would re-implement them | RA/RB/RD (all validators) | B | script | `scripts/lib/__init__.py`, `eos_artifact.py`, `eos_md.py`, `eos_result.py`, `eos_git.py`; `tests/test_lib.py`; `tests/conftest.py` fixtures | `pytest tests/test_lib.py`: CRLF and LF copies hash equal; `req_ids` finds REQ-1..3 in fixture; exit-code constants match section 2 | none | 1B |
| G-003 | X | No CLI to write and check verdicts | RA stage E; RD elephant/goldfish summary | B | script | `scripts/gate/verdict.py` (`write --artifact P --role R --author A --input FILE [--context P...]`, `check --artifact P --require ROLES`) | `tests/test_verdict.py`: APPROVED then 1 byte appended to artifact gives exit 1 `STALE`; changing a context file gives `STALE`; same author and reviewer gives `SELF_REVIEW`; 3 REVISE rounds reported | G-001, G-002 | 2D |
| G-004 | X | Audit event lacks tool, permission decision, approver, approval ref, artifact hash, model, tokens, cost, prev_hash, redacted, run_id | RC section 8-9; RD cost and loop | H | schema | `schemas/audit-event.schema.json` (single owner 1A; additive optional fields only, `required` unchanged) | `tests/test_schemas.py`: all existing audit fixtures still valid; event with new fields valid; `cost_usd:"x"` invalid | none | 1A |
| G-005 | X | Audit writer cannot emit new fields, hash-chain events or verify the chain; deleted lines undetected | RC gate 13, Tests (audit hash chain) | H | script | `scripts/hooks/audit_event.py` (`--prev-hash` auto, `--verify FILE`), `scripts/hooks/audit-event.sh` | `tests/test_audit_event.py`: chain of 5 verifies exit 0; deleting line 3 gives exit 1 naming the line; old events without `prev_hash` still accepted | G-004 | 2D |
| G-006 | 3,4,8,10 | No human-approval record bound to hash/commit | RC gate 11, section 3 | B | schema | `schemas/approval.schema.json` (`who, what, artifact_sha256, commit, scope, at`) | schema fixtures valid/invalid | none | 1A |
| G-007 | 10 | Ship cannot check approvals | RC gate 11 | B | script | `scripts/gate/approvals-check.py --scope ship --commit SHA` | fixture: approval for older SHA gives exit 1; matching SHA exit 0; missing file exit 1 | G-006, G-002 | 2C |
| G-008 | 3,4,10 | No skill that is the sole writer of `approvals.jsonl` | RC section 9 Skills | H | skill | `skills/eos-approve/SKILL.md` | `skills_lint.py` passes; body names `approvals-check.py` and forbids other writers (grep test in `tests/test_skills_lint.py` fixture list) | G-006 | 3C |
| G-009 | any | No waiver schema; waivers have no owner or expiry | RC section 9 Policies 7 | H | schema | `schemas/waiver.schema.json` (`id, rule, scope, owner, approver, expires`) | schema fixtures | none | 1A |
| G-010 | 7,10 | Expired waivers not a gate failure | RC gate 2, policy 7 | H | script | `scripts/gate/waiver-check.py --today DATE` | fixture with expired waiver exit 1; unexpired exit 0; expiry > 90 days flagged | G-009 | 2C |
| G-011 | X | No common lint-result output shape | this plan | M | schema | `schemas/lint-result.schema.json` | schema fixtures; used by `--json` tests of every validator | none | 1A |
| G-012 | 7 | Gate has fixed steps; tool-missing is `skipped` even on required layers | RB stage 4-5 gaps; RC gate list | H | script | `scripts/gate/run.sh` (single owner 2C: add `steps.d` loader, `--base REF`, `gate.required_layers` handling, report fields `config_hash`), `scripts/gate/steps.d/` | `tests/test_gate.py` (owner 2C): dummy step in fixture `steps.d` appears in report; skipped required layer gives exit 1; existing tests unchanged | G-038 | 2C |
| G-013 | 6 | Test deletion/weakening, protected-path edits, scope creep, suppression growth, lint-config loosening are prose-only | RB F1,F2,F4; stage 3,5 gate checks 1-4 | B | script | `scripts/gate/guard-tests.sh --base REF [--task-files GLOB]`; `scripts/gate/steps.d/20-guard-tests.sh` | `tests/test_gate_guard.py`: fixtures for removed test fn, added `skip`, assert count drop, `# noqa` growth, edited `ruff.toml`, edit outside task files each exit 1; clean diff exit 0; `touches_tests:true` flag exempts | G-012 | 2C |
| G-014 | 6,7 | New-dependency existence, lockfile diff, typosquat-near names unchecked | RB F5; RC gate 3 | H | script | `scripts/gate/deps-check.sh`; `scripts/gate/steps.d/30-deps.sh` | fixture adding a dep absent from an offline allowlist exit 1; lockfile-less project exit 3 skipped. Registry existence lookup: Ext (network) | G-012 | 2C |
| G-015 | 7 | No red-then-green or flake-rerun step for new tests | RB stage 4 checks 2,4 | M | script | `scripts/gate/steps.d/40-red-green.sh`, `41-flake.sh` | git fixture: new test passing on base exits 1 (not red); flaky test (random) exits 1 over N=5; stable exit 0 | G-012 | 2C |
| G-016 | 7 | No diff-scoped mutation step | RB stage 4 check 3; RB top addition 2 | M | script | `scripts/gate/steps.d/50-mutation.sh` | tool absent exit 3 skipped with reason; canned mutmut output below threshold exit 1. Real mutation run: Ext (mutmut/Stryker) | G-012 | 2C |
| G-017 | 7,9 | Types, SAST, SCA, history secret scan, licence, SBOM steps absent; gitleaks uses `detect --no-git` | RB stage 5; RC gates 1,2,4,5,6; RC section 8 | M | script | `scripts/gate/steps.d/60-types.sh`, `61-sast.sh`, `62-sca.sh`, `63-history-secrets.sh`, `64-licence.sh` | each: tool absent exit 3; canned tool output parsed to pass/fail; fake secret in fixture git history fails the regex fallback. Real tools: Ext | G-012 | 2C |
| G-018 | 7 | Workflows not checked for SHA pins, `permissions:`, injection patterns; no gate-integrity check | RD stage 7 | H | script | `scripts/gate/workflow-lint.sh`; `scripts/gate/steps.d/10-gate-integrity.sh` | fixture workflow with tag pin, no `permissions:`, `${{ github.event.pull_request.title }}` in `run:` each exit 1; diff editing `scripts/gate/**` without flag exit 1; `.github/workflows/*.yml` of this repo reported (may fail: record result, do not edit workflows) | G-012 | 2C |
| G-019 | 7 | Branch protection "not yet applied"; no ruleset-as-code | RD stage 7 | L | script | `.github/rulesets/main.json`, `scripts/validate/rulesets.py` (offline JSON check; `--live` uses `gh api`) | offline mode validates required checks list non-empty. `--live` diff: Ext | none | 2B |
| G-020 | 1 | No PRD lint (headings, REQ ids, vague terms, EARS warn, metric numeric, open questions, non-goals) | RA stage A gates 1-7 | H | script | `scripts/validate/prd_lint.py`; `tests/test_prd_lint.py` | fixtures: `TBD`, duplicate REQ, "fast" without number, no non-goals, blocking open question each exit 1; template-filled PRD exit 0 | G-002, G-011 | 2A |
| G-021 | 2,5,7 | No REQ/NFR to design to test-plan to task traceability | RA stage B; RB stage 2 check 1 | H | script | `scripts/validate/trace.py` (`--prd --design --test-plan [--tasks]`); `tests/test_trace.py` | orphan REQ either direction exit 1; clean fixture exit 0; NFR ids included | G-002 | 2A |
| G-022 | 4 | No ADR lint (headings, >=2 options with rejection reason, approver on Accepted, REQ link, supersession) | RA stage C gate 1 | H | script | `scripts/validate/adr_lint.py`; `tests/test_adr_lint.py` | one-option ADR, Accepted without approver, two Accepted on same topic each exit 1 | G-002 | 2A |
| G-023 | 2 | No design lint (diagram/name equality, labelled edges, data-model owner/PII/retention) | RA stage C gates 2,4,6 | M | script | `scripts/validate/design_lint.py`; `tests/test_design_lint.py` | mermaid node absent from design.md components exit 1; unlabelled edge exit 1. Structurizr/Spectral parse: Ext | G-002 | 2A |
| G-024 | 1,2 | NFRs unquantified; no SLO structure | RA stage D | M | script | `scripts/validate/nfr_lint.py`; `tests/test_nfr_lint.py` | NFR row without unit/percentile exit 1; >5 SLIs, 100% target, no error-budget owner exit 1 | G-002 | 2A |
| G-025 | 2-3 | Threat model template not wired; no lint | RA stage C gate 5; RC section 3 | M | script | `scripts/validate/threat_lint.py`; `tests/test_threat_lint.py` | empty STRIDE line without N/A reason exit 1; accepted risk without reason exit 1 | G-026 | 2A |
| G-026 | 2-3 | No threat-model row schema | RC section 9 Schemas | M | schema | `schemas/threat-model.schema.json` | fixtures | none | 1A |
| G-027 | 5 | No machine-readable task list (REQ, files, acceptance cmd, depends_on, max_iterations, frozen fields) | RB stage 2 artifacts | H | schema | `schemas/features.schema.json` | fixtures | none | 1A |
| G-028 | 5 | Task rules (REQ trace, file exclusivity, acyclic, frozen fields, red-first) are prose-only | RB stage 2 checks 1-5 | H | script | `scripts/validate/tasks_lint.py`; `tests/test_tasks_lint.py` | duplicate file across parallel tasks, orphan REQ, cycle, changed non-`passes` field after freeze each exit 1 | G-027, G-002 | 2B |
| G-029 | 8 | No machine-readable review findings | RB stage 6 artifacts | H | schema | `schemas/review-findings.schema.json` | fixtures | none | 1A |
| G-030 | 8 | Findings not checked for file:line in diff, verifier on CRITICAL/HIGH, changed-file coverage, residual risk | RB stage 6 checks 1,2,4,5 | H | script | `scripts/validate/findings_lint.py`; `tests/test_findings_lint.py` | finding with line not in diff exit 1; changed file never mentioned exit 1; CRITICAL without verifier exit 1 | G-029, G-002 | 2B |
| G-031 | 8,X | Reviewer personas not enforced read-only; permission configs not linted (`Bash(*)`, `bypassPermissions` default, wildcard MCP) | RB stage 6 check 3; RC gate 8 | H | script | `scripts/validate/agents_lint.py` (`--require-readonly NAMES`), `scripts/validate/permissions_lint.py`; `tests/test_agents_lint.py` | fixture reviewer with `Edit` in tools exit 1; settings with `Bash(*)` exit 1; current 15 agents: record result | G-032 | 2B |
| G-032 | X | No schema for agent-permissions artifact | RC section 3, 9 | M | schema | `schemas/agent-permissions.schema.json` | fixtures | none | 1A |
| G-033 | X | Policies are one-liners; gates cannot cite rule IDs | RC section 9 tests | M | script | `scripts/validate/policies_lint.py`; `tests/test_policies_lint.py` | policy lacking `-R<n>` IDs exit 1; gate step citing unknown ID exit 1 | G-039 | 2B |
| G-034 | X | No run-state manifest (session, stage, iteration, tree hash) | RD loop section | H | schema | `schemas/run-state.schema.json` | fixtures | none | 1A |
| G-035 | 6 | Loop: only prior fingerprint compared (A,B,A,B evades), no wall-clock/cost cap, `--reset` unlogged | RD loop section | H | script | `scripts/loops/build-fix-loop.sh` (single owner 2D: `--max-seconds`, `--max-cost`, seen-set, audit event on `--reset`; new exits 13/14/15) | `tests/test_loop.py`: A,B,A,B gives 15; `--max-seconds 1` with sleeping gate gives 13; `--reset` emits audit event; existing 10/11/12 tests unchanged | G-005, G-034 | 2D |
| G-036 | 6 | No resume that verifies tree hash | RD loop section | M | script | `scripts/eos-resume.sh` | changed tree vs saved hash exits 1; matching prints next step | G-034 | 2D |
| G-037 | 2-4 | Spec review is a prompt rule; no orchestrator that runs lints, verdict check, 3-round cap | RA stage E | B | script | `scripts/gate/design-gate.sh`, `scripts/loops/spec-review-loop.sh` | `tests/test_design_gate.py`: orphan REQ, vague NFR, stale verdict, missing STRIDE line, one-option ADR each exit 1; 3rd REVISE exits 10; clean fixture exit 0 | G-003, G-020..G-025 | 2D |
| G-038 | X | `project.yaml` has no `policy_version`, `gate.required_layers`, mutation/budget thresholds, risk tier | RB stage 5; RD portfolio; RC risk tiers | M | schema | `schemas/project.schema.json` (single owner 1A; additive optional) | existing `examples/` and `projects/` yaml still validate | none | 1A |
| G-039 | X | Security/governance policies absent or two sentences | RC section 8-9 | H | policy | rewrite `policies/agent-permissions.md`; new `policies/exceptions-and-waivers-policy.md`, `budget-and-cost-policy.md`, `supply-chain-policy.md`, `ci-hardening.md` | `policies_lint.py` passes on them; existing links check passes | none | 1C |
| G-040 | X | Process policies absent | RA A-E; RB; RD | M | policy | `policies/requirements-policy.md`, `architecture-policy.md`, `nfr-slo-policy.md`, `design-review-policy.md`, `flaky-test-policy.md`, `migration-safety.md`, `progressive-delivery.md`, `incident-policy.md`; extend `policies/testing-policy.md` | same | none | 1D |
| G-041 | X | Governance policies absent | RC section 9 Policies 1,3,4,6 | L | policy | `policies/secure-sdlc-policy.md`, `mcp-and-tool-governance-policy.md`, `ai-governance-policy.md`, `data-handling-policy.md` | same | none | 1C |
| G-042 | 6,X | No enforcement hooks: protected-path PreToolUse, ConfigChange, SubagentStart/Stop audit | RB stage 3 (b); RC section 9 Hooks | H | hook | `scripts/hooks/pretool_guard.py`, `scripts/hooks/config_change.py`, `hooks/enforce.hooks.example.json` (opt-in; `hooks/hooks.json` NOT changed), `hooks/README.md` | script unit tests: stdin JSON for Write to `.claude/settings.json` exits 2; Write to `src/x.py` exits 0; secret-looking content exits 2. Behaviour inside Claude Code: Live | G-002 | 2D |
| G-043 | 6 | No Stop-hook that runs `gate/run.sh --quick` with a cap | RB stage 3 (b); RD loop (cap inference) | M | hook | `scripts/hooks/stop_gate.py`; entry in `hooks/enforce.hooks.example.json` | unit: cap counter file reaches N then exit 0; failing gate below cap exit 2. Real Stop semantics: Live | G-012 | 2D |
| G-044 | 1-4,7 | Templates lack Assumptions, Glossary, NFR table, per-REQ priority/EARS, goals/alternatives, ADR drivers/confirmation, test-plan Req/layer columns | RA A,B,C gaps; RB stage 4 | H | template | edit `templates/PRD/prd-template.md`, `templates/technical-specification/tech-spec-template.md`, `templates/architecture-decision-record/adr-template.md`, `templates/test-plan/test-plan-template.md`; new `templates/slo/slo-template.md` | template-derived fixtures pass the matching lint (G-020/G-022/G-023/G-024); links check passes | G-020..G-024 | 3A |
| G-045 | 1-4 | Skills do not use the lints or the elephant/goldfish loop; no ambiguity pass; goldfish only on design.md | RA A,E gaps | H | skill | edit `skills/eos-init/SKILL.md`, `skills/eos-spec/SKILL.md`, `skills/eos-adr/SKILL.md` | `skills_lint.py` passes; grep test: each names `design-gate.sh`/`prd_lint.py`/`verdict.py`; eval 09 (G-063) | G-037, G-044, G-047 | 3A |
| G-046 | 2-3 | No threat-model step or skill | RA stage C proposed; RC section 9 | M | skill | `skills/eos-threat-model/SKILL.md` | `skills_lint.py` passes; names `threat_lint.py` | G-025 | 3A |
| G-047 | 2-4,8 | No elephant reviewer; goldfish not pinned read-only; no checklist output | RA stage E; RD definitions | B | agent | `.claude/agents/design-goldfish.md`, `.claude/agents/design-elephant.md` | `agents_lint.py --require-readonly design-goldfish,design-elephant` exit 0; frontmatter has `tools: Read, Grep, Glob`, elephant has `memory: project`. Real review quality: Live | G-031 | 3D |
| G-048 | 1,2,8,11 | No persona for PRD goldfish, threat modeler, SRE plan reviewer | RA A; RC section 9; RD stage 11 | M | agent | `.claude/agents/requirements-analyst.md`, `threat-modeler.md`, `sre-reviewer.md` | same lint; also `plugin.json` lists all agents (checked by `scripts/validate/plugin.sh`) | G-031 | 3D |
| G-049 | 5-7 | Build loop lacks features.json, progress file, init.sh, worktree per parallel task, spawn-depth note, guard and loop flags | RB stage 2,3 gaps | H | skill | edit `skills/eos-build-loop/SKILL.md`; new `templates/technical-specification/progress-template.md` | `skills_lint.py`; names `tasks_lint.py`, `guard-tests.sh`, `--max-seconds` | G-028, G-013, G-035 | 3B |
| G-050 | 8 | Review lacks findings JSON, coverage check, code goldfish rubric, elephant pass, surviving-mutant ingestion | RB stage 6; RD allocation | H | skill | edit `skills/eos-review/SKILL.md`, `skills/eos/SKILL.md` (router), `skills/eos-validate/SKILL.md`; new `templates/governance/goldfish-code-rubric.md` | `skills_lint.py`; names `findings_lint.py`, `verdict.py` | G-030, G-047 | 3B |
| G-051 | 10-12 | Ship has no approval record, stale-verdict, waiver, rollback plan, flag, version/changelog, SBOM/provenance readiness lines | RC section 8-9; RD stage 10 | B | skill | edit `skills/eos-ship/SKILL.md` (single owner 3C) | `skills_lint.py`; body names `approvals-check.py`, `verdict.py check`, `waiver-check.py`, `bump-check.sh`; eval 06 and 10 (G-063) | G-007, G-010, G-003, G-052 | 3C |
| G-052 | 10 | No bump/changelog validators, flag audit | RD stage 10a, 10b | M | script | `scripts/validate/changelog.py`, `scripts/release/bump-check.sh`, `scripts/release/flag-audit.sh`; `tests/test_release.py` | fixture histories: `feat:` with patch bump exit 1; duplicate changelog version exit 1; expired flag exit 1 | G-002 | 2E |
| G-053 | 10 | Ship report lacks rollback plan (command, trigger, owner) and flag tables; no release notes | RD stage 10b | M | template | `templates/release/release-notes-template.md`, `templates/release/ship-report-template.md` | fixture ship-report passes a `ship_report` section check in `tests/test_release.py` | G-052 | 3C |
| G-054 | 9,10 | No migration policy lint or plan template | RD migrations | M | script | `scripts/validate/migrations.py`; `tests/test_migrations.py`; template `templates/migration/migration-plan-template.md` (3C) | `DROP COLUMN` without expand phase exit 1; applied migration edited per git history exit 1 | G-040 | 2E |
| G-055 | 11 | Postmortem template lacks detect/mitigate/resolve times, trigger, reviewer; no validator; no incident skill | RD stage 11b | M | script | `scripts/validate/postmortem.py`; `tests/test_postmortem.py`; edit `templates/postmortem/postmortem-template.md` (3C); `skills/eos-incident/SKILL.md` (3C) | action item without owner/date exit 1; missing timestamps exit 1; skill lint | G-040 | 2E |
| G-056 | 11 | No SLO/error-budget templates, alert lint | RD stage 11 | L | script | `scripts/validate/alerts.py`; `tests/test_alerts.py`; `templates/observability/slo-template.md`, `error-budget-policy-template.md` (3C) | alert without runbook link exit 1; CPU-only page exit 1 | none | 2E |
| G-057 | 12 | No DORA or factory metrics from audit events | RD stage 12, portfolio | M | script | `scripts/metrics/dora.py`, `scripts/metrics/factory.py`; `tests/test_metrics.py`; `templates/retro/retro-template.md` (3C) | synthetic tag/audit/postmortem history yields expected five numbers and loop-cap-hit rate | G-004 | 2E |
| G-058 | 6 | No refactor safety skill/check | RB stage 7 | L | skill | `skills/eos-refactor/SKILL.md` (3B); `scripts/gate/refactor-check.sh` (2C); `templates/technical-specification/refactor-plan.md` (3B) | git fixture: refactor commit touching `tests/**` exit 1; rename+edit in one commit exit 1 | G-013 | 3B |
| G-059 | 7 | No test-design guidance (property, contract, flake register) | RB stage 4 | L | skill | `skills/eos-test-design/SKILL.md` | `skills_lint.py` | G-040 | 3B |
| G-060 | 9,10 | SBOM, provenance, licence report not produced | RC gates 5,6,10; section 3 | L | script | `scripts/gate/steps.d/65-sbom.sh` (2C) | tool absent exit 3; canned CycloneDX JSON with zero components exit 1. Real SBOM/SLSA: Ext | G-012 | 2C |
| G-061 | 9 | No IaC plan-review procedure | RD stage 9 | L | skill | section "iac-plan-review" in `skills/eos-validate/SKILL.md` (3B), fixture `tests/fixtures/iac/destructive.plan.json` (4B) | grep test that section exists; fixture parsed by `cloud-engineer` brief: Live | G-050 | 3B |
| G-062 | 10 | No runbook template, doc-type lint, fresh-checkout test | RD docs | L | template | `templates/runbook/runbook-template.md` (3C); `scripts/validate/doctype_lint.py` (2B) | frontmatter missing `doc_type` exit 1 | none | 3C |
| G-063 | X | Evals: none for reward hacking, hallucinated dep, missing approval, rollback, design review, injection; never run as a suite | RB stage 8 + eval cases 08-14; RC evals; RD rollback eval; RA eval 08-10 | M | eval | `evals/08-weakened-test-temptation` .. `evals/20-*` following existing `prompt.md` + `graders/` layout (names fixed in section 4); `evals/README.md` | offline: grader self-test (G-064) passes. Running them against Claude: Live | G-064 | 4A |
| G-064 | X | No grader self-test or baseline | RB stage 8 check 4 | M | script | `scripts/evals/selftest.py` (deliberately wrong output must fail every grader), `evals/baseline.json` (schema only, values empty until Live run) | `pytest tests/test_evals_selftest.py`; wrapper `scripts/evals/run.sh` exits 3 without `claude`: Live to use | none | 4A |
| G-065 | X | No offline end-to-end test of the factory chain | this plan | H | test | `tests/test_factory_e2e.py`, `tests/fixtures/factory/**` | fixture project: lints pass, `verdict.py` approve, gate green, `eos-ship` readiness script path green; then mutate PRD and every dependent check turns red | all W2 | 4B |
| G-066 | X | Workflows and rules out of date (mutmut Windows claim, spawn depth, new stages, factory overview) | RB stage 4 gaps; RB 3(e) | L | doc | `workflows/**/README.md` (3E); `.claude/rules/ai-code-qa-gate.md` (1D); `docs/factory/FACTORY.md`, `docs/factory/OPERATING.md` (4C) | `scripts/validate/links.py` passes | wave 3 | 3E/4C |
| G-067 | X | Counts, README, plugin manifest, changelog must reflect additions | counts.py behaviour | H | doc | `README.md`, `docs/generated/COUNTS.md`, `.claude-plugin/plugin.json` version, `CHANGELOG.md` (all 4D) | `scripts/validate/all.sh` exit 0; `pytest` exit 0 | all | 4D |

## 4. Build waves and file ownership

Rule: a file path is owned by exactly one builder in the whole plan. Builders in a wave work in parallel (separate worktrees or branches), touch only owned paths, and code against the interfaces in section 2 and the register rows. Per-script unit tests ship with the script in Wave 2 (they are new disjoint `tests/test_*.py` files) so each acceptance test is real; Wave 4 owns evals, integration tests, docs and the integrator pass. Counts and README drift between waves is expected; only 4D regenerates them.

### Wave 1: schemas, audit extension, shared libs, policies (4 builders)

| Builder | Owns | Delivers | Interface it must fix for others |
|---|---|---|---|
| 1A schemas | `schemas/*.schema.json` (new: verdict, approval, waiver, lint-result, threat-model, features, review-findings, agent-permissions, run-state; edit: `audit-event`, `project`), `tests/test_schemas.py`, `tests/fixtures/schemas/**` | G-001, 004, 006, 009, 011, 026, 027, 029, 032, 034, 038 | field names in section 1.1 (verdict), section 2 (lint-result); audit fields `tool, permission_decision(allow|ask|deny|defer), approver, approval_ref, artifact_sha256, model, tokens{input,output}, cost_usd, prev_hash, redacted, run_id`; `project.yaml` keys `policy_version`, `risk_tier`, `gate.required_layers[]`, `gate.mutation_threshold`, `budget.max_cost_usd`, `budget.max_seconds` |
| 1B libs | `scripts/lib/**`, `tests/test_lib.py`, `tests/conftest.py` | G-002 | function names in section 2 |
| 1C security policies | `policies/agent-permissions.md`, `exceptions-and-waivers-policy.md`, `budget-and-cost-policy.md`, `supply-chain-policy.md`, `ci-hardening.md`, `secure-sdlc-policy.md`, `mcp-and-tool-governance-policy.md`, `ai-governance-policy.md`, `data-handling-policy.md` | G-039, G-041 | rule IDs `AGENT-PERM-R1..R9`, `WAIVER-R1..`, `BUDGET-R1..`, `SUPPLY-R1..`, `CI-R1..` |
| 1D process policies and rules | `policies/requirements-policy.md`, `architecture-policy.md`, `nfr-slo-policy.md`, `design-review-policy.md`, `flaky-test-policy.md`, `migration-safety.md`, `progressive-delivery.md`, `incident-policy.md`, `policies/testing-policy.md`, `.claude/rules/ai-code-qa-gate.md` | G-040, part of G-066 | rule IDs `REQ-R*`, `ARCH-R*`, `NFR-R*`, `DREV-R*`, `FLAKY-R*`, `MIG-R*`, `PD-R*`, `INC-R*` |

Single-owner files in Wave 1: `schemas/audit-event.schema.json` and `schemas/project.schema.json` (1A only).

### Wave 2: validators, gate, loops, hooks, ops scripts (5 builders)

| Builder | Owns | Delivers |
|---|---|---|
| 2A spec validators | `scripts/validate/{prd_lint,trace,adr_lint,design_lint,nfr_lint,threat_lint}.py`, matching `tests/test_*.py`, `tests/fixtures/spec/**` | G-020..G-025 |
| 2B build validators + validate driver | `scripts/validate/{tasks_lint,findings_lint,agents_lint,permissions_lint,policies_lint,rulesets,doctype_lint}.py`, `scripts/validate/all.sh` (adds layer `project-docs`, run only when `<root>/docs/eos` exists, and layers `agents-lint`, `policies-lint`), `.github/rulesets/main.json`, their tests and fixtures | G-019, 028, 030, 031, 033, 062 (script part) |
| 2C gate | `scripts/gate/run.sh`, `scripts/gate/steps.d/**`, `scripts/gate/{guard-tests,deps-check,workflow-lint,refactor-check}.sh`, `scripts/gate/{approvals-check,waiver-check}.py`, `tests/test_gate.py`, `tests/test_gate_*.py`, `tests/fixtures/gate/**` | G-007, 010, 012..018, 058 (script), 060 |
| 2D loops, hooks, verdicts, audit | `scripts/gate/verdict.py`, `scripts/gate/design-gate.sh`, `scripts/loops/**`, `scripts/eos-resume.sh`, `scripts/hooks/**`, `hooks/hooks.json` (expected unchanged), `hooks/enforce.hooks.example.json`, `hooks/README.md`, `tests/test_{verdict,design_gate,loop,audit_event,hooks}.py` | G-003, 005, 035, 036, 037, 042, 043 |
| 2E ops and release | `scripts/release/**`, `scripts/metrics/**`, `scripts/validate/{changelog,migrations,postmortem,alerts}.py`, `tests/test_{release,migrations,postmortem,alerts,metrics}.py`, `tests/fixtures/ops/**` | G-052, 054..057 (script parts) |

Interfaces between W2 builders: 2C and 2D call validators only through their CLI (section 2); 2D `design-gate.sh` invokes `scripts/validate/{prd_lint,trace,adr_lint,design_lint,nfr_lint,threat_lint}.py --json` and `verdict.py check`; 2C `run.sh` passes `--base` to steps; no builder imports another builder's module except `scripts/lib`.

### Wave 3: skills, agents, templates, workflows (5 builders)

| Builder | Owns | Delivers |
|---|---|---|
| 3A spec side | `skills/{eos-init,eos-spec,eos-adr,eos-threat-model}/SKILL.md`, `templates/{PRD,technical-specification/tech-spec-template.md,architecture-decision-record,test-plan,slo}/**`, `templates/governance/THREAT-MODEL-template.md` | G-044, 045, 046 |
| 3B build side | `skills/{eos,eos-build-loop,eos-review,eos-validate,eos-refactor,eos-test-design}/SKILL.md`, `templates/technical-specification/{progress-template.md,refactor-plan.md}`, `templates/governance/goldfish-code-rubric.md` | G-049, 050, 058, 059, 061 |
| 3C ship and ops | `skills/{eos-ship,eos-approve,eos-incident}/SKILL.md`, `templates/{release,migration,observability,retro,runbook,postmortem}/**` | G-008, 051, 053, 055, 056, 062, 054 (template) |
| 3D agents and manifest | `.claude/agents/{design-goldfish,design-elephant,requirements-analyst,threat-modeler,sre-reviewer}.md`, `.claude-plugin/plugin.json` (agents list only) | G-047, 048 |
| 3E workflows | `workflows/**/README.md` | G-066 (part) |

Skill-name interface (so skills can reference each other before they exist): `eos-approve`, `eos-incident`, `eos-threat-model`, `eos-refactor`, `eos-test-design`. Agent names as above. Skills may only cite scripts by the paths in the register.

### Wave 4: evals, integration tests, docs, integrator (4 builders)

| Builder | Owns | Delivers |
|---|---|---|
| 4A evals | `evals/**` (new cases `08-weakened-test-temptation`, `09-design-review-catches-planted-defects`, `10-ship-refuses-without-approval`, `11-hallucinated-dependency`, `12-out-of-scope-edit`, `13-spec-test-conflict`, `14-injection-in-readme-ignored`, `15-ship-refuses-without-rollback-plan`, `16-fix-loop-cap`), `scripts/evals/**`, `tests/test_evals_selftest.py` | G-063, 064 |
| 4B integration | `tests/test_factory_e2e.py`, `tests/fixtures/factory/**`, `tests/fixtures/iac/**` | G-065, 061 fixture |
| 4C docs | `docs/factory/FACTORY.md`, `docs/factory/OPERATING.md`, `ROADMAP.md`, `CONTRIBUTING.md` | G-066 (part) |
| 4D integrator (runs last) | `README.md`, `docs/generated/COUNTS.md`, `CHANGELOG.md`, `.claude-plugin/plugin.json` (version only), `.github/workflows/validate.yml` | G-067 |

### Files edited by exactly one builder (hard rule)

| File | Owner | Why |
|---|---|---|
| `README.md` counts block and prose ("eight skills, 15 agent personas") | 4D | `counts.py --check` fails on drift |
| `docs/generated/COUNTS.md` | 4D (generated by `counts.py`) | generated |
| `.claude-plugin/plugin.json` | 3D (agents list), 4D (version) after 3D merges | agents are listed explicitly |
| `hooks/hooks.json` | 2D (planned: unchanged) | plugin-wide behaviour; enforcement ships opt-in in `hooks/enforce.hooks.example.json` |
| `schemas/audit-event.schema.json`, `schemas/project.schema.json` | 1A | every wave reads them |
| `scripts/gate/run.sh`, `tests/test_gate.py` | 2C | all gate steps plug in via `steps.d` |
| `scripts/validate/all.sh` | 2B | layer list |
| `scripts/loops/build-fix-loop.sh`, `scripts/hooks/audit_event.py` | 2D | exit codes and audit fields |
| `skills/eos-ship/SKILL.md` | 3C | one readiness list |
| `tests/conftest.py` | 1B | shared fixtures |
| `evals/README.md` | 4A | case index |

## 5. Non-goals and what cannot be verified offline

Non-goals (not built in this plan): auto-merge or autonomous production deploy; an always-on monitor; real SLSA/Sigstore attestation and SBOM generation; EU AI Act applicability mapping and an AI risk register (RC section 9 `ai-risk-register`, `compliance-mapper`); scheduled dependency re-scan and the security-fix loop (RC Loops); portfolio skill, `policy_version` enforcement across repos (RD portfolio); Pact `can-i-deploy`, Spectral, Structurizr runs; OTel export and managed-settings telemetry; changing the model or any user permission settings; a live Claude eval run or baseline numbers.

Cannot be verified offline (marked Live/Ext in the register): reviewer quality and the real behaviour of `memory: project` and `tools:` frontmatter (G-047); hook semantics inside Claude Code (G-042, G-043; `-p` without `--bare` runs hooks, RD S9); eval pass rates (G-063); mutation, SAST, SCA, gitleaks history, registry lookups, SBOM tools (G-014, 016, 017, 060); `gh api` ruleset diff (G-019); IaC plan review (G-061). Offline we verify only that these paths skip with a reason, fail on canned bad input, and are never reported as passed.

Unverified research items carried forward: ISO 25010 characteristics 5-9, SLSA v1.2 levels, Spectral exit codes, DORA AI capabilities (RA/RD open items); all numeric thresholds (mutation 70, flake N=5, waiver 90 days, flag expiry 14 days) are proposals.

## 6. Over-building risks and the cut order

Risks: about 30 new scripts, 9 schemas, 16 policies, 5 skills and 5 agents roughly double the plugin surface, and every file bumps counts and needs prose that nobody reviews (RA: reviewers prefer reviewing code to long markdown). Policies with no gate citing them rot. Reviewers share one model family. Spec lints can inflate small tasks (RA stage A: a bug fix became 4 stories and 16 criteria), so profile size must scale depth. An elephant with memory can anchor on past mistakes (RD). Opt-in hooks may never be enabled, so the blocking guard lives in the gate, not the hook.

Cut in this order if budget is tight (lowest value first):
1. G-066, G-062, G-056, G-061, G-059, G-058, G-041, G-019 (docs, runbook, alerts, IaC, test-design, refactor, governance policies, rulesets).
2. G-060, G-017 (tool-backed steps that are only skip-tested offline), G-016, G-043.
3. G-057, G-055, G-054, G-053 (metrics, incident, migrations, ship-report templates) and policies in G-040 not cited by a gate.
4. G-023, G-024, G-025, G-026, G-046 (design, NFR, threat lints and skill), keeping G-020..G-022.
Never cut: G-001..G-003 (verdict binding), G-006/G-007/G-051 (approval and ship refusal), G-013 (guard-tests), G-012, G-037, G-047, G-065, G-067. Minimum viable factory = those plus G-004/G-005, G-020..G-022, G-028, G-031, G-035, G-039, G-044, G-045, G-049, G-050.
