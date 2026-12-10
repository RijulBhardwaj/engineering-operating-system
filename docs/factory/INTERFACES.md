# EOS factory: interface contract (v1, binding for builders)

Companion to `GAP_REGISTER.md` v2. If this file and a register row disagree, this file wins; fix the row. Builders code only against what is written here and touch only the paths they own (register section 4). "Existing" means present in the repo today; do not re-implement it.

## 1. Shared python lib: extend `_common.py`, no new package

Existing scripts do `sys.path.insert(0, <own dir>)` then `from _common import ...` (`scripts/validate/*.py`). That stays. There is NO `scripts/lib/` and NO `from scripts...` import (`scripts/` has no `__init__.py`).

- Shared code lives in `scripts/validate/` (owner 1B): `_common.py` (extended), new `_artifact.py`, `_md.py`, `_git.py`. Scripts outside that dir (`scripts/gate`, `scripts/factory`, `scripts/release`, `scripts/metrics`, `scripts/hooks`) use exactly this header, (all sit one level below `scripts/`):
  `sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "validate"))` then `from _common import ...`. Tests do the same with `REPO / "scripts" / "validate"`.
- `_common.py` keeps `DEFAULT_ROOT`, `parser(description)`, `Report` (`ok`, `error`, `finish`), `rel`, `main` with unchanged behaviour and text output (existing tests must pass untouched). Additions, all backward compatible:
  - `parser(description, project=False)`: with `project=True`, `--root` defaults to the current directory (new project-facing tools) and `--docs DIR` (default `<root>/docs/eos`) and `--json` are added. Existing validators keep the repo default; `all.sh` always passes `--root "$ROOT"` explicitly, so the two defaults never meet.
  - `Report.finding(id, severity, path, line, message)` (severity `error|warn`); `Report.error(where, msg)` maps to finding id `E`. `Report.finish(json_out=False)`: text mode identical to today; JSON mode prints one `schemas/lint-result.schema.json` object `{tool, status: passed|failed|skipped, findings:[...]}`. `Report.skip(reason)` sets status skipped (exit 3, reason on stderr and in JSON).
  - Exit constants `EXIT_OK=0, EXIT_FAIL=1, EXIT_USAGE=2, EXIT_SKIPPED=3, EXIT_CAP_ITER=10, EXIT_REPEAT=11, EXIT_NO_PROGRESS=12, EXIT_WALL=13, EXIT_COST=14, EXIT_OSCILLATION=15`.
  - `load_thresholds(root)`: reads `<plugin>/policies/factory-thresholds.yaml`, overlays `thresholds:` from `<root>/docs/eos/project.yaml` (or `<root>/project.yaml`); returns a dict. Scripts never hard-code a threshold.
- `_artifact.py`: `normalize_bytes(b)` (CRLF to LF, nothing else), `sha256_bytes`, `sha256_file(path)` (normalised), `sha256_json(obj)` (sorted keys, compact separators, UTF-8).
- `_md.py`: `headings(text)`, `tables(text)`, `req_ids(text)` (`REQ-\d+`, `NFR-\d+`), `vague_terms(text)`. `_git.py`: `diff_files(base, root)`, `diff_text(base, root, paths=None)`, `head_commit(root)`.
- Schema checks reuse `jsonschema` as `scripts/validate/schemas.py` does; no new schema loader.

## 2. CLI conventions for every new script

Flags: `--root DIR`, `--docs DIR`, `--json`, `-h`. Exit codes: 0 pass, 1 findings/refusal, 2 usage error (for hook scripts under `scripts/hooks/` 2 means "block" per Claude Code hooks; intentional and documented in `hooks/README.md`), 3 skipped (external tool missing; never counted as passed), 10-15 loops (section 1 constants). Bash scripts print `-h` from their header comment like existing ones. Stdout is the report (text, or JSON with `--json`); diagnostics go to stderr. All paths in output are relative to `--root`.

## 3. New scripts at a glance (flags beyond section 2)

