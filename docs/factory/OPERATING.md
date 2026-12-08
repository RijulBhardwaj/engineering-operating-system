# Operating the factory

How to install the plugin, run a first change through the stages, handle the recurring situations, and set up CI. Overview and stage map: [FACTORY.md](FACTORY.md). What has and has not been run: [LIMITATIONS.md](LIMITATIONS.md).

Conventions used below. `$EOS` is the plugin directory: `${CLAUDE_PLUGIN_ROOT}` inside a skill, or your clone of this repository when you run scripts by hand. Commands run from the project root. Every script prints `-h`; the usage text in the script header is authoritative over this page. Exit codes: 0 pass, 1 findings or refusal, 2 usage, 3 skipped (never a pass), 10 to 15 loop caps.

## Install

Requirements: Claude Code, git, `python3` with PyYAML and jsonschema (`python3 -m pip install -r tests/requirements.txt` in the plugin repo; set `EOS_PYTHON` to use a virtualenv interpreter). Optional external tools make some gate layers real instead of skipped: `gitleaks`, `mutmut`, `syft`, a type checker, an SCA tool. See the gate output for which ones a layer looked for.

```text
/plugin marketplace add RijulBhardwaj/engineering-operating-system
/plugin install engineering-os@eos
```

Skills then run as `/engineering-os:<skill>`. Check the install from a clone of the plugin repository:

```bash
bash scripts/validate/all.sh --skip counts
```

Every layer should print PASS or SKIP. `counts` is skipped here because it compares the README to the filesystem and only matters when you change the plugin itself.

## First run

1. In the project, start with `/engineering-os:eos`. It reads `docs/eos/` and names the next skill. It changes nothing.
2. Run `/engineering-os:eos-init "<what you want>"`. It reads the repository, asks at most a few batches of questions, writes `docs/eos/PRD.md` and `docs/eos/project.yaml`, lints the PRD, and dispatches the `requirements-analyst` reviewer.
3. Create the run record: `python3 $EOS/scripts/factory/run.py init` (add `--lane fix` for a bug fix or small change, `--profile lite|standard|strict` to override the derived profile). It exits 1 if a run already exists.
4. Look at where you are: `python3 $EOS/scripts/factory/run.py status`. It prints the stage, its status, the next action from the stage table and any open escalations.
5. Work the stage with the skill it names. When the stage is done, `run.py check` runs the exit commands without changing state, and `run.py advance` runs them again, requires zero open escalations, marks the stage passed and starts the next one. `advance` refuses and writes nothing if any command fails.
6. Continue through the skills: `eos-spec`, `eos-adr`, `eos-build-loop`, `eos-review`, `eos-validate`, `eos-ship`. Skills call the scripts; do not substitute prose for a script result.

The runner records state and checks exit commands. It does not start the skills or agents; the orchestrating session does.

To see the whole chain offline before using it on real work, replay the recorded example: `python3 $EOS/scripts/factory/run.py walk --walk examples/factory-demo/walk.json --dry-run` ([README](../../examples/factory-demo/README.md)). It uses recorded reviewer replies, not a live model.

## Daily procedures

Check state before work and after any interruption:

```bash
python3 $EOS/scripts/factory/run.py status
python3 $EOS/scripts/factory/run.py resume
```

`resume` recomputes the tree hash and exits 1 `TREE_CHANGED` naming the stage if files changed since the in-progress stage was saved. Read the changes. If they are expected, `run.py resume --accept-tree` accepts them. The wrapper `scripts/eos-resume.sh [project-dir]` does the same.

Record a build or review iteration and evaluate the caps: `run.py caps --add-iteration` or `--add-round`.

Review a design or other artifact:

1. Lints first. A model review is not started on an artifact that fails its lint (DREV-R1): `bash $EOS/scripts/gate/design-gate.sh --no-verdict --root . --docs docs/eos`.
2. `bash $EOS/scripts/loops/spec-review-loop.sh --artifact docs/eos/design.md` runs one round per call. Exit 0 means both roles approved the current bytes; 1 means revise; 10 means the cap was reached and an escalation is open.
3. Read the findings with `python3 $EOS/scripts/gate/verdict.py render --artifact docs/eos/design.md`, or one line per round with `list`.

Record a human approval (only through the skill, which is the sole caller of `approve.py`): tell the session explicitly who approves what and in which scope, for example "I approve the ship for this commit", and let `eos-approve` run. Scopes: `ship`, `adr:<n>`, `escalation:ESC-<n>`, `waiver:<id>`, `gate-change`, `permission-change`. `approve.py` refuses a commit that is not `HEAD` and a missing artifact.

