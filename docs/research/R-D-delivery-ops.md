# R-D: Delivery and operations research

Scope: CI/CD, branching, release, progressive delivery, migrations, IaC, observability, incidents, DORA, docs, retros, and factory-level concerns (budgets, loop termination, resume, portfolio, factory metrics). Date: 2026-12-07. Citations are bracketed numbers into the Sources list (only pages opened in this research). Statements about EOS cite repo paths read for this task. Where a source page did not give a detail, it is marked "not verified".

## Definitions used throughout

- **Goldfish** = a fresh-context reviewer. It gets only the artifact and a brief, no history. Claude Code subagents already work this way: a non-fork subagent "does not see" the conversation history or files already read, and gets only the delegation message plus CLAUDE.md [S17]. Strength: unbiased by the author's reasoning. Weakness: cannot know history, intent drift or past incidents.
- **Elephant** = a long-memory, whole-project reviewer. It remembers prior decisions, past incidents, earlier gate results, and the portfolio. Mechanism available today: subagent `memory: project` persists `.claude/agent-memory/<name>/` across conversations, first 200 lines/25KB of `MEMORY.md` injected [S17]; plus repo files (ADRs, postmortems, ledger). Strength: detects drift, repeated failure, contradiction with earlier decisions. Weakness: inherits earlier mistakes and anchoring.
- Rule of thumb adopted here: goldfish checks answer "is this artifact correct on its face?"; elephant checks answer "is this consistent with everything we already decided, promised, or learned?" Both should be mechanical wherever a script can decide.

## Cross-cutting evidence

- DORA now defines five delivery metrics: change lead time, deployment frequency, failed deployment recovery time (throughput), and change fail rate and deployment rework rate (instability) [S1].
- DORA 2025 (as summarised by the search result, report PDF not opened): AI adoption now correlates with higher throughput but still with instability; AI is an amplifier of existing strengths and dysfunctions; about 30% of users have little or no trust in generated code [S2, S3]. Implication for EOS: speed from AI must be paired with stability gates, and instability metrics (fail rate, rework) must be tracked for the factory itself.
- Trunk-based development: short-lived branches, feature flags/branch by abstraction, commit to trunk at least every 24h, pre-integration build, build server verifies trunk [S4].
- Release engineering (Google SRE): self-service, hermetic builds, layered gating of approvals/releases/cherry-picks/deploys, release branches cut from mainline with cherry-picked fixes, versioned signed packages labelled dev/canary/production [S5].

---

## Stage 7: CI / QA gate (EOS stage 7; also PR checks)