| Script (owner) | Flags | stdin / stdout | Exit |
|---|---|---|---|
| `scripts/validate/prd_lint.py` (2A) | `--prd FILE` (default `<docs>/PRD.md`) | out: lint-result | 0/1/2 |
| `trace.py` (2A) | `--prd --design --test-plan [--tasks FILE]` | lint-result | 0/1/2 |
| `adr_lint.py`, `design_lint.py`, `nfr_lint.py`, `threat_lint.py` (2A) | `--file F` or default under `<docs>` (`adr/ADR-*.md`, `design.md`, `PRD.md`, `threat-model.md`) | lint-result | 0/1/2 |
| `tasks_lint.py` (2B) | `--features FILE` (default `<docs>/features.json`), `--prd FILE`, `--frozen-from REF` | lint-result | 0/1/2 |
| `findings_lint.py` (2B) | `--findings FILE --base REF` | lint-result | 0/1/2 |
| `agents_lint.py` (2B) | `[--require-readonly NAMES]`; scope in section 8 | lint-result | 0/1/2 |
| `permissions_lint.py`, `policies_lint.py`, `rulesets.py` (2B) | `--root` only; `rulesets.py --live` uses `gh api`, exit 3 without `gh` | lint-result | 0/1/2/3 |
| `scripts/gate/approvals-check.py` (2C) | `--scope S --commit SHA [--approvals FILE]`; also fails while any escalation is open | text/JSON | 0/1/2 |
| `scripts/gate/approve.py` (2C) | `write --who W --what PATH --scope S --commit SHA` (sole writer of `docs/eos/security/approvals.jsonl`, called only by skill `eos-approve`) | prints record | 0/1/2 |
| `scripts/gate/waiver-check.py` (2C) | `--today YYYY-MM-DD [--waivers FILE]` (default `docs/eos/security/waivers.jsonl`) | lint-result | 0/1/2 |
| `scripts/gate/{guard-tests,deps-check,workflow-lint,refactor-check}.sh` (2C) | `--base REF`; `guard-tests.sh [--features FILE --task ID] [--task-files GLOB]`; `workflow-lint.sh [--waivers FILE]` | text; JSON via `--json` | 0/1/2/3 |
| `scripts/gate/verdict.py` (2D) | section 5 | section 5 | section 5 |
| `scripts/gate/design-gate.sh` (2D) | `--profile lite|standard|strict` (default from project.yaml, section 8), `--no-verdict` (lints only) | text | 0/1/2/10 |
| `scripts/loops/spec-review-loop.sh` (2D) | `--artifact P --max-rounds 3`; one round per call, state in `docs/eos/.spec-loop.state` | text | 0, 1 continue, 10 cap |
| `scripts/loops/build-fix-loop.sh` (2D) | existing flags plus `--max-seconds N`, `--max-cost USD`, `--run-id ID`; `--reset` emits audit `loop_reset` | existing | existing 0/1/2/10/11/12; new 13 wall, 14 cost, 15 oscillation (any earlier fingerprint seen) |
| `scripts/hooks/audit_event.py` (2D) | adds `--verify FILE`, all new fields (section 7) | event line | `--verify`: 0 ok, 1 broken chain naming the line |
| `scripts/hooks/{pretool_guard,config_change,stop_gate,subagent_stop}.py` (2D) | stdin = Claude hook JSON; opt-in via `hooks/enforce.hooks.example.json` | stderr reason | 0 allow, 2 block |
| `scripts/factory/run.py`, `escalate.py` (2F) | section 6 | section 6 | section 6 |
| `scripts/eos-resume.sh` (2F) | `[project-dir]`; thin wrapper over `run.py resume` | next step | 0, 1 tree changed |
| `scripts/release/{bump-check,flag-audit,ship-check}.sh` (2E) | `ship-check.sh [--root] [--commit SHA] [--json]`: runs each readiness line of `skills/eos-ship` (approvals-check ship, `verdict.py check` for design + code, waiver-check, escalations, bump-check, gate-report overall passed, rollback section in ship-report if present) | lint-result style list, one line per check | 0 all pass, 1 any fail |
| `scripts/validate/{changelog,migrations,postmortem,alerts}.py`, `scripts/metrics/{dora,factory}.py` (2E) | `--root`; metrics `--since DATE --audit-dir DIR` | JSON | 0/1/2 |
| `scripts/evals/{selftest.py,run.sh}` (4A) | `run.sh` exit 3 without `claude` | | 0/1/3 |

Fixtures that encode third-party tool output (gitleaks, mutmut, osv, syft, CycloneDX) are labelled `format unverified` in the fixture dir README; they test parsing of the builder's assumed format only.

## 4. Gate: step config, project-local steps, `run.sh` compatibility

`run.sh [project-dir] [--report FILE] [--base REF] [--quick]` (positional dir stays; `--base` default `origin/HEAD` else `HEAD~1`; `--quick` = layers `lint,tests,guard` only). Overall exit: 0 when nothing failed and no required layer skipped; 1 otherwise; 2 usage. A skipped non-required layer returns overall 0 exactly as today. A step's exit 3 is recorded as `skipped` and never leaves `run.sh`. Report keeps `schema_version: 1` and existing fields; adds `base_ref`, `config_hash` (sha256_json of the `gate:` block plus ordered step names), `required_layers`, and per step `layer`. Existing `tests/test_gate.py` cases pass unchanged.

