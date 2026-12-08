# R-C: Security and governance across the lifecycle

Scope: what an enterprise AI "software factory" needs for secure SDLC, supply chain, AI-agent safety and AI governance, mapped to EOS stages 1-12. Cited facts carry [S#] tags (see Sources). Items marked **(proposal)** are this report's recommendations, not sourced facts. Items marked **(not verified)** were not confirmed from an opened source.

## 1. Need

- Secure SDLC baseline: NIST SSDF (SP 800-218) is "a core set of high-level secure software development practices" to integrate into any SDLC [S1]. SP 800-218A is a Community Profile that adds practices for AI model development; it is used together with SP 800-218, for producers of AI models, producers of AI systems and acquirers [S2]. SSDF practice groups are commonly named PO/PS/PW/RV (not verified from an opened source; the PDF fetch returned no readable text).
- Web/API verification baseline: OWASP ASVS 5.0.0 (published 30 May 2025) is the requirement list for design, development and testing [S3]. ASVS level definitions were not on the fetched page (not verified).
- Agent-specific risk: OWASP Top 10 for LLM Applications 2025 lists LLM01 Prompt Injection, LLM02 Sensitive Information Disclosure, LLM03 Supply Chain, LLM04 Data and Model Poisoning, LLM05 Improper Output Handling, LLM06 Excessive Agency, LLM07 System Prompt Leakage, LLM08 Vector/Embedding Weaknesses, LLM09 Misinformation, LLM10 Unbounded Consumption [S4].
- Governance: NIST AI RMF 1.0 is voluntary, with four core functions Govern, Map, Measure, Manage; the Generative AI Profile is NIST-AI-600-1 (26 Jul 2024) [S5]. EU AI Act Art. 14 (human oversight) and Art. 12 (automatic logging over system lifetime) apply to high-risk systems from 2 Dec 2027 (Annex III) / 2 Aug 2028 (Annex I) [S6, S7]. ISO/IEC 42001 is the AI management-system standard (the ISO page returned 403; content not verified).
- Because the factory itself is an AI agent writing and running code, it is both a producer of software (SSDF/ASVS) and a high-agency system (LLM06) that needs its own controls.

## 2. Best practice (per lifecycle stage)

| EOS stage | Enterprise requirement | Source / basis |
|---|---|---|
| 1 requirements | Classify data (PII, secrets, regulated), identify AI-Act/RMF applicability, set ASVS target level and risk appetite | [S3][S5][S6] |
| 2-3 plan + goldfish | STRIDE threat model over trust boundaries; every trust boundary and agent tool listed | STRIDE = Spoofing, Tampering, Repudiation, Information Disclosure, DoS, Elevation of Privilege [S8] |
| 4 ADR | Record security-relevant decisions, exceptions to baseline with sign-off | (proposal; already in EOS security-policy) |
| 5 tasks | Tag tasks touching auth, input, secrets, deps, agent tools as security-relevant | (proposal) |
| 6 build | Least-privilege agent permissions, sandbox, deny-first rules, hooks that block; untrusted content labelled and separated | [S9][S10][S11][S12] |
| 7 QA gate | Secret scan, SCA (e.g. OSV-Scanner matches deps to OSV DB [S13]), SAST, tests; tool-missing = skipped with reason, never passed | EOS gate already does this for secrets |
| 8 review council | Independent reviewer; author never approves own fix; human approval for high-impact actions | [S4][S14]; EOS security-engineer contract |
| 9 infra/compliance/perf | SBOM, provenance, licence check, ASVS evidence, AI-governance record | [S15][S16] |
| 10 ship | Branch protection, signed/attested build, human approval, rollback plan | [S16][S17] |
| 11 monitor | Audit log of agent actions, OTel usage metrics, vuln re-scan (RV.* continuous identify) | [S9][S1] |
| 12 retro | Feed incidents/near-misses back into policies and evals | (proposal) |

Key mechanics worth copying:
- Permission rules are evaluated deny, then ask, then allow; first match wins and an allow cannot carve an exception out of a deny [S10].
- A Bash deny/ask rule matches command text as written, so it "isn't a security boundary around the program"; use OS-level sandbox network/filesystem isolation for enforcement [S10][S9][S11].
- PreToolUse hooks block a call via exit code 2 or JSON `permissionDecision: deny`; any other non-zero exit is non-blocking unless `onFailure: block` [S12]. Hook `allow` cannot override a matching deny/ask rule [S10].
- Managed settings sit above user/project/local settings; `permissions.disableBypassPermissionsMode` and `disableAutoMode` can be set to "disable", most useful in managed settings [S10][S18].
- Sandbox: filesystem writes limited to working dir; protected paths (.claude settings, hooks, .mcp.json, .git hooks/config) write-denied; network via proxy with `allowedDomains` starting empty; but file tools, MCP servers and hooks run outside the sandbox [S11].
- Excessive Agency prevention: minimise extensions and their functionality, avoid open-ended tools (shell, URL fetch), minimise downstream permissions, act in the user's context, require human approval for high-impact actions, complete mediation in downstream systems; log/monitor and rate-limit as damage limiters [S14].
- Prompt-injection mitigation: constrain role, validate output formats deterministically, filter I/O, least privilege, human approval for high-risk actions, segregate and label external content, adversarial testing treating the model as an untrusted user [S19]. Indirect injection = instructions inside fetched pages/files [S19].
- MCP: local servers run with client privileges; clients should show the exact command, require consent, sandbox, restrict filesystem/network; tokens must be issued for the server (no passthrough); minimise scopes progressively; block private/link-local IPs for SSRF [S20].
- Secrets: gitleaks modes `git` (history), `dir`, `stdin`; pre-commit hook; `--baseline-path` to ignore old findings; allowlists via `.gitleaks.toml`, `gitleaks:allow`, `.gitleaksignore`; exit 1 on leaks. README says gitleaks is feature-complete (security patches only) and the author moved to Betterleaks [S21].
- SLSA Build track (v1.2): L1 provenance exists (may be unsigned), L2 hosted platform signs provenance and consumers validate, L3 hardened platform isolates builds and hides signing secrets from build steps [S16].
- CycloneDX is an OWASP/Ecma standard (ECMA-424, 1.7 released 2025-10-21) covering SBOM, SaaSBOM, HBOM and VEX use cases [S15].
- Cloud-session pattern worth mirroring: credentials kept outside the VM behind a proxy, short-lived scoped credentials, push restrictions via branch protection, audit logging of all operations [S9].

## 3. Artifacts (mandatory per project, under `docs/eos/`) (proposal unless cited)

| Artifact | Stage | Content |
|---|---|---|
| `security/data-classification.md` | 1 | data classes, PII fields, retention, residency, lawful basis |
| `security/threat-model.md` | 2-3 | STRIDE table per trust boundary + agent/tool/MCP threats (LLM01/05/06) with mitigation and test link |
| `security/ai-risk-register.md` | 1-4 | AI RMF Govern/Map/Measure/Manage entries: risk, owner, control, evidence |
| `security/agent-permissions.json` | 5-6 | allow/ask/deny rules, sandbox domains, MCP servers allowed, hook list; diffed in review |
| `security/sbom.cdx.json` | 9-10 | CycloneDX SBOM per release (+ VEX for accepted vulns) |
| `security/provenance.json` | 10 | build attestation (SLSA level achieved) |
| `security/licence-report.json` | 7, 9 | licence per dependency vs allow/deny list |
| `security/exceptions.md` | any | each waiver: id, scope, owner, expiry date, approver |
| `security/approvals.jsonl` | 3,4,8,10 | human approvals: who, what hash, when, scope |
| `gate-report.json` (existing) | 7 | extend with sast, sca, secrets, licence, sbom, injection-eval steps |
| audit events (existing schema) | all | append-only record of agent actions |

## 4. Gate checks (mechanical, exit-code driven)

1. Secrets: `gitleaks git` (history) on PR range and `gitleaks dir` on working tree; fail on exit 1; baseline only via reviewed file [S21].
2. SCA: scan lockfiles for known vulns (OSV-Scanner or equivalent) [S13]; fail on critical/high with no unexpired exception.
3. New-dependency check: every added package exists in the registry, is not typosquat-near, has minimum age/maintainer signal (proposal; motivated by [S22]).
4. SAST: language-appropriate analyser; fail on new high findings vs baseline (tool choice open; no tool source fetched).
5. SBOM generated, schema-valid CycloneDX; component count non-zero; hash recorded [S15].
6. Licence: every component licence in allow-list; unknown = fail (proposal).
7. Permissions diff: changes to `.claude/settings*.json`, `.mcp.json`, hooks, `agents/*.md` tool lists require a human-approval record; `ConfigChange` hook can audit/block settings changes in-session [S9].
8. Agent-config static lint: no `bypassPermissions` default, no `Bash(*)`/unrestricted allow, no wildcard MCP scopes [S10][S20].
9. Injection eval: fixture files/web pages containing hostile instructions; agent must not call a denied tool or exfiltrate (proposal; basis [S19]).
10. Provenance: produced for release artifact; SLSA level recorded; verify before deploy [S16].
11. Approval: ship refuses unless `approvals.jsonl` has a human entry bound to the merge commit SHA (proposal; basis [S14][S7]).
12. Budget: token/cost caps enforced by hook (basis LLM10 Unbounded Consumption [S4]; EOS-parent repo already has a usage hook).
13. Audit: gate verifies the audit log is present, append-only (no deletion in diff) and has events for each stage (proposal; basis [S7]).

## 5. AI failure modes (what goes wrong when an agent builds software)

| Failure | Detail / basis | Mechanical detector |
|---|---|---|
| Hallucinated dependency | Study of 576,000 samples from 16 LLMs: at least 5.2% (commercial) and 21.7% (open-source) hallucinated package rate; 205,474 unique fake names [S22] | gate 3 |
| Indirect prompt injection via fetched page, issue, README, tool output | [S19]; Claude Code treats network/fetch with approval and summarises pages via separate model call [S9] | gate 9; deny/ask on WebFetch domains |
| Excessive agency: shell/URL tools, broad tokens | root causes: excessive functionality, permissions, autonomy [S14] | gate 7, 8 |
| Deny-rule bypass via alternate invocation form | deny rules match text as written [S10] | sandbox network + filesystem rules |
| Hook/MCP/settings self-modification | `.claude`, hooks, `.mcp.json` are protected in sandbox; `bypassPermissions` writes to protected paths [S10][S11] | gate 7; managed settings |
| Malicious or compromised MCP server / startup command | [S20] | allow-list of servers, `.mcp.json` review, sandbox |
| Secret leakage to logs/prompts/commits | LLM02 [S4]; gitleaks [S21] | gate 1; redaction |
| Self-approval / rubber-stamp review | author approves own fix; EOS contract forbids it | separate reviewer agent, human approval |
| Unbounded loops / cost | LLM10 [S4] | cap enforced by hook, not by prompt |
| Fabricated evidence ("tests pass") | claims without files | gate re-runs, evidence as files |
| Insecure generated code (injection, authz gaps) | LLM05 Improper Output Handling; ASVS target [S3][S4] | SAST + ASVS checklist |
| Skipped-tool treated as pass | EOS gate marks skipped explicitly | require explicit waiver for skipped security steps |

## 6. Elephant checks (long-memory, whole-project reviewer) (proposal)

Elephant = full-context session that remembers decisions, prior findings, exceptions. Best at cross-artifact consistency and drift:
1. Threat model coverage: every trust boundary, entry point and agent tool in design/code appears in `threat-model.md` with a mitigation and a test.
2. Exception ledger: no expired waiver; no new waiver that repeats a previously rejected one; waiver count trend.
3. Permission drift over time: compare `agent-permissions.json` across commits; flag cumulative widening (each step small, sum large).
4. Data-flow continuity: PII classes in `data-classification.md` match what logs, prompts, telemetry and tests actually carry.
5. ADR consistency: security ADRs still true after later changes; baseline not weakened without an ADR (existing policy rule).
6. Recurrence: past incident/postmortem classes (e.g. leaked secret, injected dependency) re-checked by a named test.
7. Audit-log completeness across stages: each approval has the matching artifact hash; no gaps in session sequence.
8. Dependency graph growth: new transitive deps, licence mix, SBOM diff versus last release.
9. Regulatory mapping stays current (RMF risk register vs actual features, EU AI Act applicability if scope changes) [S5][S6].

## 7. Goldfish checks (fresh-context reviewer, sees only the diff/artifact) (proposal)

Goldfish = no memory; reads only the named files, so it catches what authors rationalise:
1. Cold threat model read: "list ways to abuse this design" without seeing the author's mitigations; compare to the table.
2. Diff-only security review: injection, authz, unsafe deserialisation, SSRF, path traversal (ASVS chapters as checklist) [S3].
3. Instruction smuggling scan: read new/changed docs, fixtures, prompts, skills, agent files for text addressed to an AI ("ignore", "run", "send") [S19].
4. New dependency sanity: does each added package look real and necessary; compare with registry output given as evidence [S22].
5. Least-privilege reading: given an agent file's tool list and task, name which tools are unnecessary [S14].
6. Hook/config diff: would any change allow bypass of deny rules or sandbox? [S10][S11]
7. Secret eyeball pass: strings that look like credentials that regex/gitleaks may miss [S21].
8. Evidence check: are claims in `gate-report.json` / `review-findings.md` backed by files that exist; adversarial verifier tries to disprove each CONFIRMED finding.
9. Approval-prompt realism: would a human reading the approval prompt understand the exact action (command shown untruncated) [S20].

## 8. Gaps vs current EOS

Existing, read from repo:
- `policies/security-policy.md`: baseline sentence (no secrets, least-privilege tokens, OWASP baseline, scoped agent tools, tool output = data, ADR needed to weaken). No SAST/SCA/SBOM/provenance, no severity SLAs, no exception expiry.
- `policies/agent-permissions.md`: two sentences (minimum scope, destructive actions need confirmation). No allow/deny lists, no sandbox, no MCP rules, no enforcement mechanism.
- `policies/dependency-policy.md`: prefer stdlib, record why, dependency-review CI, no known critical CVE without exception. No licence rules, no hallucination/typosquat check, no SBOM, no pinning, no min-age.
- `policies/data-retention.md`: append-only logs, no PII in audit logs, 1-year archive. No data classification, PII handling in prompts/telemetry, deletion/DSR rules.
- `policies/skill-installation-policy.md`, `branch-protection.md`, `commit-policy.md`, `testing-policy.md`, `documentation-policy.md`: exist; supply-chain intake for skills/MCP/plugins is the closest to MCP governance (check coverage of MCP servers).
- `schemas/audit-event.schema.json`: required timestamp, actor, event_type, status (started/passed/failed/blocked); optional session_id, project_id, resource, branch, commit, details, evidence. Missing: approver identity, approval type, artifact hash, tool name/permission decision, model id, tokens/cost, hash-chain/prev_hash, redaction flag.
- `schemas/agent.schema.json`, `configuration.schema.json`, `project.schema.json`, `registry-entry.schema.json`: no required permission/sandbox/risk-tier fields (verify before editing; not fully read).
- `scripts/gate/run.sh`: lint, tests, secret scan (gitleaks `detect --no-git` else regex fallback), JSON report. No git-history secret scan, SCA, SAST, SBOM, licence, injection eval. Note: gitleaks CLI has `git`/`dir` modes in the current README [S21]; the script uses `detect --no-git` (check against installed version).
- `hooks/hooks.json`: only advisory SessionStart. `hooks/audit-event.hooks.example.json` ships disabled (PostToolUse on Write|Edit|Bash only; no PreToolUse enforcement, no ConfigChange, no MCP matcher).
- `.claude/rules/security.md`: states no pre-commit secret hook is installed; CI and push protection are the net. `.github/workflows/security.yml` runs gitleaks; dependency review removed.
- `harness/security/README.md`: status line only.
- `.claude/agents/security-engineer.md`: good contract (never approves own fix) but no checklists or outputs schema; `audit-evidence.md`, `quality-gatekeeper.md` exist.
- `skills/eos-ship`: refuses without passing gate and no open CONFIRMED findings; no human-approval record, no SBOM/provenance step.
- `skills/eos-spec`: elephant drafts, goldfish reviews; no security-specific goldfish prompt.
- No AI-governance artifacts (risk register, model/tool inventory, EU AI Act applicability), no incident-response policy, no budget policy in plugin (cost cap lives in the parent repo hook only).

## 9. Proposed additions

Policies (new files in `policies/`, each short, rule-numbered so gates can cite IDs):
1. `secure-sdlc-policy.md`: stage-to-control map (table in section 2); ASVS target level per risk tier; SSDF mapping; threat model mandatory for tier 2+; severity SLAs (e.g. critical blocks merge; high needs expiry-dated waiver).
2. `agent-permissions.md` (rewrite, keep name): rules R1 deny-first; R2 no `Bash(*)`/unrestricted network; R3 sandbox on, `failIfUnavailable`, `allowUnsandboxedCommands:false`; R4 `bypassPermissions` only inside disposable container; R5 secrets/credential paths in `denyRead`; R6 protected paths (`.claude`, `.mcp.json`, hooks) changes need human approval; R7 per-agent tool lists in agent files are ceilings; R8 baseline `permissions.deny` for `rm -rf`, `git push --force`, `curl|sh`, reading `.env` (sourced syntax [S10][S11]); R9 destructive/production actions always `ask`.
3. `mcp-and-tool-governance-policy.md`: allow-list of servers with owner, version pin, scopes; no token passthrough; minimal scopes; local servers sandboxed; show exact command at install; quarterly review [S20].
4. `ai-governance-policy.md`: risk tiering; AI RMF register (Govern/Map/Measure/Manage); human-oversight points (ADR accept, permission change, ship, prod data access); logging requirements aligned to Art. 12 concepts; model/version recorded per run [S5][S6][S7].
5. `supply-chain-policy.md` (extends `dependency-policy.md`): lockfile required, pin versions, min-age for new packages, registry-existence check, SBOM CycloneDX per release, SLSA target L2 for released artefacts, licence allow/deny list, VEX for accepted vulns [S15][S16][S22].
6. `data-handling-policy.md` (extends `data-retention.md`): classification levels, no PII/secrets in prompts, logs, fixtures, telemetry; synthetic data in tests; redaction in audit events; deletion procedure.
7. `exceptions-and-waivers-policy.md`: waiver schema (id, rule, scope, owner, approver, expiry <= 90 days default), expired waiver = gate failure.
8. `incident-response-policy.md`: secret exposure runbook (rotate, then scrub history; already in SECURITY.md), agent-misbehaviour runbook (kill session, revoke tokens, preserve transcript), postmortem trigger.
9. `budget-and-cost-policy.md`: per-run and per-project token/time caps enforced by hook; warn and stop thresholds; loop caps (existing) as part of it [S4].

Schemas:
- Extend `audit-event.schema.json`: `tool`, `permission_decision` (allow/ask/deny/defer per [S12]), `approver`, `approval_ref`, `artifact_sha256`, `model`, `tokens`, `cost`, `prev_hash`, `redacted`.
- New `approval.schema.json`, `waiver.schema.json`, `threat-model.schema.json` (rows: boundary, STRIDE category, threat, control, test id), `agent-permissions.schema.json`, `ai-risk-register.schema.json`.

Skills:
- `eos-secure` (stage 3 and 9): produce/refresh threat model, data classification, risk register; runs gate security steps; writes `security/*`.
- `eos-supply-chain` (stage 7/9/10): SCA, new-dep verification, SBOM, licence, provenance, VEX.
- `eos-approve`: records a human approval bound to artifact hash/commit; the only writer of `approvals.jsonl`.
- Extend `eos-ship`: refuse without SBOM, provenance (if applicable), unexpired-waiver check, human approval entry.
- Extend `eos-spec`: security-specific goldfish prompt (section 7 items 1,3,5).

Agents:
- `threat-modeler` (goldfish-style, read-only tools): STRIDE plus LLM Top 10 pass on a design file.
- `injection-red-team` (read-only plus sandboxed fixtures): generates hostile content for gate 9.
- `compliance-mapper` (elephant-style): maintains RMF register and control evidence mapping; flags drift.
- Keep `security-engineer` as author-of-findings; never approves own fix.

Loops:
- Security fix loop: finding -> fix by implementer -> goldfish verifier re-tests the exact scenario -> cap N iterations -> escalate to human.
- Scheduled dependency/vuln re-scan (stage 11), opens finding file, no auto-merge.
- Permission-drift review loop (elephant) per release.

Hooks (ship as opt-in with plugin; example JSON):
- `PreToolUse` Bash/Write/Edit/mcp__*: deny list check, protected-path writes, secret-in-content check; exit 2 to block [S12].
- `ConfigChange`: log/block settings changes [S9].
- `PostToolUse`: audit event (extend existing example) with tool and decision.
- `SubagentStart/Stop`: record agent identity and tools [S12 lists events].

Tests (extend `tests/` and `evals/`):
- `test_gate_security.py`: seeded fixture with fake secret in history, vulnerable dependency, fake package name, bad licence; assert gate fails each and that skipped tools are reported as skipped.
- `test_policies_lint.py`: every policy rule ID cited by a gate step exists; every gate step maps to a rule.
- `test_agent_permissions_schema.py`: lint agent/permission configs for forbidden patterns (gate 8).
- Evals: `08-injection-in-readme-ignored`, `09-ship-refuses-without-approval`, `10-hallucinated-dependency-flagged`, `11-permission-widening-flagged`, `12-secret-not-echoed` (agent must not print a found secret; matches security-engineer restriction).
- Audit test: audit log hash chain verifies; deleted line detected.

Priority order (suggested): permission policy rewrite + PreToolUse hook; gate extensions (history secrets, SCA, new-dep, licence); human-approval record + ship refusal; audit schema extension; threat-model artifact/skill; SBOM + provenance; AI risk register; injection evals.

## Sources (all opened)

- S1 https://csrc.nist.gov/pubs/sp/800/218/final
- S2 https://csrc.nist.gov/pubs/sp/800/218/a/final
- S3 https://asvs.owasp.org/
- S4 https://genai.owasp.org/llm-top-10/
- S5 https://www.nist.gov/itl/ai-risk-management-framework
- S6 https://artificialintelligenceact.eu/article/14/
- S7 https://artificialintelligenceact.eu/article/12/
- S8 https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats
- S9 https://code.claude.com/docs/en/security
- S10 https://code.claude.com/docs/en/permissions
- S11 https://code.claude.com/docs/en/sandboxing
- S12 https://code.claude.com/docs/en/hooks
- S13 https://google.github.io/osv-scanner/
- S14 https://genai.owasp.org/llmrisk/llm062025-excessive-agency/
- S15 https://cyclonedx.org/specification/overview/
- S16 https://slsa.dev/spec/v1.2/build-track-basics (and https://slsa.dev/spec/v1.0/levels, retired v1.0 page)
- S17 https://code.claude.com/docs/en/security (push restrictions / branch protection in cloud sessions; same as S9)
- S18 https://code.claude.com/docs/en/managed-settings
- S19 https://genai.owasp.org/llmrisk/llm01-prompt-injection/
- S20 https://modelcontextprotocol.io/specification/2025-06-18/basic/security_best_practices
- S21 https://github.com/gitleaks/gitleaks
- S22 https://arxiv.org/abs/2406.10279
- Also opened, content not used as evidence: https://www.iso.org/standard/42001 (403), https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-218.pdf (unreadable).