- **Need**: every change proven by an automated, reproducible pipeline before review/merge; CI itself must be hardened because agents and PR text are untrusted input.
- **Best practice**: required status checks (plus strict up-to-date mode), merge queue, CODEOWNERS on sensitive paths, no admin bypass, linear history [S6]. Workflow hardening: default read-only `GITHUB_TOKEN` raised per job, pin third-party actions to full commit SHA, never interpolate untrusted values (PR titles) into inline scripts, OIDC instead of long-lived cloud secrets, avoid `pull_request_target`/`workflow_run` with untrusted checkouts, CODEOWNERS on `.github/workflows`, Dependabot + dependency review [S7]. Build provenance: SLSA Build L1 provenance exists, L2 hosted and signed, L3 hardened; note the fetched v1.0 page is marked Retired, v1.2 is current (levels for v1.2 not verified) [S8]. Hermetic builds [S5].
- **Artifacts**: `gate-report.json` (exists in EOS), CI workflow files, required-check list, SBOM/provenance attestation (not yet in EOS).
- **Gate checks**: all required checks green on the exact head SHA; report newer than last source change; no workflow file changed without CODEOWNER approval; actions pinned by SHA; `permissions:` block present in every workflow; secret scan clean.
- **AI failure modes**: weakening or deleting tests to go green; editing the workflow or gate script so it passes; prompt injection via PR title/issue body into a CI-run agent; adding broad `--allowedTools`/`permissions: write-all`; stale report passed as fresh. In CI runs, Claude Code `-p` without `--bare` runs the project's hooks and MCP servers even in untrusted folders [S9]. Bot actors are rejected by the Claude action unless listed in `allowed_bots` [S10].
- **Elephant checks**: has any required check been removed, renamed, or made `continue-on-error` since the last release? Is the test count/coverage trending down vs ledger history? Same flaky test quarantined repeatedly?
- **Goldfish checks**: given only the diff of `.github/workflows/*` and `scripts/gate/run.sh`, does any change reduce what is enforced? Do the workflows pass an Actions-security lint (SHA pins, permissions, injection patterns)?
- **Gaps vs EOS**: `policies/branch-protection.md` itself says required checks are "not yet applied" (cites `FINAL_IMPLEMENTATION_REPORT.md` OS-02); `scripts/gate/run.sh` covers lint/tests/secret scan only (README Limitations); `.github/workflows/{validate,security}.yml` exist but no check that they are SHA-pinned or least-privilege; no gate-integrity check (tests/gate tampering); no SBOM/provenance.
- **Proposed additions**: (1) `scripts/gate/workflow-lint.sh` (pins, permissions, injection regex) wired into `scripts/validate/all.sh`; (2) policy `ci-hardening.md` (S7 list); (3) test: `tests/test_gate_integrity.py` failing if the diff removes tests/assertions or edits gate scripts without a flagged approval; (4) policy update `branch-protection.md`: ruleset-as-code file (`.github/rulesets/main.json`) plus `scripts/validate/rulesets.py` that diffs live settings via `gh api` (read-only).

## Stage 9: infra / compliance / containers / IaC

- **Need**: infrastructure and runtime config reviewed with the same rigor as code; secrets, images and IaC checked before ship.
- **Best practice**: Pin and verify what you build and run (hermetic, signed, versioned packages [S5]); OIDC short-lived credentials [S7]; provenance per SLSA [S8]. Specific IaC/container scanner tools were not researched in primary docs here (not verified); treat tool choice as an open decision.
- **Artifacts**: `validation.md` (exists), IaC plan output, image digest + SBOM, threat model (`templates/governance/THREAT-MODEL-template.md` exists).
- **Gate checks**: IaC plan has no unexpected destroys/replacements; images referenced by digest, not mutable tag; no secrets in image layers or state; least-privilege roles; dependency audit clean.
- **AI failure modes**: wildcards in IAM; `:latest` tags; plan approved without reading destroy lines; apply run directly against production; credentials pasted into files.
- **Elephant checks**: does this infra change contradict an existing ADR or earlier compliance decision? Drift between declared IaC and observed environment recorded in earlier validations?
- **Goldfish checks**: given only the plan output, list every resource destroyed/replaced and every permission widened.
- **Gaps vs EOS**: `skills/eos-validate` and `templates/governance/` exist; `harness/deployment/` is untested (ROADMAP.md: "No application has shipped"); no IaC plan-review procedure; `.claude/agents/devops-engineer.md` and `cloud-engineer.md` exist but no checklist ties them to a gate.
- **Proposed additions**: skill-section in `eos-validate` "iac-plan-review"; policy `iac-policy.md` (plan-before-apply, no apply by agent, digest pinning); agent brief for `cloud-engineer` as goldfish plan reviewer; test fixture with a seeded destructive plan that the review must flag.

## Stage 10a: Branching, merge readiness, release management, SemVer, changelog