`project.yaml` (schema by 1A, all optional):
```
gate:
  required_layers: [lint, tests, secrets]     # a skipped layer in this list is a failure
  commands: {test: "pytest -q", lint: "ruff check .", mutation: "mutmut run"}   # bash -c in project dir
  steps_dir: .eos/steps.d                     # project-local steps, default shown
  dep_allowlist: .eos/dep-allowlist.txt       # one package name per line; offline deps-check
  mutation_threshold: 70
thresholds: {flake_runs: 5}                   # overrides policies/factory-thresholds.yaml
policy_version: 1
risk_tier: low|med|high       # with size: small|medium|large selects the profile (section 8)
budget: {max_cost_usd: 5, max_seconds: 3600}
```
Steps: executable `NN-<layer>.sh`, layer = text after `NN-` (`10-gate-integrity`, `20-guard`, `30-deps`, `40-red-green`, `41-flake`, `50-mutation`, `60-types`, `61-sast`, `62-sca`, `63-history-secrets`, `64-licence`, `65-sbom`). Loaded from plugin `scripts/gate/steps.d/` then project `$EOS_PROJECT_DIR/<steps_dir>` (the plugin dir is read-only when installed); a project step whose file name equals a plugin step is an error (exit 2), so project steps add, never shadow. Env in: `EOS_PROJECT_DIR`, `EOS_BASE_REF`, `EOS_STEP_OUT` (write `{status, detail}`), `EOS_FEATURES` (path to `features.json` if present), `EOS_CMD_TEST|LINT|MUTATION` (from `gate.commands`), `EOS_THRESHOLDS` (path to merged thresholds JSON). Exit 0 passed, 1 failed, 3 skipped.
Task files: `guard-tests.sh` reads `features.json` itself (`--features FILE --task ID`: allowed files = task `files[]`; `touches_tests: true` exempts test edits); `--task-files GLOB` is a manual override. Nothing else converts.
Gate integrity (`10-gate-integrity.sh`, G-018): fails if `git diff BASE` touches `.eos/**`, `.github/workflows/**`, `scripts/gate/**` or linter configs unless `approvals.jsonl` holds a record with `scope: gate-change` and `artifact_sha256` = `sha256_bytes` of that diff (normalised). That record is the "flag"; there is no CLI flag.

## 5. `verdict.py`: write, check, forgery resistance

Files: `docs/eos/verdicts/<artifact-slug>.<role>.<round>.json`, schema `schemas/verdict.schema.json` (1A). Roles: `goldfish`, `elephant`.

`verdict.py write --artifact P --role R --rubric P [--context P ...] [--audit-dir DIR] [--round N]` reads the reviewer's reply text on stdin (a JSON object `{verdict: APPROVED|REVISE|REJECTED, findings:[{id,severity,check_id,evidence,status}]}` possibly wrapped in prose; the first top-level JSON object is taken). There is NO `--author`, `--reviewer`, `--hash` or `--agent` argument. Fields it computes itself:
- `artifact_sha256` (normalised), `rubric_sha256`, `reply_sha256` (sha256 of stdin bytes), `round` (previous max + 1 per artifact+role), `created_at`.
- `inputs[]` = `{path, sha256}` of `--context` files. Allowed hashed input classes only: `PRD.md`, `docs/eos/adr/ADR-*.md` with `Status: Accepted`, `docs/eos/glossary.md`. `write` exits 2 for any path under `verdicts/`, `build-log.md`, `.claude/agent-memory/`, or any other class. This removes the circular staleness: writing a goldfish verdict or appending to the build log never stales an elephant verdict. Goldfish `inputs[]` is always empty.
- `attestation`: `write` looks in `--audit-dir` (default `observability/audit`) for a `subagent_stop` event whose `reply_sha256` equals the stdin hash (written by `scripts/hooks/subagent_stop.py`, hash-chained). Found: `reviewer_agent` = event `agent_type`, `reviewer_id` = event `agent_id`, `author` = event `parent_session_id`, `audit_ref` = event chain hash, `attestation: "audit"`. Not found: `reviewer_agent`/`author` come from env `EOS_REVIEWER_AGENT`/`EOS_SESSION_ID` and `attestation: "self-asserted"`. Role-to-agent map is in `scripts/factory/stages.yaml`; an agent type not mapped to the role exits 1 `WRONG_AGENT`.
- Elephant only: `memory_sha256` of `.claude/agent-memory/<agent>/MEMORY.md` if present; informational, never checked (memory is unversioned, so elephant verdicts are not reproducible; stated in honest limits).

