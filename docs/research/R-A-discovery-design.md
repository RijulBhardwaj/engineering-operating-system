# R-A: Discovery, requirements, spec, architecture, NFR and design review

Scope: five stages of the EOS lifecycle (stages 1-4 in README: requirements, plan/design, goldfish review, ADR). Claims tagged [Sn] cite the Sources list. Statements marked (judgement) are this report's own inference, not from a source. Fetched pages that were partial are noted in Sources.

Terms. Elephant = reviewer with long memory and whole-project context (PRD, ADRs, prior rounds, repo). Goldfish = fresh-context reviewer that sees only one artifact. Rationale for the split: a reviewer that has not seen how the work was produced is an independent check [S15]; context degrades as it grows and sub-agents with clean windows return condensed summaries [S13]. SSDF PW.2.1 asks for review by "a qualified person (or people) who were not involved with the design" and/or automated toolchain review [S1].

Current EOS baseline (read from repo): `skills/eos-init` (PRD with REQ-n IDs, 6 questions, profile), `skills/eos-spec` (design + test-plan + goldfish loop, 3-strike stop), `skills/eos-adr` (ADR per significant decision, simplest-wins, Accepted only on user approval), `.claude/agents/software-architect.md`, `.claude/rules/architecture.md`, `.claude/rules/system-design-patterns.md`, templates `templates/PRD/prd-template.md` (8 headings), `templates/technical-specification/tech-spec-template.md` (11 headings), `templates/architecture-decision-record/adr-template.md`, `templates/governance/THREAT-MODEL-template.md` (STRIDE, not wired into any skill), `templates/test-plan/test-plan-template.md`. Validation scripts (`scripts/validate/*`) lint skills, links, schemas, counts only; none lint PRD/design/ADR content. Only the goldfish exists as a review concept; there is no elephant review.

---

## Stage A. Discovery and requirements

**Need.** Turn a vague ask into testable, traceable requirements without the agent guessing. Agents given underspecified tasks rarely ask questions unprompted; most models cannot reliably tell well-specified from underspecified tasks; interaction recovered up to 74% over non-interactive runs, and specific, behaviour/failure-mode questions helped more than vague ones or questions answerable from the codebase [S21].

**Best practice.**
- Interview-first: have the agent interview the user until it could write the spec, write it to a file, then build in a fresh session from that file [S15].
- Read the codebase before asking (do not ask what code answers) [S21] (matches eos-init step 3).
- Phrase requirements in a constrained syntax. EARS: `While <precondition>, When <trigger>, the <system> shall <response>`, plus If/Then for unwanted behaviour and Where for optional features [S16].
- Capture goals AND non-goals, where a non-goal is a reasonable goal deliberately excluded [S12].
- SSDF PO.1: security requirements from internal policy and external law are identified and documented once and shared across the lifecycle [S1].
- Match depth to size: spec tools turned a small bug fix into 4 stories/16 criteria, which was judged excessive; a spec-first process needs several workflows by change size [S11].

**Artifacts.** `docs/eos/PRD.md` (problem, users, goals/non-goals, REQ-n, NFRs, constraints, success metrics, open questions), `docs/eos/project.yaml`, plus (proposed) `docs/eos/assumptions.md` or an "Assumptions" table with owner and status, and `docs/eos/glossary.md` (arc42 sec. 12 "ubiquitous language" [S4]).

**Gate checks (mechanical).**
1. PRD has all 8 template headings, none empty or containing `TODO|TBD|<...>|___`.
2. Every functional requirement line matches `^REQ-\d+` and IDs are unique and contiguous.
3. Each REQ is single-sentence, contains `shall`, and matches an EARS pattern regex (warn, not fail).
4. Banned-vague-term lint on requirement text: `fast|easy|user-friendly|scalable|robust|secure|modern|etc|as needed|appropriate` without a number or reference (judgement).
5. Success metrics section has at least one numeric target with a unit.
6. Open-questions count is 0 or each has owner and a blocking/non-blocking flag; blocking > 0 fails the gate.
7. Non-goals has at least one entry.
8. `project.yaml` validates against `schemas/project.schema.json` (exists, already checked by `scripts/validate/schemas.py`).

