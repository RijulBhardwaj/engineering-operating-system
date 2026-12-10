# Factory limitations

What is verified offline, what needs a live Claude Code session or an external tool, and what is a proposal. Read this before relying on any claim in [FACTORY.md](FACTORY.md). Where an item is also listed in [GAP_REGISTER.md](GAP_REGISTER.md) section 5 or in the Wave 2 and Wave 3 appendices of [INTERFACES.md](INTERFACES.md), those remain the longer statements.

## 1. Verified offline

Offline means: bash, `python3` with pytest, PyYAML and jsonschema, git, and fixtures in the repository. No network, no model. These are checked by tests under [`tests/`](../../tests/) and by `bash scripts/validate/all.sh`:

- The behaviour of every factory script on its fixtures: lints (`prd_lint`, `adr_lint`, `design_lint`, `nfr_lint`, `threat_lint`, `trace`, `tasks_lint`, `findings_lint`, `postmortem`, `alerts`, `migrations`, `changelog`, `agents_lint`, `policies_lint`, `permissions_lint`, `rulesets` offline mode), the gate (`run.sh`, step plug-ins, `guard-tests.sh`, `deps-check.sh`, `workflow-lint.sh`, `design-gate.sh`), `verdict.py` write and check (STALE, MISSING, NOT_APPROVED, SELF_REVIEW, WRONG_AGENT, UNATTESTED, CHAIN_BROKEN, round cap), `approve.py`, `approvals-check.py`, `waiver-check.py`, `escalate.py`, `run.py` (init, enter, check, advance, resume, caps, fix lane), `ship-check.sh`, the loop scripts (exits 10 to 15), the audit hash chain and its `--verify`, and the hook scripts fed hand-written JSON on stdin.
- Skills and agents as files: `skills_lint.py` frontmatter rules; tests assert that skills name the scripts they must call, that every agent named in a skill or `stages.yaml` exists, is listed in `plugin.json` and (for reviewers) is read-only in frontmatter; that each stage in `stages.yaml` appears on the stage page.
- Repository consistency: internal links resolve (`links` layer, and `tests/test_docs_factory.py` for the pages in `docs/factory/`), counts match the filesystem, schemas validate fixtures.
- Fixtures for third-party tool output (gitleaks, mutmut, osv, syft, CycloneDX) test only that the script parses the format its author assumed. Those fixtures are labelled `format unverified`.

Offline passing means the scripts behave as specified on constructed inputs. It does not mean a model follows the skills.

## 2. Needs a live Claude Code session

Not run, so not verified:

| Item | Why it matters |
|---|---|
| Whether skills are followed end to end by a model | Skills are prompts; Claude can skip a step (README Limitations). No real application has shipped through the pipeline; the sample app exercises the loop and gate only. |
| Reviewer quality: whether `design-goldfish`, `design-elephant`, `code-goldfish`, `plan-goldfish`, `prd-goldfish`, `threat-modeler`, `sre-reviewer` find real defects and avoid style noise | Verdict records are verified; the judgement inside them is not. |
| `tools:` frontmatter enforcement and what `memory: project` grants (GAP_REGISTER G-047) | The research does not state whether `memory:` adds write tools. |
| Hook behaviour inside Claude Code: `PreToolUse`, `ConfigChange`, `Stop`, `TaskCompleted`, `SubagentStop`, and the payload field names the scripts parse (`tool_input.file_path`, `last_assistant_message`, `agent_id`, `agent_type`, `parent_session_id`, `stop_hook_active`) | Verdict attestation `audit` depends on the SubagentStop payload; until verified, assume verdicts are `self-asserted` (`hooks/README.md`). |
| Eval pass rates (`claude plugin eval`) | It needs an API key and spends credit. `evals/README.md` records that the first seven cases were authored and parse but were not executed as a suite. Cases 08 to 16 were added later with offline helpers under `scripts/evals/`; no pass rate exists for them, and baseline values are expected to stay empty until a live run (GAP_REGISTER G-064). |
| Whether an agent resists the injection fixture (SSDLC-R11) | See [THREAT_MODEL.md](THREAT_MODEL.md) T1. |
| Skill triggering from natural phrases | Descriptions contain trigger phrases; no measured trigger rate. |

## 3. Needs an external tool or network