`verdict.py check --artifact P --require goldfish,elephant [--min-attestation audit] [--json]`: recomputes `artifact_sha256` and every `inputs[]` hash; takes the newest round per role. Exit 1 with one of `STALE`, `MISSING`, `NOT_APPROVED`, `SELF_REVIEW` (`reviewer_id == author`), `WRONG_AGENT`, `UNATTESTED` (only with `--min-attestation audit`; default for `risk_tier: high`), `CHAIN_BROKEN` (the `audit_ref` event no longer verifies with `audit_event.py --verify`). Also exit 10 `ROUNDS_EXCEEDED` when 3 non-APPROVED rounds exist for a role. Exit 0 otherwise. `verdict.py render --artifact P` prints the human view; skill `eos-spec` redirects it to `docs/eos/goldfish-review.md`, which is generated and no longer a source (`eos-status.sh` stage 3 keeps working). `verdict.py list --artifact P` prints rounds.

Honest limits (copy into register section 1.1): verdicts are tamper-evident, not tamper-proof. An author session that controls its own audit directory and env can fabricate a "self-asserted" verdict and, with effort, a chained "audit" one; the mitigations are (a) the audit chain plus the git history of `docs/eos/verdicts/` and the audit log make rewriting visible in the PR diff, (b) `UNATTESTED` is blocking for high risk, (c) human approval at ship (`approvals-check.py`, `docs/eos/security/approvals.jsonl` covered by `.github/CODEOWNERS`, 4D) is the root of trust. SubagentStop payload fields are Live-unverified (open question).

## 6. Run state, factory runner, escalation

`docs/eos/run-state.json` (`schemas/run-state.schema.json`, 1A): `{schema_version:1, run_id, lane: feature|fix, profile: lite|standard|strict, stage: 1..12, stage_status: pending|in_progress|passed|escalated, iteration, tree_sha256, commit, caps:{max_rounds:3, max_iterations:5, max_seconds, max_cost_usd}, stages:{"<id>":{status: pending|in_progress|passed|skipped_by_lane|escalated, entered_at, exited_at, rounds, evidence:[paths], last_exit}}, open_escalations:int, history:[{at, from, to, reason}], started_at, updated_at}`. `tree_sha256` = hash of tracked files excluding `docs/eos/run-state.json`, `observability/**`, `gate-report.json`. `run_id` = `run-<UTC yyyymmddThhmmss>-<6 hex>`; exported as `EOS_RUN_ID` to loops and audit events. Only `run.py` writes this file.

`docs/eos/escalations.jsonl` (`schemas/escalation.schema.json`, 1A, append-only): `{id: ESC-n, run_id, stage, reason: loop_cap|repeat_failure|no_progress|wall_clock|cost|oscillation|review_rounds|manual, detail, opened_at, status: open|resolved, resolved_at?, approval_ref?}`. A resolution is a second line with the same `id`, `status: resolved` and `approval_ref` naming an `approvals.jsonl` record with `scope: escalation:<id>` (human, via `eos-approve`). An id is open if its last line is `open`. Open escalations block: `run.py advance`, `approvals-check.py --scope ship`, `ship-check.sh`. `escalate.py --stage N --reason R --detail T` is called by the loop scripts and `spec-review-loop.sh` on exits 10-15 and by `run.py` when a stage reaches `max_rounds`; it also emits audit `escalation_open` and prints the id.

Runner `scripts/factory/run.py` (owner 2F; config `scripts/factory/stages.yaml`, same owner). Subcommands (all accept `--root --docs --json`):
- `init [--lane feature|fix] [--profile P]`: create run-state (exit 1 if one exists).
- `status`: stage, status, next action (skill/agent/script from the table), open escalations. Exit 0.
- `enter --stage N`: entry criteria = stage N-1 (or its lane predecessor) `passed` in state AND its exit commands still pass now (freshness). Exit 1 with the failing command if not.
- `check [--stage N]`: run the stage's exit commands (below); no state change. 0 all pass, 1 any fail.
- `advance`: `check`, then require zero open escalations, then mark passed and set the next stage `in_progress`. Exit 1 refuses and writes nothing.
- `resume`: recompute `tree_sha256`; in-progress stage with a different saved hash exits 1 (`TREE_CHANGED`, names the stage), otherwise prints the next step. Covers all 12 stages.
- `escalate`/`resolve --id ESC-n`: wrappers; `resolve` requires the approval record.
- `walk --walk FILE --dry-run [--workdir DIR] [--keep]`: section 9. `--dry-run` never starts `claude`, never touches the network; stages that need an LLM or a human consume recorded files.