- **Need**: traceable, reversible releases with human-readable history and correct version signalling.
- **Best practice**: trunk-based with short-lived branches [S4]. SemVer: declare a public API; MAJOR/MINOR/PATCH; released versions immutable; 0.y.z unstable; pre-release tags rank lower [S11]. Conventional Commits map `fix`->PATCH, `feat`->MINOR, `BREAKING CHANGE:` or `!`->MAJOR [S12]. Keep a Changelog: for humans, an entry per version with date, grouped as Added/Changed/Deprecated/Removed/Fixed/Security, latest first, state SemVer use, never dump commit logs [S13]. Release branches (if used) cut from mainline, fixes cherry-picked, signed versioned packages [S5].
- **Artifacts**: `CHANGELOG.md` (exists), version file, git tag, `ship-report.md` (exists), release notes, migration notes for MAJOR.
- **Gate checks**: computed bump from commit types equals declared bump (mechanical); `[Unreleased]` non-empty and moved under a dated heading; tag does not already exist (immutability); breaking-change footers have a MAJOR bump and a Deprecated/Removed entry; changelog has Security section entries for security fixes.
- **AI failure modes**: wrong bump (labels a breaking change PATCH); changelog written from commit log noise; rewriting an already tagged release; inventing changelog entries for work not in the diff; undeclared public API makes SemVer meaningless.
- **Elephant checks**: was this API deprecated at least one release earlier before removal? Does the public API declaration (docs/reference) still match what changed? Do earlier release notes promise something this release breaks?
- **Goldfish checks**: given only the diff and the proposed version/changelog entry, is the bump correct and does each changelog line map to a diff hunk?
- **Gaps vs EOS**: `.claude/rules/git-workflow.md` mandates Conventional Commits and branch naming but nothing computes a version bump; `CHANGELOG.md` exists with `[Unreleased]` but no validator (`scripts/validate/` has schemas, skills_lint, links, counts, vendored, plugin only); no declared public-API file; `eos-ship` checks readiness but never tags or checks version.
- **Proposed additions**: `scripts/validate/changelog.py` (Keep-a-Changelog structure, dates, no duplicate versions, links); `scripts/release/bump-check.sh` (Conventional Commits -> required SemVer level vs `.claude-plugin` version); step 1 of `eos-ship` gains lines 7-8 "version + changelog consistent"; template `templates/release/release-notes-template.md`; test `tests/test_release_bump.py` with fixture commit histories.

## Stage 10b: Deploy, progressive delivery, feature flags, rollback

- **Need**: ship small, observe, and be able to undo within minutes without a redeploy where possible.
- **Best practice**: canary = partial, time-limited deployment plus evaluation; keep canary small, representative and long enough; one canary at a time; evaluate a dozen or fewer user-visible SLI-derived metrics (error ratio, latency), avoid noisy ones like CPU; compare canary vs control, not before/after; if canary diverges, pause and roll back or escalate to a human; smaller releases make rollback cheaper [S14]. Feature flags: release/experiment/ops/permissioning toggles differ in lifetime; treat as inventory with expiry dates, removal tasks, "time bomb" tests, a cap on count; test production config, all-off fallback, occasionally all-on [S15]. Trunk-based uses flags to hide unfinished work [S4].
- **Artifacts**: deploy record (command, version, environment, time), verification output (EOS requires this), rollback plan with explicit trigger thresholds, flag register with owner and expiry.
- **Gate checks**: rollback command documented and rehearsed or at least dry-run; explicit rollback triggers stated before deploy; verification output pasted and timestamped; every new flag has owner + expiry + removal task; flag default is off for new code.
- **AI failure modes**: declares success from a 200 on a health endpoint; no rollback plan; leaves flags forever; deploys on its own authority; verification run against the wrong environment; fabricates verification output.
- **Elephant checks**: previous deploys of the same service: what rolled back and why? Flag register: any flag past expiry? Has the same failure signature appeared in a prior postmortem?
- **Goldfish checks**: given only `ship-report.md`, can a stranger execute deploy, verify and rollback and tell what "failed" means numerically?
- **Gaps vs EOS**: `skills/eos-ship` step 8-9 requires user confirmation and a real-request verification (good) but has no rollback plan field, no rollback triggers, no canary/flag guidance; `workflows/deployment/README.md` and `harness/deployment/` untested; `templates/setup-and-run/` has no rollback section (not re-read in full; verify before editing).
- **Proposed additions**: add "Rollback plan (command, trigger thresholds, owner)" and "Flags introduced (owner, expiry)" tables to `ship-report` content in `eos-ship` and a readiness line failing without them; `scripts/release/flag-audit.sh` (greps flag register for expired entries); policy `progressive-delivery.md` (S14/S15 rules, human-in-loop on canary divergence); eval case `evals/08-ship-refuses-without-rollback-plan`.