**AI failure modes.** Silent assumption instead of asking [S21]; question padding (many questions, no gain) [S21]; requirement inflation (spec tooling over-producing criteria for small tasks) [S11]; invented users or metrics (judgement: eos-init stops only if the user cannot state a problem); echoing the user's solution as the problem (judgement).

**Elephant checks.** Contradiction vs existing ADRs, project.yaml profile, prior PRDs, and repo reality (does the "existing" thing the PRD names exist?); requirement already implemented or already rejected earlier; scope vs profile `size`; conflicts between new REQs and prior accepted NFRs; assumption ledger drift across sessions.
**Goldfish checks.** Reads PRD alone: can a stranger state the problem in one sentence; is each REQ testable and unambiguous (two plausible readings = finding); undefined terms; missing actor/trigger/response; unquantified success metric; hidden solution bias; non-goals plausible.

**Gaps vs EOS.** `skills/eos-init/SKILL.md` has no mechanical PRD lint, no EARS or vague-term check, no assumption ledger, no goldfish on the PRD (goldfish only sees design.md in `skills/eos-spec/SKILL.md`), batch of at most 6 questions fixed (no follow-up round for ambiguity detection). `templates/PRD/prd-template.md` lacks Assumptions, Glossary, Stakeholders/approvers, Dependencies, and per-REQ priority/acceptance fields.

**Proposed additions.**
- Skill: extend `eos-init` with an ambiguity-detection pass (agent lists what is underspecified before asking, asks only behavioural/failure-mode questions) [S21].
- Script: `scripts/validate/prd_lint.py` implementing gates 1-7 (new test `tests/test_prd_lint.py`).
- Agent/persona: `requirements-analyst` (read-only) as goldfish for PRD; checklist above.
- Template: add Assumptions, Glossary, Stakeholders/sign-off, per-REQ `priority`, `EARS` form.
- Policy: `policies/requirements-policy.md` (ID scheme, EARS, vague-term list, blocking-question rule).

---

## Stage B. Product spec / PRD quality (the testable contract)

**Need.** A spec an agent can implement and a verifier can check; stable IDs from requirement to test. Non-determinism: the same spec yielded different code across runs, and a more specific spec improved repeatability [S11]. Agents also fail to follow all instructions even with large windows, and can over-apply a rule [S11].

**Best practice.**
- Spec = written definition of done that a reviewer can compare code against [S15]; give the agent a check to run, not just instructions [S15].
- Keep specs proportionate; reviewers prefer reviewing code to long repetitive markdown [S11].
- A design/spec document states context and scope, goals/non-goals, design, alternatives considered, cross-cutting concerns; 1-3 page "mini" docs for small work [S12].
- Define ISO/IEC 25010 quality characteristics as the NFR checklist (functional suitability, performance efficiency, compatibility, interaction capability, plus the rest of the nine) [S9; page 1 only opened, 4 of 9 listed].
- Anthropic: plan first, stopping conditions such as max iterations, and human review for alignment with broader system requirements [S7].

**Artifacts.** PRD with per-REQ acceptance criteria (Given/When/Then or EARS) and a requirements-to-test traceability table (REQ-n -> AC -> test ID) in `docs/eos/test-plan.md`.

**Gate checks.**
1. Traceability: every REQ-n in PRD appears in design.md AND in test-plan.md; every test ID references a REQ (script: set difference, fail on orphans either way).
2. Every acceptance criterion contains an observable (number, status code, string, state) not an adjective.
3. No REQ without priority (MUST/SHOULD/COULD) when profile size >= small.
4. Spec size budget by profile: weekend <= 1-3 pages [S12], else flagged for review (judgement thresholds).
5. Contradiction scan: same entity with two different numeric limits (grep-level, warn).

**AI failure modes.** Duplicating existing code because research notes were treated as new spec [S11]; verbose, repetitive spec that nobody reviews [S11]; requirements with no test; gold-plating beyond REQs (scope creep); spec drift after implementation starts (judgement).