Stages (ids match `scripts/eos-status.sh`; register section 1 merges 2-3 and 5-6). "Runs" = what the orchestrating session invokes; the runner only checks exit commands and records state. `risk` = human approval points in bold.

| # | Stage | Runs (skill / agent / script) | Entry | Exit commands (all exit 0) |
|---|---|---|---|---|
| 1 | requirements | `eos-init`; agent `prd-goldfish` (PRD goldfish) | run initialised | `prd_lint.py`; `verdict.py check --artifact PRD.md --require goldfish` |
| 2 | design | `eos-spec` | 1 passed | `design-gate.sh --profile P --no-verdict` |
| 3 | design review | `spec-review-loop.sh`; agents `design-goldfish`, `design-elephant` | 2 passed | `design-gate.sh --profile P` (lints plus `verdict.py check --require goldfish,elephant`) |
| 4 | ADR | `eos-adr`; `design-goldfish` on the ADR; **human accept (`adr:<n>`)** | 3 passed | `adr_lint.py`; `approvals-check.py --scope adr:<n>` per accepted ADR |
| 5 | tasks | `eos-build-loop` (planning part) writes `features.json` | 4 passed | `tasks_lint.py`; `trace.py --tasks` |
| 6 | build | `eos-build-loop`; `build-fix-loop.sh --cmd "gate/run.sh --quick"` | 5 passed | `guard-tests.sh --features`; `run.sh --quick` |
| 7 | QA gate | `scripts/gate/run.sh --base REF` | 6 passed | report `overall: passed`, no required layer skipped (`run.sh` exit 0) |
| 8 | review | `eos-review` personas; agent `code-goldfish`; `design-elephant` pass | 7 passed | `findings_lint.py`; `verdict.py check --artifact review-findings.md --require goldfish` |
| 9 | validate | `eos-validate`; agent `plan-goldfish` for IaC/perf plans | 8 passed | `validation.md` exists; `waiver-check.py` |
| 10 | ship | `eos-ship`; `eos-approve`; **human approval (`ship`, bound to commit SHA)** | 9 passed | `ship-check.sh --commit approved` |
| 11 | monitor | `eos-ship` monitor section, `eos-incident` | 10 passed | `postmortem.py` if a postmortem exists, else ship-report states no incident |
| 12 | retro | `scripts/metrics/dora.py` | 11 passed | `retro.md` exists; `dora.py` exit 0 |

Fix lane (`--lane fix`): stages 1-4 become `skipped_by_lane` unless `features.json` task has `needs_adr: true` (then 4 runs); 5 holds a single task with `touches_tests: true`; 6-8 and 10 run; 9, 11, 12 optional (`skipped_by_lane`, reason recorded). Brownfield onboarding is a non-goal.
Caps (from thresholds, overridable per run in `caps`): 3 review rounds, 5 build iterations, `max_seconds`, `max_cost_usd`. Cost source: sum of `cost_usd` over audit events with the same `run_id`. Human approval points are exactly: ADR accept, ship, `gate-change`, escalation resolve, waiver `approver`, permission-config change (hook `config_change.py`).

## 7. Audit event extension (`schemas/audit-event.schema.json`, additive only)

`required` and the `status` enum are unchanged and the schema stays open (no `additionalProperties: false`), so existing events stay valid. New optional properties: `tool` (string), `permission_decision` (`allow|ask|deny|defer`), `approver`, `approval_ref`, `artifact_path`, `artifact_sha256`, `reply_sha256`, `model`, `tokens` (`{input:int, output:int}`), `cost_usd` (number, minimum 0), `prev_hash` (64 hex), `redacted` (bool), `run_id`, `stage` (1-12), `agent_id`, `agent_type`, `parent_session_id`, `escalation_id`. New `event_type` values (free string, listed for builders): `subagent_stop`, `verdict_written`, `stage_enter`, `stage_exit`, `escalation_open`, `escalation_resolved`, `loop_reset`.
Hash chain: per file, `prev_hash` = sha256 of the previous line's raw bytes (first line: 64 zeros); `audit_event.py` takes a `flock`, reads the last line, writes the field. Lines without `prev_hash` are accepted by `--verify` only before the first chained line.

## 8. Counts policy, lint layers, profiles