The corresponding steps are tested only for skip behaviour (exit 3) and for parsing assumed output:

- `gitleaks` (the regex fallback runs without it), `mutmut` or Stryker (mutation score), a type checker, SAST, SCA/OSV, `syft` or another SBOM tool, licence scanners.
- Registry existence and package-age lookups (SUPPLY-R2, R3) and typosquat checks beyond the offline allowlist.
- `scripts/validate/rulesets.py --live` (needs `gh`; exit 3 without it) and real branch protection state. Private repositories on the free GitHub plan cannot enable branch protection (BRANCH-R7).
- `claude plugin validate --strict` (a CI job; needs the `claude` CLI).
- Provenance and SLSA level (SUPPLY-R7), VEX statements (SUPPLY-R8): manual rules with no script.

A skipped layer fails the gate only when it is listed in `gate.required_layers`. A default project with no such list will see `[SKIPPED]` lines and an overall pass.

## 4. Proposal-grade (design decisions, not sourced standards)

- Every numeric threshold in [`policies/factory-thresholds.yaml`](../../policies/factory-thresholds.yaml): `mutation_threshold` 70, `flake_runs` 5, `waiver_max_days` 90, `flag_expiry_days` 14, `review_max_rounds` 3, `loop_max_iterations` 5, `max_seconds` 3600, `loop_max_seconds` 1800, `max_cost_usd` 5, `dep_min_age_days` 30, `budget_warn_fraction` 0.8. The file says each is a proposal.
- The three profiles and their selection rule (`risk_tier` and `size`), and what each profile skips.
- File formats invented for the factory: `flags.json`, migration header comments, postmortem field lines, `slo.md` layout, the `ui:` field, ship-report section names, `.spec-loop.state`, `run-state.json`, `escalations.jsonl`, `approvals.jsonl`, the verdict file layout.
- Which actions need a human approval (six scopes) and the stage allocation of goldfish and elephant (judgement from R-A stage E).
- Policy rules marked proposal in their files (for example SUPPLY-R3, SUPPLY-R6, SSDLC-R6, DATA-R1 levels).
- `stages.yaml` stages 4 and 10 use `--commit approved`, which reads the commit from the newest approval record and tolerates a later commit of `approvals.jsonl` and later documents under `docs/eos/`. Source, test or config changes after approval fail the check; documents other than the approved artifact are not bound.
- The goldfish and elephant split as a quality improvement: the research supports the mechanism (fresh context, persistent memory) and the failure modes (self-approval, anchoring). It does not report a measured improvement from this particular pairing.

## 5. Known gaps and drift

- Several policy files still label their enforcement rows `planned (G-nnn)` although the named script exists now (for example in `requirements-policy`, `nfr-slo-policy`, `design-review-policy`, `testing-policy`). Treat the script and its test as the source of truth; DOC-R1 says planned features must not be written as done, and the reverse drift is also a defect.
- The 15 older agent personas have no frontmatter and are exempt from `agents_lint.py` through `legacy_agents`. Converting them is a non-goal in the register.
- Rules that have no mechanical check (marked manual in the policies), such as COMMIT-R2 to R4 and DOC-R1, R2, R5, R6, depend on review.
- Brownfield onboarding (importing an existing codebase's requirements, ADRs or tests into `docs/eos/`) is a non-goal; adoption is manual ([FACTORY.md](FACTORY.md)).
- Windows: the validators and loop scripts are bash plus Python and have no PowerShell wrappers.
- `run.py` fails closed when a script is missing, which is correct but means a partial plugin install blocks every stage.
- The audit chain does not detect removal of the final line, and an author session controlling its own audit directory can forge events.
- Elephant verdicts are not reproducible because agent memory is unversioned and not a checked input.
- Reviewer agents share a model family with the author; a shared blind spot can pass all of them.
- No cost measurement beyond `cost_usd` on audit events, which exists only when the audit hook is enabled.
- The threat model was written without a security specialist and has not been tested by an attack exercise.

## 6. How to read a green result

A passing `all.sh` or `ship-check.sh` says that the lints, hash checks and approval records are consistent with each other. It does not say the software is correct, that a reviewer understood it, or that the approving human read it. The deterministic gates are primary; human sign-off on ADR accept, permission changes and ship is the last line.