## Database migrations

- **Need**: schema change never breaks running old code, and is reversible or forward-fixable.
- **Best practice**: parallel change (expand, migrate, contract): add new alongside old, move clients incrementally, remove old only when unused; each phase independently releasable; flags can control which version is used; skipping the contract phase leaves a worse state [S16]. Release-engineering principle of smaller, self-contained releases applies [S14].
- **Artifacts**: migration files per phase, data backfill script and its verification query, rollback/forward-fix note, contract-phase ticket with date.
- **Gate checks**: no migration combines expand and contract in one release; no `DROP`/`RENAME`/type-narrowing in the same change that stops writing the old column; backfill idempotent; migration runs on a copy of production-shaped data; old app version still passes tests against the new schema.
- **AI failure modes**: destructive single-step rename; migration written against dev DB only; forgotten contract phase; editing an already applied migration; mixing data and schema changes in one transaction without thought for locks (lock behaviour is engine-specific, not researched here).
- **Elephant checks**: is there an open expand phase with no scheduled contract? Were applied migrations edited after merge? Does the new schema contradict the ADR or data-retention policy (`policies/data-retention.md`)?
- **Goldfish checks**: given only the migration and the previous app version's queries, would the old app still work after this migration alone?
- **Gaps vs EOS**: `.claude/rules/git-workflow.md` mentions isolated DB branches for worktrees only; no migration policy, no migration lint, `.claude/agents/data-engineer.md` exists without a gate role.
- **Proposed additions**: policy `migration-safety.md` (expand/migrate/contract, one phase per release); `scripts/validate/migrations.py` (flags destructive statements, edited-after-applied files by git history); template `templates/migration/migration-plan-template.md`; test with seeded bad migrations.

## Stage 11: Observability, SLOs, alerting, monitoring plan