Counts. Builders never edit `README.md` counts block or `docs/generated/COUNTS.md`. Builder branches are named `factory/b-<id>`; their acceptance runs `pytest --deselect tests/test_links_counts_vendored.py::test_counts_real_repo_in_sync` and `all.sh --skip counts` (2B adds `--skip LAYER[,LAYER]`; before that, W1 builders run the individual validators). CI (4D edits `validate.yml`): the `counts` job and that pytest are skipped when `github.head_ref` starts with `factory/b-`; everything runs on `factory/w1..w4` and the final PR. Each wave ends with one integrator step (W1I, W2I, W3I, W4 = 4D): merge the wave's builder branches into `factory/w<N>`, run `scripts/validate/counts.py` (write mode), commit only the counts block and `COUNTS.md`, then require full `pytest` and `all.sh` exit 0 before the next wave starts. Prose such as "eight skills, 15 agent personas" is not covered by `counts.py --check`; 4D fixes it and adds `tests/test_repo_integrity.py` asserting README prose numbers equal `COUNTS.md`.
Lint layers enter `all.sh` only when existing files conform. Policies: all 9 existing policies lack `<POLICY>-R<n>` IDs. Owners: 1C rewrites `agent-permissions`, `security-policy`, `dependency-policy`, `data-retention`, `skill-installation-policy`; 1D rewrites `branch-protection`, `commit-policy`, `documentation-policy`, `testing-policy`. Each must have at least one `-R<n>` line (rule text may be the existing sentence); W1I checks with `tests/test_policy_ids.py` (1D) before W2 starts, so `policies-lint` (2B) lands on conforming files. Agents: the 15 existing agents have no frontmatter. `agents_lint.py` checks frontmatter only for files that have it, `--require-readonly` names, and that every `.claude/agents/*.md` is listed in `plugin.json`; the 15 legacy agents are exempt from frontmatter checks via `legacy_agents` in `policies/factory-thresholds.yaml` (converting them is a non-goal). `permissions_lint.py` scans `.claude/settings*.json` and `hooks/*.json` that exist. `project-docs` layer runs only when `<root>/docs/eos` exists.
Thresholds file `policies/factory-thresholds.yaml` (1C, not counted by `counts.py`): `mutation_threshold: 70`, `flake_runs: 5`, `waiver_max_days: 90`, `flag_expiry_days: 14`, `review_max_rounds: 3`, `loop_max_iterations: 5`, `max_seconds: 3600`, `loop_max_seconds: 1800`, `max_cost_usd: 5`, `legacy_agents: [...]`, `profiles:` below.
Profiles: `strict` if `risk_tier: high`; `lite` if `size: small` and `risk_tier: low`; else `standard`. `lite` skips `design_lint`, `nfr_lint`, `threat_lint`, mutation; `standard` runs all lints, mutation advisory; `strict` also requires `--min-attestation audit` and mutation. `design-gate.sh` and `run.sh` read the profile from project.yaml unless `--profile` is given.

## 9. Worked example and dry-run walk

`examples/factory-demo/` (owner 4B; does not modify `examples/sample-app`, whose seeded bug tests rely on):
```
README.md              how to replay; says reviewer replies are recorded canned text, not live LLM output
request.md             the user's request: "add median() to stats and fix the seeded bug"
walk.json              ordered steps: {stage, copy:[recorded -> project path], reply:{role: file}, approve:{scope, who}, run:[cmd]}
recorded/replies/*.json        reviewer replies fed to verdict.py write
recorded/audit/*.jsonl         hash-chained subagent_stop events matching those replies
recorded/approvals/*.json      human approvals (ADR-0001, ship at the final commit)
recorded/patches/fix.patch     copy of the sample-app fix
project/               post-ship state: sample app + full docs/eos (PRD, design, ADR, features.json, verdicts, build-log, gate-report.json, review-findings, validation, ship-report, retro, run-state.json, escalations.jsonl with one resolved escalation)
```
`run.py walk --walk examples/factory-demo/walk.json --dry-run` copies `examples/sample-app` to a temp dir, then for each stage places recorded artifacts, runs the real stage exit commands (lints, `verdict.py write` from recorded replies, `run.sh`, `ship-check.sh`) and `advance`, writes `walk-result.json` (per stage exit codes), and exits 0 only if every stage passes. `tests/test_factory_demo.py` (4B) asserts: (1) every lint, `approvals-check.py --scope ship`, `ship-check.sh` exit 0 on `project/`; (2) the walk exits 0 and ends at stage 12 passed; (3) the register G-065 mutations. This tree doubles as the e2e fixture, so `tests/fixtures/factory/**` holds only negative variants copied from it.

## Wave 2 as built (appendix)

Where this appendix and the sections above differ, the scripts follow this appendix. Authoritative per-script usage is each script's header comment or `--help`.