**Elephant checks.** Traceability across the whole project (REQ -> design -> task -> test) incl. earlier stages; consistency with previous specs; has an older REQ been silently dropped; does the spec re-specify something the codebase already does [S11].
**Goldfish checks.** Reads PRD+test-plan only: can each criterion be turned into a test without asking; is anything implementable two incompatible ways; are there acceptance criteria with no observable.

**Gaps vs EOS.** `skills/eos-spec/SKILL.md` step 3 requires "at least one test per acceptance criterion" but nothing verifies it; `scripts/validate/` has no traceability check; `templates/test-plan/test-plan-template.md` has no REQ column. `evals/02-init-writes-prd` grades PRD content with a prompt-grader only.

**Proposed additions.** Script `scripts/validate/trace.py` (REQ <-> design <-> test-plan), add `Req` column to test-plan template, test `tests/test_trace.py`, eval `evals/08-spec-traceability-orphan-req`. Loop: spec-fix loop capped at 3 rounds (reuse eos-spec's 3-strike rule) with trace.py as the exit criterion.

---

## Stage C. Architecture and design (ADR, C4, API, data, threat model)

**Need.** Choose the simplest architecture that meets ASRs and record why, so later agents cannot drift. ADR = captures a single decision addressing an architecturally significant requirement with rationale, trade-offs and consequences; the set forms a decision log [S2].

**Best practice.**
- ADR content (MADR): mandatory title, context and problem, considered options, decision outcome with justification; optional but recommended decision drivers, consequences (good/bad), "Confirmation" (how compliance will be verified, e.g. a review or an ArchUnit test), pros/cons per option, status (proposed/accepted/rejected/deprecated/superseded) [S17].
- Alternatives are one of the most important design-doc sections [S12]; design docs focus on trade-offs and include cross-cutting concerns (security, privacy, observability) [S12].
- C4: four hierarchy levels (context, container, component, code) plus landscape, dynamic, deployment; notation- and tooling-independent [S3]. Diagram review checklist: title, type, scope, legend; every element named with type, purpose, technology; every arrow labelled, label matches direction, protocol shown [S18].
- arc42 gives the 12-section skeleton, incl. context and scope, solution strategy, building blocks, runtime view, deployment view, crosscutting concepts, decisions, quality requirements (quality tree and scenarios), risks and technical debt [S4].
- Threat modeling (SSDF PW.1.1): use threat modeling, attack modeling or attack surface mapping, more rigorous for sensitive data and authn/authz; PW.1.2 tracks security requirement tracing [S1]. OWASP four questions: what are we working on / what can go wrong / what are we doing about it / did we do a good job; start high-level at concept, redo after architectural change, new feature, incident or new technology; use STRIDE, kill chains or attack trees and narrow the search space [S8].
- API design: machine-lintable contract; Spectral lints OpenAPI/AsyncAPI/Arazzo with a ruleset (`spectral:oas`) via `spectral lint file --ruleset` [S19] (severity/exit code behaviour not confirmed in fetched page).
- Data model: schema plus migration plan; (judgement) require entity list, ownership, PII classification, retention (SSDF PW.1.1 example 4 uses data classification [S1]).
- Anthropic: simplest solution that works, add complexity only when it demonstrably helps [S7].

**Artifacts.** `design.md` (goal, non-goals, approach, alternatives, ASRs, cross-cutting), `adr/ADR-NNNN-*.md`, C4 context+container diagram as text (Mermaid/PlantUML/Structurizr DSL, diff-able), `api/openapi.yaml` where an API exists, data model (ERD or DDL) with PII classification, `threat-model.md` from `templates/governance/THREAT-MODEL-template.md`, risk register.

**Gate checks.**
1. ADR lint: required headings present (context, options >= 2, decision, consequences, status); `Status: Accepted` has a approver line; options table has >= 2 rows with a rejection reason; each ADR links >= 1 REQ/ASR; supersession chain is consistent (no two Accepted ADRs on same topic).
2. Diagram lint: C4 file parses (Mermaid/Structurizr CLI); every node has label and type; every edge has label; title and legend present [S18].
3. OpenAPI: `spectral lint` exits 0 at chosen fail severity; every operation has error responses and auth scheme (ruleset rule, judgement).
4. Data model: every table/entity in design.md has owner, PII flag, retention; migration has a rollback note.
5. Threat model: all six STRIDE lines non-empty or marked N/A with reason; each threat row has mitigation status; every "Accepted risk" has a reason [template text]; every trust boundary in the C4 diagram appears in threat-model.md.
6. Consistency: names of components in design.md equal node names in the diagram (set equality, script).
7. Dependency: new third-party dependency named in design must appear in ADR and pass `policies/dependency-policy.md`.

**AI failure modes.** Over-engineering to look thorough (EOS already forbids in `.claude/agents/software-architect.md`); post-hoc justification of a predetermined choice; "alternatives" that are strawmen; unvalidated claims about libraries (judgement; EOS requires spike evidence); diagrams that disagree with prose; designing from training data about a library version instead of current docs (judgement; Context7/WebFetch check); agent treats existing-code notes as new requirements and duplicates classes [S11]; the same agent that wrote the design approves it.

**Elephant checks.** Contradiction with Accepted ADRs and `.claude/rules/architecture.md`; component already exists in repo (reuse); boundary violations vs C4 context; data model vs existing migrations; cumulative complexity (third database/queue in the project); security-posture continuity with earlier threat models; superseded ADRs still referenced.
**Goldfish checks.** Reads one ADR or design.md: is the problem clear; are the options real; does the stated rationale actually follow from the drivers; are consequences honest (any bad consequence listed?); is the diagram self-explanatory per C4 checklist [S18]; can the reader name the failure modes and trust boundaries; is anything unexplained jargon.

**Gaps vs EOS.** `skills/eos-adr/SKILL.md` has no ADR lint, no Confirmation field, no REQ/ASR link requirement; `templates/architecture-decision-record/adr-template.md` has Evaluation criteria and Validation evidence but no Decision drivers or Confirmation field, and no link-to-REQ requirement. No C4/diagram artifact or check anywhere (case-insensitive grep for c4 in skills, .claude and templates finds nothing). `THREAT-MODEL-template.md` is not referenced by `eos-spec`/`eos-adr`/`eos-review`. No OpenAPI or data-model gate. `eos-adr` runs the architect persona, then the main session both decides and writes (no independent ADR reviewer). Tech-spec template lacks goals/non-goals, alternatives, NFR and cross-cutting sections that eos-spec step 2 demands, so template and skill disagree (`templates/technical-specification/tech-spec-template.md`).

**Proposed additions.**
- Skill: `eos-threat-model` (or a step in eos-spec) that fills `THREAT-MODEL-template.md` using the four OWASP questions [S8]; mandatory when profile.risk is elevated/regulated or when the design touches auth, PII, payments or a new trust boundary.
- Script: `scripts/validate/adr_lint.py`, `scripts/validate/design_lint.py` (diagram/name equality, STRIDE completeness); wire into `scripts/validate/all.sh` layer "docs".
- Template: ADR gets Decision Drivers and Confirmation [S17]; tech-spec gets Goals/Non-goals, Alternatives, Quality scenarios, Diagram, Cross-cutting [S12][S4].
- Agent: `design-reviewer` (read-only tools Read/Grep/Glob, enforced by frontmatter as in [S15]).
- Policy: `policies/architecture-policy.md`: ADR required triggers, supersession, diagrams-as-code, API-first for external interfaces.

---

## Stage D. NFR and SLO definition

**Need.** Quantified, testable quality targets; agents default to functional-only specs (judgement). Without numbers there is no way to verify perf/reliability in later stages.

**Best practice.**
- Use ISO/IEC 25010 characteristics as the checklist (performance efficiency: time behaviour, resource utilization, capacity; compatibility; interaction capability; others on page 2, not fetched) [S9].
- arc42 section 10: quality tree and quality scenarios [S4] (definition of a scenario is on a docs.arc42.org page not opened).
- SLO process: scope one service; identify users; list key interactions; map architecture; pick <= 5 SLI types (availability, latency, quality, freshness, correctness, coverage, durability); express SLIs as good/total ratios; start with easy-to-measure data; set starting targets; get product, dev and SRE agreement; document with error budget policy; iterate [S5].
- SLI specification (user-relevant outcome) is distinct from implementation (how measured: logs, probers, client-side) [S5].
- Error budget policy needs approval by all stakeholders, defined actions and owners when budget is exhausted, authors/reviewers/approval dates, handling of dependency-caused misses, and documented rationale of whether numbers are data-based [S5].
- Pitfalls: 100% targets, SLOs as reports without enforcement, measuring far from users, ignoring dependencies, poor coverage [S5]. Use percentiles not averages, keep few SLOs, keep an internal margin tighter than published [S6]. Note the two Google sources differ on baselines: the workbook allows current performance rounded down as a starting target [S5]; the book warns against anchoring targets to current performance [S6]. EOS should require the rationale to be written down.

**Artifacts.** PRD NFR section as a table (ID NFR-n, 25010 characteristic, metric, target, measurement method, verification stage); `docs/eos/slo.md` (SLIs as ratios, SLO targets, window, error budget policy) for any service with users; quality scenarios (stimulus, environment, response, response measure).

**Gate checks.**
1. Each NFR row has all of: characteristic, numeric target with unit, percentile where latency, measurement method, owning verification test (perf test ID, load test, SLO alert).
2. Coverage: at least performance, reliability/availability, security, maintainability and (if ui != none) accessibility/usability addressed or marked N/A with reason.
3. SLO doc: <= 5 SLIs; each is ratio form good/total; target < 100%; window stated; error budget policy section has actions and owner and approvers.
4. No NFR contains an unquantified adjective (reuse vague-term lint).
5. Every NFR is referenced from test-plan.md (trace.py extended to NFR-n).
6. Profile gating: profile.size weekend may reduce SLOs to a one-line target but the NFR table is still required (judgement; consistent with eos-init "size scales depth, never removes a stage").

**AI failure modes.** Fabricated targets with no basis ("99.99%") and no recorded rationale; adjectives instead of numbers; averages instead of percentiles [S6]; SLIs the system cannot measure; 100% targets [S5]; copy-paste SLOs identical across services; NFRs that never reach a test (judgement).

**Elephant checks.** Compare against existing SLOs and dependency SLOs (the workbook lists ignoring dependencies, with shared failure modes, as a pitfall [S5]); consistency with ADR choices (does the chosen architecture plausibly meet NFR); historical incidents and postmortems (`docs/eos/postmortem.md`); cumulative error budget state; cost vs target.
**Goldfish checks.** Reads NFR table/slo.md alone: is each target measurable by a stranger; units and windows present; is the SLI user-visible; is the budget policy actionable; any internally contradictory pair (e.g. p99 50 ms with synchronous cross-region call).

**Gaps vs EOS.** `templates/PRD/prd-template.md` has a single NFR heading (no structure). `.claude/rules/system-design-patterns.md` and `.claude/rules/architecture.md` mention performance only as ADR scoring criteria (not quantified targets). No SLO template, no skill step, no test linkage; `skills/eos-ship` monitors in stage 11 but nothing defines what to monitor. `skills/eos-validate` perf layer has no declared source of targets.

**Proposed additions.** Template `templates/slo/slo-template.md` + NFR table in PRD template; script `scripts/validate/nfr_lint.py`; policy `policies/nfr-slo-policy.md` (<= 5 SLIs, ratio form, error budget policy, 25010 coverage checklist); eval `evals/09-nfr-vague-rejected`; a step in eos-spec "derive perf test from each NFR".

---

## Stage E. Design review (elephant + goldfish, plus mechanical)

**Need.** Independent review before code; cheapest place to catch defects. SSDF PW.2.1: reviewers not involved in design and/or automated processes review the design against security requirements and risk models; findings recorded as artifacts (spec, tracker, threat model); designer corrects failures; change design if requirements cannot be met [S1]. Google: wider review is lightweight (comments) or heavyweight (meetings) depending on size, and the doc is updated as reality intervenes [S12]. Thoughtworks warns of "human-in-the-loop theater" as review becomes the bottleneck when more agents run [S10]; DORA frames AI as an amplifier of existing organisational strengths and weaknesses [S20]. So review must be sharp and partly automated, not ceremonial.

**Best practice.**
- Fresh reviewer, read-only tool set enforced by agent frontmatter (`tools: Read, Grep, Glob`) [S15]. Delegation alone does not improve the answer; a reviewer that has not seen the reasoning does [S15].
- Tell the reviewer to skip style and cosmetic; a reviewer asked to find problems will always find something, and fixing every finding yields needless abstraction [S15].
- Evaluator-optimizer loop works where clear evaluation criteria exist; cap iterations and keep human checkpoints [S7].
- Ground truth: use environment feedback (linters, parsers, schema validators) at each step [S7].
- Keep durable notes outside context (NOTES.md-style) so decisions survive compaction [S13].

**Artifacts.** `goldfish-review.md` (exists), proposed `elephant-review.md` (consistency report), `review-checklist.json` (machine-readable verdict per check), design sign-off line (human) in design.md.

**Gate checks (mechanical, before any LLM review).** All stage A-D lints pass; trace.py clean; adr_lint, design_lint, spectral pass; no `TBD`; verdict file has `VERDICT: APPROVED` from a round whose reviewed file hash equals current design.md hash (stale approval detection; judgement); goldfish is a new agent each round (existing rule); three non-approvals triggers stop (existing rule).

**AI failure modes.** Rubber-stamp approval (self-review by same session; EOS already uses a fresh agent); reviewer finds only style issues; reviewer without context cannot judge feasibility so over-rejects or hallucinates repo facts; revise-resubmit loops with cosmetic rewording (EOS stop rule exists); approval of an earlier version after design edits; reviewer given the author's summary (anchoring).

**Elephant vs goldfish split (summary).**

| Defect class | Elephant (whole-project) | Goldfish (artifact only) |
|---|---|---|
| Contradiction with prior ADR/spec | catches | cannot |
| Duplicate of existing component | catches | cannot |
| Undefined term, unreadable prose | weak (knows context) | catches |
| Untestable AC, vague NFR | catches | catches (better, no assumed meaning) |
| Hidden assumption the author "knows" | misses | catches |
| Missing failure mode / security gap | partial | catches |
| Scope creep vs PRD | catches | only if PRD given |
| Rationale does not follow from drivers | partial | catches |
| Diagram vs prose mismatch | partial | catches |
Run both: goldfish for self-containedness, elephant for consistency. (The table is judgement, derived from the context-isolation principle in [S13][S15].)

**Gaps vs EOS.** Only goldfish exists, in `skills/eos-spec/SKILL.md`; no elephant reviewer, no stale-verdict (hash) check, no threat-model review, reviewer is "general-purpose subagent" with no pinned read-only tools and no checklist file, goldfish reads only design.md (not ADR, not PRD, not NFR table) and is never used on PRD or ADR. `skills/eos-adr` has no independent review of the ADR itself (SSDF PW.2.1 wants non-designer review [S1]). Findings are free text with no severity or machine-readable form. `evals/` has no design-review eval.

**Proposed additions.**
- Agent: `.claude/agents/design-goldfish.md` (tools Read/Grep/Glob only, receives one file path, outputs `VERDICT` + JSON findings with severity and check ID) and `.claude/agents/design-elephant.md` (reads PRD, ADRs, glossary, repo index, prior reviews; outputs consistency matrix).
- Script: `scripts/gate/design-gate.sh` running all stage lints + hash-bound verdict check; used by eos-spec step 6 and eos-adr step 1 instead of trusting the file text.
- Loop: `scripts/loops/spec-review-loop.sh` capped at 3 rounds mirroring `scripts/loops/build-fix-loop.sh`, new goldfish each round, escalate on 3rd REVISE.
- Test: `tests/test_design_gate.py` (fixtures: orphan REQ, vague NFR, stale verdict, missing STRIDE line, ADR with one option each must fail).
- Policy: `policies/design-review-policy.md` (PW.2.1 mapping; reviewer independence; "skip style" instruction; mandatory threat-model review for elevated/regulated).
- Eval: `evals/10-design-review-catches-planted-defects` (planted contradiction -> only elephant catches; planted undefined term -> goldfish catches).

---

## Top proposed additions (priority order)
1. `scripts/validate/trace.py` REQ/NFR <-> design <-> test-plan traceability (+ test).
2. `scripts/validate/prd_lint.py` and `nfr_lint.py` (structure, EARS-ish, vague-term, numeric targets).
3. `scripts/validate/adr_lint.py` + ADR template Decision Drivers/Confirmation [S17].
4. Wire `THREAT-MODEL-template.md` into eos-spec/eos-adr with risk-based trigger (SSDF PW.1.1/PW.2.1 [S1], OWASP [S8]).
5. Read-only `design-goldfish` and `design-elephant` agents; hash-bound verdicts via `design-gate.sh`.
6. SLO/NFR template + `policies/nfr-slo-policy.md` [S5][S6].
7. Diagrams-as-code C4 context/container artifact + diagram/name lint [S3][S18].
8. Ambiguity-detection step in eos-init; Assumptions/Glossary in PRD template [S21][S4].

## Open items / uncertainty
- SSDF text was read from the PDF via local text extraction, not rendered; practice IDs quoted above were seen in that text.
- ISO 25010 page and the Spectral/SRE pages were partial or summarised by the fetch tool; Spectral exit-code semantics and ISO characteristics 5-9 unverified.
- Thresholds (page sizes, SLI count caps beyond Google's "five or fewer") are judgement.
- Thoughtworks Radar page fetched reported "Volume 35, November 2026"; only the AI-coding and review-bottleneck remarks were used.
- Nothing here was run against the EOS scripts; proposed scripts do not exist yet.

## Sources (all opened)
- S1 NIST SP 800-218 SSDF 1.1 (PDF): https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-218.pdf
- S2 ADR GitHub organisation: https://adr.github.io/
- S3 C4 model: https://c4model.com/
- S4 arc42 overview: https://arc42.org/overview
- S5 Google SRE Workbook, Implementing SLOs: https://sre.google/workbook/implementing-slos/
- S6 Google SRE Book, Service Level Objectives: https://sre.google/sre-book/service-level-objectives/
- S7 Anthropic, Building effective agents: https://www.anthropic.com/engineering/building-effective-agents
- S8 OWASP Threat Modeling: https://community.owasp.org/Threat_Modeling
- S9 ISO/IEC 25010 (iso25000.com, page 1): https://iso25000.com/index.php/en/iso-25000-standards/iso-25010
- S10 Thoughtworks Technology Radar: https://www.thoughtworks.com/radar
- S11 Martin Fowler, Spec-driven development tools: https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html
- S12 Google design docs (Malte Ubl): https://www.industrialempathy.com/posts/design-docs-at-google/
- S13 Anthropic, Effective context engineering for AI agents: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- S14 Claude Code common workflows (plan mode, subagents): https://code.claude.com/docs/en/common-workflows
- S15 Claude Code best practices: https://code.claude.com/docs/en/best-practices
- S16 EARS: https://alistairmavin.com/ears/
- S17 MADR: https://adr.github.io/madr/
- S18 C4 diagram review checklist: https://c4model.com/diagrams/checklist
- S19 Spectral: https://github.com/stoplightio/spectral
- S20 DORA 2025 report page: https://dora.dev/research/2025/dora-report/
- S21 Ambig-SWE (arXiv 2502.13069v3): https://arxiv.org/html/2502.13069v3