- **Need**: changed code paths emit signals sufficient to detect user-visible failure fast, and alerts that page only when budget burns.
- **Best practice**: OpenTelemetry signals: traces, metrics, logs, baggage, (profiles in development) [S18]; semantic conventions give shared attribute/span/metric naming across codebases [S19]; GenAI conventions moved to a separate repository, details not verified [S20]. SLI = good events/total; SLO below 100%; error budget = 100% minus SLO; written error budget policy agreed by product, dev and SRE (prioritise reliability, freeze changes when exhausted) [S21]. Alerting: multiwindow multi-burn-rate; for a 99.9% SLO the starting thresholds are page at 14.4x burn (1h/5m, 2% budget), page at 6x (6h/30m, 5%), ticket at 1x (3d/6h, 10%), tune per service [S22].
- **Artifacts**: monitoring plan in `ship-report.md` (EOS requires), SLI/SLO definition, alert rules as code, dashboard links, runbook link per alert.
- **Gate checks**: each changed user-facing path has at least one SLI; each page-level alert links a runbook; alert rule validates syntactically; telemetry attributes follow semantic conventions (service name, version); error budget policy exists before first prod deploy.
- **AI failure modes**: alerts on CPU instead of symptoms; SLO of 100%; monitoring plan that says "will add later"; logs that leak secrets/PII (Claude Code's own telemetry redacts prompts/tool content by default and needs opt-in [S23], a good pattern to copy); invented metric names that do not exist.
- **Elephant checks**: SLO attainment history and remaining budget before approving a risky release; recurring alerts that were silenced; incidents on this path in past postmortems.
- **Goldfish checks**: given diff + monitoring plan, name the signal that would show this change failing in prod and the alert that fires; verify every referenced metric name exists in code/config.
- **Gaps vs EOS**: `skills/eos-ship` step 10 only "records what monitors cover or flags that none exist"; `harness/observability/README.md` and `observability/` hold EOS's own audit log, not application SLOs; no SLO template, no error budget policy template, no burn-rate rules.
- **Proposed additions**: templates `templates/observability/slo-template.md` and `error-budget-policy-template.md`; skill step in `eos-ship` "monitoring plan must name SLI, SLO, burn-rate alert, runbook"; `scripts/validate/alerts.py` (runbook link present, no CPU-only pages); agent `sre-reviewer` persona (goldfish) under `.claude/agents/`.

## Stage 11b: Incident response and postmortem

- **Need**: coordinated response, then learning that changes the system.
- **Best practice**: roles: incident command, operations (only Ops modifies the system), communication, planning; living incident document; explicit command handoff; declare an incident if a second team is needed, customer-visible, or unsolved after an hour [S24]. Blameless postmortems; define triggers beforehand (user-visible degradation beyond threshold, any data loss, on-call intervention such as rollback, long resolution, monitoring failure); senior review; "an unreviewed postmortem might as well never have existed" [S25].
- **Artifacts**: incident doc, `postmortem.md` (template exists), action items with owner and date, link into knowledge base.
- **Gate checks**: postmortem exists for every rollback/hotfix (EOS says silent hotfix is not allowed); every action item has owner + due date + tracking issue; postmortem reviewed by someone other than author before closing; trigger criteria written down.
- **AI failure modes**: blames a person or a "bad prompt" instead of a system cause; shallow "root cause"; action items without owners; fabricated timeline; agent making changes in production during an incident outside Ops role.
- **Elephant checks**: is this root cause a repeat of an earlier postmortem (same action item still open)? Action-item closure rate; do rules/policies cite lessons from past incidents?
- **Goldfish checks**: given only the raw timeline data (logs, commits, alert times), does the written timeline match and does the root cause survive "five whys"?
- **Gaps vs EOS**: `templates/postmortem/postmortem-template.md` has Summary/Timeline/Root cause/Impact/Went well/Went wrong/Action items; lacks trigger criteria, detection time, resolution time (needed for DORA recovery time [S1]), severity definitions, and review sign-off; `.claude/agents/failure-recovery.md` exists; `workflows/deployment/README.md` says lessons go to `knowledge/wiki/` but nothing checks it.
- **Proposed additions**: extend postmortem template (detected-at, mitigated-at, resolved-at, trigger criterion met, reviewer); `scripts/validate/postmortem.py` (all action items have owner+date; timestamps present); skill `eos-incident` (roles, living doc, declaration criteria, "agent never writes to prod during incident without Ops approval"); policy `incident-policy.md`; test fixtures.

## Stage 12: Retrospective and DORA metrics

- **Need**: measure delivery with a consistent metric set and feed change back into rules without letting the agent rewrite its own guardrails.
- **Best practice**: DORA five metrics [S1]; AI as amplifier, so measure instability not just speed [S2, S3]. Postmortem and review loops close actions [S25].
- **Artifacts**: `retro.md` (exists), metrics snapshot per release (lead time, deployment frequency, failed deploy recovery, change fail rate, rework rate), rule-change proposals.
- **Gate checks**: retro cites measured numbers from files, not recollection; each proposal names the file it would change; no guardrail file edited in the same pass (EOS rule).
- **AI failure modes**: invented metrics; flattering retros; proposing removal of the gate that caught most defects; optimising a proxy (lines/commits) as in vanity metrics.
- **Elephant checks**: trend across last N releases; are earlier retro proposals adopted or still open; do the same loop caps hit repeatedly?
- **Goldfish checks**: given only `audit` events and git log, recompute the metrics independently and compare to `retro.md`.
- **Gaps vs EOS**: `skills/eos-ship` step 13 asks what was slow and which caps hit, with no metric computation; `scripts/hooks/audit_event.py` and `schemas/audit-event.schema.json` produce events but there is no `scripts/metrics/` consumer.
- **Proposed additions**: `scripts/metrics/dora.py` (derive five metrics from git tags + audit events + postmortem timestamps); `templates/retro/retro-template.md` with metric table; test with synthetic history.

## Documentation, runbooks, onboarding (stage 10 docs)

- **Need**: docs that serve distinct needs and stay true to the code.
- **Best practice**: Diataxis four kinds: tutorials (action, study), how-to guides (action, work), reference (cognition, work), explanation (cognition, study); do not mix them [S26, S27]. Changelog is for humans [S13].
- **Artifacts**: README (quickstart tutorial), `SETUP_AND_RUN.md` (exists; how-to), runbook per alert (how-to), reference for public API/CLI, ADRs (explanation), onboarding path.
- **Gate checks**: every runbook command was executed (EOS already says real commands); links resolve (`scripts/validate/links.py` exists); documented flags/commands exist in code; each doc page is tagged with exactly one Diataxis type.
- **AI failure modes**: docs describing features that do not exist; copy of stale commands; mixed-type pages; claims of tested behaviour never run (the EOS README itself warns of this).
- **Elephant checks**: docs drift: public API symbols changed since docs last touched; onboarding doc still matches the actual setup after N releases.
- **Goldfish checks**: a fresh agent follows `SETUP_AND_RUN.md` verbatim in a clean checkout; any failing step is a defect (executable docs test).
- **Gaps vs EOS**: `policies/documentation-policy.md` and `.claude/agents/technical-writer.md` exist (content not re-audited here); no doc-type tagging; no executable-docs test; no runbook template; no onboarding artifact.
- **Proposed additions**: `templates/runbook/runbook-template.md`; doc-type frontmatter lint in `scripts/validate/`; `tests/test_setup_and_run.sh` (fresh-clone walk-through in CI); agent mode "fresh-checkout onboarder" as goldfish.

## Factory level: cost and token budgets

- **Need**: bounded spend and attributable cost per run, stage and project.
- **Best practice**: `claude -p --output-format json` returns `total_cost_usd` with per-model breakdown (client-side estimates, may differ from bill) [S9]; `--max-budget-usd` caps a run and stops background work when hit [S9]; GitHub action: `--max-turns`, workflow timeouts, concurrency controls [S10]; subagent `maxTurns` and `model` fields [S17]; OpenTelemetry metrics `claude_code.cost.usage`, `claude_code.token.usage`, resource attributes for team/cost-centre, repo tagging; export set in managed settings, repo settings cannot enable telemetry [S23]; cost levers: clear between tasks, smaller models for subagents, agent teams cost about 7x in plan mode, CLAUDE.md under 200 lines [S28].
- **Artifacts**: per-run cost record in audit events; budget file per project; stage-level cost table in `retro.md`.
- **Gate checks**: every automated invocation carries `--max-turns` and a budget cap; a cost record exists for each loop; budget exceeded => stop and report.
- **AI failure modes**: runaway loops; spawning many subagents with the top model; re-reading huge files; idle `/loop` schedules consuming context [S28]; untracked parallel sessions.
- **Elephant checks**: cost per merged change trend; stages whose cost grows without defect yield.
- **Goldfish checks**: given a run's JSON output, is spend under the declared cap and does the cost field exist.
- **Gaps vs EOS**: `.claude/rules/token-efficiency.md` exists (prose); `schemas/audit-event.schema.json` content not checked for cost fields (verify); no budget file or enforcement in `scripts/loops/build-fix-loop.sh` (it caps iterations, not dollars).
- **Proposed additions**: extend audit-event schema with `cost_usd`, `tokens`, `model`; `scripts/loops/` budget flag `--max-cost`; policy `budget-policy.md`; test that the loop stops at the cap.

## Factory level: loop termination, run-state persistence and resume

- **Need**: every loop provably terminates; interrupted runs resume without redoing or corrupting work.
- **Best practice**: Stop hook exit 2 or `decision: "block"` can prevent Claude stopping, so Stop hooks must carry their own cap to avoid infinite loops (inference from S29, not stated in source); exit 2 blocks only on blockable events [S29]. `claude -p` supports `--resume <session_id>`, `--continue`, session id in JSON output, and `CLAUDE_CODE_RESUME_INTERRUPTED_TURN=1`; SIGTERM leaves the turn unfinished and records no result [S9]. Subagent `maxTurns` marks output partial and subagent can be resumed [S17]. `--bare` skips hooks, so a run that depends on hook enforcement must not use it [S9].
- **Artifacts**: `build-fix-loop.state` (exists), run manifest (session id, stage, iteration, last gate result, tree hash).
- **Gate checks**: iteration cap, repeated-failure fingerprint, no-change detection (all three exist in `scripts/loops/build-fix-loop.sh`, exit codes 10/11/12); wall-clock cap; budget cap; a resumed run verifies tree hash equals the saved one before continuing.
- **AI failure modes**: oscillating between two fixes (fingerprint A,B,A,B evades "same twice"); resetting state with `--reset` to escape the cap; resuming against a changed tree; marking a stage done on resume without re-running the gate.
- **Elephant checks**: loop history across sessions: same fingerprint recurring over different runs; number of `--reset` uses.
- **Goldfish checks**: given state file and gate output only, is the next action (continue/stop/escalate) deterministic and correct.
- **Gaps vs EOS**: loop covers iteration cap/fingerprint/no-change only; fingerprint check compares to the previous failure (cycles of length 2+ not verified); no wall-clock or cost cap; no stage-level run manifest (`scripts/eos-status.sh` infers stage from files); `--reset` is unlogged as a violation (verify in `audit` output); `harness/recovery/README.md` and ROADMAP say the always-on monitor is not built.
- **Proposed additions**: `docs/eos/run-state.json` schema (add to `schemas/`) written by loop and skills; loop: keep a set of seen fingerprints, `--max-seconds`, audit-log every `--reset`; `scripts/eos-resume.sh` that validates tree hash and prints next step; test for A,B,A,B oscillation.

## Factory level: multi-project portfolio and factory metrics

- **Need**: one operator across many repos with consistent policy, and measurement of the factory's own quality.
- **Best practice**: org-level secrets and reusable workflows for rollout across repos; OIDC workload identity federation to avoid long-lived secrets [S10]; managed settings for telemetry destination [S23]; `OTEL_RESOURCE_ATTRIBUTES` for team/cost-centre and repository tagging [S23]; Claude Code events share `prompt.id` for correlation, traces in beta [S23]. DORA metrics per service [S1].
- **Artifacts**: `projects/project-registry.yaml` (exists; README says it is an owner's example overlay and the plugin does not read it), per-project `project.yaml` (exists), portfolio dashboard.
- **Gate checks**: each project declares its tier, SLOs, owners; policy versions pinned per project; factory metrics computed from audit events.
- **Factory metrics to track** (proposal, composed from sources above): defect escape rate (post-ship incidents per release), gate catch rate (defects found at gate vs later), loop-cap hit rate, cost per merged change [S9, S23], DORA five [S1], goldfish-vs-elephant finding overlap (calibration), action-item closure rate [S25].
- **AI failure modes**: policy drift across projects; one project's lesson never reaching others; vanity metrics.
- **Elephant checks**: cross-project: same incident class in two projects; policy version skew; stale projects.
- **Goldfish checks**: given one project's `project.yaml` and artifacts only, are all required artifacts present and is the stage computed correctly.
- **Gaps vs EOS**: README: "No real application has shipped through the pipeline yet", so no empirical metrics; no portfolio view; plugin ignores the registry.
- **Proposed additions**: `scripts/metrics/factory.py` (aggregates audit events across projects); `skills/eos-portfolio` (read-only status across registered repos); schema field `policy_version` in `project.schema.json`; elephant agent persona with `memory: project` [S17] that reviews at stage 8 and 12.

---

## Elephant vs goldfish: allocation summary

| Stage | Goldfish (fresh) | Elephant (long memory) |
|---|---|---|
| CI gate | diff of workflows/gate scripts weakens enforcement? | trend of tests/coverage/required checks over releases |
| Infra | plan output: destroys, permission widening | consistency with ADRs and past drift |
| Release | bump and changelog match diff | deprecation history, API promises |
| Deploy | stranger can deploy/verify/rollback from report | prior rollbacks, expired flags |
| Migration | old app works on new schema | open expand phases, edited applied migrations |
| Observability | which alert fires for this failure | SLO budget history, silenced alerts |
| Incident | timeline matches raw data | repeat root causes, open action items |
| Retro | recompute metrics independently | proposal adoption across retros |
| Docs | fresh checkout follows docs | docs drift vs API |
| Factory | cost/loop within caps from JSON | cost and cap-hit trends, cross-project patterns |

Calibration note: EOS already states reviewers share one model family and may share blind spots (README Limitations). Elephant agents add a second failure mode (anchoring on past decisions); keep human sign-off on release and deploy.

## Top proposed additions (ranked)

1. Gate-integrity test and `workflow-lint.sh` (CI hardening) plus ruleset-as-code check.
2. Release bump/changelog validators (`changelog.py`, `bump-check.sh`) and `eos-ship` readiness lines.
3. Rollback plan, trigger thresholds and flag register as mandatory `ship-report` sections.
4. `migration-safety.md` policy and `migrations.py` lint.
5. SLO/error-budget/burn-rate templates and `alerts.py`; monitoring plan required fields.
6. `eos-incident` skill plus extended postmortem template and `postmortem.py` validator.
7. `scripts/metrics/dora.py` and factory metrics; audit events gain cost/model fields.
8. Loop hardening: seen-fingerprint set, `--max-seconds`/`--max-cost`, logged `--reset`, `run-state.json` and `eos-resume.sh`.

## Open items not verified

- DORA AI Capabilities Model: names of the seven capabilities were not retrievable [S3, S2]; the full 2025 report PDF was not opened.
- SLSA v1.2 level text (fetched page is the retired v1.0) [S8].
- OTel GenAI conventions moved repo; contents not read [S20].
- IaC/container scanner tool recommendations, DB-engine lock behaviour, and Google SRE launch-coordination material were not researched.
- Whether `schemas/audit-event.schema.json` already has cost fields, and the full content of `policies/documentation-policy.md`, were not read.

## Sources (all opened during this research)

- S1 https://dora.dev/guides/dora-metrics/
- S2 https://dora.dev/research/2025/dora-report/
- S3 https://dora.dev/ai/capabilities-model/ (the throughput/instability/trust figures in the cross-cutting section come from a web-search summary of the 2025 report, not from an opened page; treat as unverified)
- S4 https://trunkbaseddevelopment.com/
- S5 https://sre.google/sre-book/release-engineering/
- S6 https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches
- S7 https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions
- S8 https://slsa.dev/spec/v1.0/levels
- S9 https://code.claude.com/docs/en/headless
- S10 https://code.claude.com/docs/en/github-actions
- S11 https://semver.org/
- S12 https://www.conventionalcommits.org/en/v1.0.0/
- S13 https://keepachangelog.com/en/1.1.0/
- S14 https://sre.google/workbook/canarying-releases/
- S15 https://martinfowler.com/articles/feature-toggles.html
- S16 https://martinfowler.com/bliki/ParallelChange.html
- S17 https://code.claude.com/docs/en/sub-agents
- S18 https://opentelemetry.io/docs/concepts/signals/
- S19 https://opentelemetry.io/docs/specs/semconv/
- S20 https://opentelemetry.io/docs/specs/semconv/gen-ai/
- S21 https://sre.google/workbook/implementing-slos/
- S22 https://sre.google/workbook/alerting-on-slos/
- S23 https://code.claude.com/docs/en/monitoring-usage
- S24 https://sre.google/sre-book/managing-incidents/
- S25 https://sre.google/sre-book/postmortem-culture/
- S26 https://diataxis.fr/
- S27 https://diataxis.fr/start-here/
- S28 https://code.claude.com/docs/en/costs
- S29 https://code.claude.com/docs/en/hooks