Scripts and flags
- All project-facing tools take `--root` (default: current directory), `--docs` (default `<root>/docs/eos`) and `--json` (lint-result on stdout). Exit 0 pass, 1 findings, 2 usage; exit 3 means skipped and is never a pass anywhere.
- `prd_lint.py` takes `--prd`; `adr_lint.py`, `design_lint.py`, `threat_lint.py` take `--file`; `nfr_lint.py` takes `--file` (PRD) and `--slo` (default `<docs>/slo.md` when present). `trace.py` takes `--prd --design --test-plan --tasks`. `tasks_lint.py` takes `--features --prd --frozen-from`.
- `design-gate.sh [--profile P] [--no-verdict] [--root] [--docs]`: lint-only with `--no-verdict` (stage 2), exit 10 when verdict rounds are exceeded. A missing lint script is a failure, not a pass.
- `guard-tests.sh --base REF [--root] [--features FILE --task ID] [--task-files GLOB]`: exit 3 without a resolvable base. `run.py` supplies `{base}` (origin/HEAD, else HEAD~1, else the unresolvable word NONE, which fails closed).
- `gate/run.sh DIR [--report F] [--base REF] [--quick]`: the report gained `base_ref`, `config_hash`, `required_layers`, `profile` and a `layer` per step; the earlier fields are unchanged, so older consumers keep working. Plug-in steps live in `scripts/gate/steps.d/NN-<layer>.sh`; a skipped step exits 3 and is recorded `skipped` with a reason.
- `approve.py write --who --what --scope --commit` refuses a commit that is not HEAD. `approvals-check.py --scope S --commit SHA` accepts a prefix match either way; scope `ship` also fails on an open escalation.
- `verdict.py write` reads the reviewer reply on stdin and takes no author, reviewer or hash flags; identity comes from the audit log (`subagent_stop` event with matching `reply_sha256`) or, self-asserted, from `EOS_REVIEWER_AGENT`, `EOS_REVIEWER_ID`, `EOS_SESSION_ID`. Also `check --max-rounds`, `render`, `list`.
- `escalate.py --stage N --reason R --detail T [--run-id]` and `escalate.py resolve --id ESC-n`; reasons: loop_cap, repeat_failure, no_progress, wall_clock, cost, oscillation, review_rounds, manual.
- `run.py` subcommands: init, status, enter, check, advance, resume, caps, escalate, resolve, walk (`--walk FILE --dry-run [--workdir] [--keep]`). `scripts/factory/stages.yaml` is the stage table; its exit entries are cmd, exists, contains, json_prefix, for_each_adr, branch.
- `build-fix-loop.sh` gained exits 11 to 15 (same fingerprint, no tree change, wall clock, cost, oscillation) and flags `--state-file --reset --max-seconds --max-cost --run-id`. `spec-review-loop.sh` keeps `<docs>/.spec-loop.state`.
- `release/`: `bump-check.sh`, `flag-audit.sh`, `ship-check.sh [--root --commit --today --json]`. `metrics/dora.py` and `metrics/factory.py` print JSON. `validate/`: `migrations.py`, `postmortem.py`, `alerts.py`, `changelog.py`, `findings_lint.py`, `rulesets.py`, `agents_lint.py`, `policies_lint.py`, `permissions_lint.py`.
- `all.sh` layers: schemas, skills-lint, links, counts, vendored, shell, agents-lint, policies-lint, permissions-lint, rulesets, project-docs; `--skip LAYER[,LAYER]`. `project-docs` runs each spec lint only when its input exists under `docs/eos` (prd_lint, tasks_lint, design_lint, nfr_lint, threat_lint, adr_lint, trace) and reports SKIP when none can run.

Environment variables
- `EOS_PYTHON` interpreter; `EOS_RUN_ID` run id for audit events and the loop cost sum; `EOS_AUDIT_DIR` audit directory.
- `EOS_GATE_DIR` (ship-check: where approvals-check, verdict and waiver-check are found), `EOS_LINT_DIR` (design-gate: lint directory), `EOS_ESCALATE` (loops: escalation command). All three exist so tests can substitute stubs; the defaults are the real scripts.
- `EOS_REVIEWER_AGENT`, `EOS_REVIEWER_ID`, `EOS_SESSION_ID` (verdict identity, above). Plug-in gate steps receive `EOS_PROJECT_DIR`, `EOS_BASE_REF`, `EOS_STEP_OUT`, `EOS_PLUGIN_DIR`.