Check readiness to ship: `bash $EOS/scripts/release/ship-check.sh --root .`. It runs one line per check: ship approval, design and code verdicts, waivers, open escalations, version bump, changelog, gate report, SBOM, flag audit and a "Rollback plan" section in `ship-report.md`.

Metrics after a release: `python3 $EOS/scripts/metrics/dora.py --root .` and `python3 $EOS/scripts/metrics/factory.py --root .` print JSON.

Environment variables you may need: `EOS_PYTHON`, `EOS_RUN_ID` (set by `run.py`, read by loops and audit events), `EOS_AUDIT_DIR`, and for verdict identity without the audit hook `EOS_REVIEWER_AGENT`, `EOS_REVIEWER_ID`, `EOS_SESSION_ID` (the verdict is then `self-asserted`).

## Runbook: common failures

### Loop cap hit (exit 10 to 15)

Symptom: `build-fix-loop.sh` or `spec-review-loop.sh` exits 10 (iteration or round cap), 11 (same failure fingerprint twice), 12 (no tree change), 13 (wall clock), 14 (cost) or 15 (oscillation). `escalate.py` prints an id such as `ESC-1`; `run.py status` shows the stage as escalated.

1. Do not rerun the loop and do not use `--reset` to get past the cap. `--reset` is logged as an audit event `loop_reset` and counts as a violation to review (R-D, loop termination).
2. Read the failure digest the loop printed (`EOS_FAILURE_DIGEST`) and the escalation: `cat docs/eos/escalations.jsonl`.
3. Decide as a human what changes: the approach, the task split, the requirement, or the cap. A cap is raised only by a person editing `project.yaml` or the thresholds file through review (BUDGET-R6).
4. Record the decision: tell the session you approve resolving `ESC-n` and let `eos-approve` write scope `escalation:ESC-n`; then `python3 $EOS/scripts/factory/escalate.py resolve --root . --id ESC-n` (or `run.py resolve --id ESC-n`). Resolution fails if no matching human approval written after the escalation opened exists.
5. Continue from the stage that owns the defect. A design problem goes back to stage 2, not into more fix iterations at stage 6.

### STALE verdict

Symptom: `verdict.py check` exits 1 with `STALE`, usually surfacing at `design-gate.sh`, `ship-check.sh` or `run.py advance`.

Cause: the reviewed artifact, or one of the hashed context files recorded with an elephant verdict (`PRD.md`, an Accepted ADR, `glossary.md`), changed after the verdict was written. This is the intended behaviour; the approval no longer describes the file.

1. Confirm what changed: `git diff` on the artifact, and `verdict.py list --artifact <path>` for the rounds.
2. If the change was intended, run a new review round with new reviewer agents. Do not copy an old verdict forward.
3. If the change was accidental, restore the file; the old verdict is valid again.
4. For a ship approval, `STALE` also appears if `ship-report.md` changed after the human approved it. Post-deploy evidence belongs in `docs/eos/verification.md`, which is not bound. Committing `approvals.jsonl` moves `HEAD`, so rerun `ship-check.sh --commit <approved sha>` (INTERFACES, Wave 3 decisions). Adding the "no incident" line at the end of monitoring voids the approval by design; a new release needs a new approval.
5. Other check results from the same command: `MISSING` (no verdict for a required role), `NOT_APPROVED` (newest round is not APPROVED), `SELF_REVIEW`, `WRONG_AGENT`, `UNATTESTED` (needs the SubagentStop hook, below), `CHAIN_BROKEN` (audit chain does not verify; run `python3 $EOS/scripts/hooks/audit_event.py --verify <file>` to find the line), exit 10 `ROUNDS_EXCEEDED`.

### Escalation open

Symptom: `run.py advance` prints "open escalations block advance", `approvals-check.py --scope ship` or `ship-check.sh` fails on an escalation.

1. List them: `python3 $EOS/scripts/factory/run.py status`, or read `docs/eos/escalations.jsonl` (an id is open when its last line has `status: open`).
2. Resolve each as in the loop-cap steps above. An agent session never resolves its own escalation (DREV-R8, AIGOV-R3).
3. Re-run `run.py advance`.

### Gate skip fails a required layer

Symptom: `gate/run.sh` prints `[FAILED] required layer <name> (...)` and exits 1, although the step output says `[SKIPPED]`. A skipped layer that is not in `gate.required_layers` leaves the overall result at pass; a skipped layer that is listed fails.