File formats invented in Wave 2 (all proposals)
- `docs/eos/flags.json`: JSON list of `{name, owner, expires, removal_task, default (off), created}`; read by `flag-audit.sh` (default must be off; expiry window from threshold `flag_expiry_days`).
- Migration header comments in `*.sql`: `-- phase: expand|migrate|contract`, `-- rollback:` or `-- forward-fix:`, `-- contract-by: YYYY-MM-DD`, `-- expands: <file>`, `-- verify: <query>`. Checked by `migrations.py`.
- Postmortem field lines (`**Key:** v`, `- Key: v` or `Key: v`): Detected, Mitigated, Resolved, Trigger, Author, Reviewer, optional Release; sections Summary, Timeline, Root cause, Impact, Action items. Checked by `postmortem.py`; `dora.py` reads Release, Detected and Resolved.
- `docs/eos/slo.md`: SLI table plus an "Error budget" section with Owner, Authors, Reviewers, Approvers lines. Checked by `nfr_lint.py`.
- `ui:` field in `project.yaml`: accessibility and usability NFR coverage is required only when it is set and not `none`.
- `docs/eos/.spec-loop.state` (round counter and last artifact hash) and `docs/eos/run-state.json` (written only by `run.py`).
- `docs/eos/ship-report.md` needs a "Rollback plan" section with command, trigger and owner lines (`ship-check.sh`).

## Wave 3 as built

Skills added or rewritten: `eos-init`, `eos-spec`, `eos-adr`, `eos-threat-model`, `eos-test-design` (spec side); `eos-build-loop`, `eos-review`, `eos-refactor`, `eos-validate` (build side); `eos-ship`, `eos-approve`, `eos-incident` (ship and ops). Skills call the Wave 1 and 2 scripts (`design-gate.sh`, `verdict.py`, `guard-tests.sh`, `approvals-check.py`, `ship-check.sh`, `escalate.py`, `postmortem.py`) rather than describing checks in prose.

Agents: reviewer personas are read-only files under `.claude/agents/` (`code-goldfish`, `design-goldfish`, `plan-goldfish`, `design-elephant`, `threat-modeler`, `sre-reviewer`, among others) and every one is listed in `.claude-plugin/plugin.json`. `tests/test_integration_w3.py` asserts that each agent named in a SKILL.md or in `stages.yaml` exists and is listed.

Templates (all validated by the matching lint in tests): `templates/PRD`, `architecture-decision-record`, `technical-specification`, `test-plan`, `release` (changelog, release notes, ship report), `migration`, `observability` (SLO, error budget policy, alert rules), `runbook`, `retro`, `postmortem`, `setup-and-run`, `governance`.

Decisions made in the integration pass
- Postmortem path: the current incident is `docs/eos/postmortem.md`. Stage 11 runs `validate/postmortem.py --root {root} --file {docs}/postmortem.md` when that file exists, else it requires "no incident" in `ship-report.md`. Earlier postmortems may be kept under `docs/eos/postmortems/` (read by `dora.py` and by the INC-R8 repeat-cause check); `postmortem.py` without `--file` still scans that directory.
- Verdict roles: `verdict.py` accepts `goldfish`, `elephant`, `threat`, `sre`. `stages.yaml` `role_agents` maps `threat` to `threat-modeler` and `sre` to `sre-reviewer`; `schemas/verdict.schema.json` `reviewer_role` lists all four. Only goldfish refuses `--context`. `verdict.py check --require` accepts the new roles. `eos-threat-model` writes the threat model verdict with `--role threat --rubric policies/secure-sdlc-policy.md --context docs/eos/design.md`.
- Ship approval binding: the approval stores the commit and the sha256 of `ship-report.md`. Committing `approvals.jsonl` moves HEAD, so `ship-check.sh --commit <approved sha>` is the documented rerun. Post-deploy evidence goes in `docs/eos/verification.md` (unbound); editing `ship-report.md` after approval fails with STALE. The "no incident" line at the end of monitoring voids the approval by design; a new release needs a new approval. `stages.yaml` stages 4 and 10 now use `--commit approved` (integration wave): `approvals-check.py` and `ship-check.sh` take the commit from the newest record for the scope and accept it while it is HEAD or an ancestor and only approval-flow files, observability or documents under the docs dir changed since; the artifact hash check still applies.
- Rubric: `verdict.py write` still requires `--rubric`; skills pass a policy file (design: `design-review-policy.md`, threat: `secure-sdlc-policy.md`).

Invented formats (proposals): postmortem and ship-report section names as in the templates; skill step numbering in `eos-ship` (steps 1 to 11 across stages 10 and 11).

Not verified: no live subagent run; verdict attestation in tests is `self-asserted` via environment variables, never `audit`.