1. Read the reason in the line and in `gate-report.json` (`required_unmet`, per step `status` and `detail`). Typical reasons seen in the scripts: tool not installed (`mutmut`, `syft`, `gitleaks`), no resolvable base ref, no lockfile for the SCA step.
2. Preferred fix: make the layer runnable. Install the tool, or set `gate.commands` in `docs/eos/project.yaml` (for example `mutation: "mutmut run"`), or give the step a base ref (`--base REF`; the gate defaults to `origin/HEAD`, then `HEAD~1`).
3. If the layer cannot run in this environment, record a waiver naming the layer (WAIVER-R7): an entry in `docs/eos/security/waivers.jsonl` with owner, a human approver who is not the author, and an expiry no more than `waiver_max_days` (90, a proposal) away; the approver's approval is written by `eos-approve` with scope `waiver:<id>`. `waiver-check.py --today YYYY-MM-DD` fails once it expires.
4. Do not remove the layer from `required_layers` to turn the gate green. That edit is a gate change; with `10-gate-integrity.sh` active it needs a `gate-change` approval bound to the diff (CI-R4, SSDLC-R10).

### Other situations

| Symptom | Likely cause | Action |
|---|---|---|
| `run.py enter` or `advance` fails on a stage already marked passed | Freshness: the exit commands are re-run and an earlier artifact changed | Fix the artifact; the earlier stage needs a fresh pass |
| `guard-tests.sh` exits 3 | No resolvable base ref | Pass `--base REF`, fetch the base branch, or commit once so `HEAD~1` exists; `run.py` otherwise fails the stage closed |
| `guard-tests.sh` exits 1 | A test or assertion was removed, a skip added, a protected path or a file outside the task edited | Fix the diff; if a test change is part of the task, set `touches_tests: true` on that task in `features.json` |
| `design-gate.sh` exits 10 | Verdict rounds exceeded | Treat as a loop-cap escalation |
| `approvals-check.py` fails for an older commit | Approval is bound to a different commit | Re-approve at the current `HEAD` after reviewing the diff |
| `config_change.py` blocks | A permission file changed with no matching `permission-change` approval | Review the change; approve through `eos-approve` or revert |
| `pretool_guard.py` blocks (exit 2) | A write or shell command targets a protected path, or content matches a secret pattern | Heuristic check; do the change by hand if it is intended, and record the needed approval |
| `ship-check.sh` fails on rollback plan | `ship-report.md` has no "Rollback plan" with command, trigger and owner lines | Add them (PD-R1) and re-approve, because the report hash changed |

## Optional enforcement hooks

The plugin ships only an advisory status hook enabled. Audit and enforcement hooks are opt-in examples: copy blocks from `hooks/audit-event.hooks.example.json` and `hooks/enforce.hooks.example.json` into the project's `.claude/settings.json`. Details and honest limits: [hooks/README.md](../../hooks/README.md).

- Without the `SubagentStop` hook (`subagent_stop.py`) every verdict is `self-asserted`, and `--min-attestation audit` (required by the strict profile) fails with `UNATTESTED`.
- The payload fields these hooks parse were not verified inside Claude Code; check one real run before relying on them ([LIMITATIONS.md](LIMITATIONS.md)).

## CI setup

The repository's own workflows are [`.github/workflows/validate.yml`](../../.github/workflows/validate.yml) and `security.yml`. Jobs in `validate.yml`: `shellcheck`, `yaml-lint`, `tests` (pytest, offline), `validate-all`, `counts`, `plugin-validate`. For a project that uses the factory:

1. Install the same Python dependencies and run `bash $EOS/scripts/validate/all.sh --root .` as a job. The `project-docs` layer lints whatever exists under `docs/eos/` and reports SKIP when nothing can run; a SKIP is not evidence that docs were checked.
2. Run `bash $EOS/scripts/gate/run.sh . --base origin/main --report gate-report.json` with a full-history checkout (`fetch-depth: 0`), or the guard, red-green and history steps skip for lack of a base.
3. Run `python3 $EOS/scripts/factory/run.py check` for the current stage, and `bash $EOS/scripts/release/ship-check.sh --root . --commit <sha>` on release branches.
4. Run `bash $EOS/scripts/gate/workflow-lint.sh --root .` to check your own workflows for unpinned actions, missing `permissions:` and injectable expressions (CI-R1 to R3).
5. Make the checks required in branch protection or a ruleset, add CODEOWNERS for `docs/eos/security/`, workflows and `scripts/gate/`, and keep agent credentials short-lived and outside the working tree (CI-R5, CI-R7, CI-R8). `scripts/validate/rulesets.py` validates a ruleset file offline; `--live` needs `gh` and exits 3 without it.
6. Treat exit 3 in CI as a failure to investigate, not as success.

An LLM-driven eval run (`claude plugin eval`) needs an API key and spends credit; it is not part of the offline checks.
