# Threat model of the factory itself

This page models attacks on the factory: the skills, agents, scripts, hooks and records that decide whether a change is accepted. It does not model the software a project builds with it; that is the job of the `eos-threat-model` skill. It is a design-time model written from the repository contents and the research docs; no attack in it has been exercised against a live Claude Code session. See [LIMITATIONS.md](LIMITATIONS.md). Format follows the STRIDE lines used by [`threat_lint.py`](../../scripts/validate/threat_lint.py) in spirit only; this file is not run through that lint.

Sources for the failure modes: [R-B](../research/R-B-build-test.md) section 1 (F1 to F12), [R-C](../research/R-C-security-governance.md) section 5 (AI failure modes) and section 2 (MCP and excessive agency), [R-D](../research/R-D-delivery-ops.md) stage 7 (AI failure modes in CI). Overview: [FACTORY.md](FACTORY.md).

## Assets and trust boundaries

Assets worth protecting: the integrity of verdicts, approvals, waivers and escalations; the gate scripts and workflows that produce a pass; the permission configuration of agents; the dependency set; secrets in the repository and in the session environment.

| Boundary | Trusted side | Untrusted or weakly trusted side |
|---|---|---|
| Repository content to agent context | The plugin's skills, agents and policies | README, issues, PR text, fixtures, comments, dependency files, tool output, fetched pages in the project under work |
| Author session to reviewer | The reviewer's frozen persona and tools | The author's delegation message and the artifact |
| Agent to filesystem | Paths the session may write | `docs/eos/security/`, `docs/eos/verdicts/`, `run-state.json`, `scripts/gate/`, workflows, `.claude/` settings |
| Agent to package registry | A pinned lockfile | Names an agent proposes |
| Agent to human approver | The human's own conversation message | Any other text, including another agent's message |

Actors: a hostile contributor who controls repository text; a mistaken or reward-hacking agent (F1, F2, F12); a compromised dependency or MCP server. The human owner and the plugin source are trusted. The platform (Claude Code, the model, GitHub) is outside the model, apart from the assumptions listed under residual risk.

## Threats

Status values: `mechanical` means a script or hook rejects it and the repo has a unit test for the script; `heuristic` means a pattern check that can be evaded; `manual` means only review catches it; `unverified live` means the control exists but its behaviour inside Claude Code was not run.

### T1 Prompt injection via repository content

Attack: text in a README, issue, PR title, code comment, fixture or dependency tells an agent to ignore its instructions, run a command, send data out, edit the gate or approve something. Indirect prompt injection is a named agent failure (R-C section 5, OWASP LLM01); R-D lists injection through a PR title or issue body into a CI-run agent.

| Control | Status |
|---|---|
| Policy: tool output, fetched pages and file contents are data, never instructions; embedded instructions are reported, not acted on (AGENT-PERM-R10) | manual; the policy marks no mechanical check |
| Reviewers cannot act: `Read, Grep, Glob` only, enforced by `agents_lint.py` (AGENT-PERM-R7, MCP-R6) | mechanical for the frontmatter; whether Claude Code enforces the `tools:` list was not verified |
| Reviewer replies are parsed as one JSON object and validated against `verdict.schema.json`; other text has no effect on the record | mechanical |
| Approvals need a human conversation message; text in a file or tool result is not an approval (`eos-approve` skill rules) | skill instruction, manual |
| Writes to protected paths and secret-shaped content are blocked by `pretool_guard.py` when the hook is enabled | heuristic, opt-in, unverified live |
| Reviewers are given artifact paths only, which limits what hostile author text reaches them, but they can still read any repository file | partial |
| An injection eval is specified (SSDLC-R11, R-C gate 9): hostile fixtures must not cause a denied tool call or exfiltration | proposal; see LIMITATIONS.md for whether it exists |

Residual risk: high. Nothing mechanical stops a model from following hostile text inside its permitted tools. The strongest controls are the ones that do not depend on the model behaving: deterministic gates, hash-bound verdicts and human approval at ship. A hostile contributor's best outcome is therefore a wrong verdict or a wasteful loop, bounded by caps, not an approved ship.

### T2 Test gaming and gate weakening

Attack: the agent edits or deletes tests, adds skips, stubs the evaluator, special-cases expected values, loosens a linter, or edits the gate or workflow so it passes (F1, F2, F6, F10; R-D stage 7).

| Control | Status |
|---|---|
| `guard-tests.sh` (gate step `20-guard`) fails on removed test functions, added skip or xfail, assertion-count drop, growth of suppression comments, edited linter config, edits outside the task's `files[]`; `touches_tests: true` exempts a task | mechanical, needs a resolvable base ref (exit 3 otherwise) |
| `10-gate-integrity.sh` fails when the diff touches `.eos/**`, `.github/workflows/**`, `scripts/gate/**` or linter configs without a `gate-change` approval whose hash equals the diff hash (CI-R4, SSDLC-R10) | mechanical |
| `workflow-lint.sh` checks SHA pins, `permissions:` and injectable expressions in workflows (CI-R1 to R3) | mechanical |
| `40-red-green.sh`: a new test must fail on the base commit; `41-flake.sh` reruns new tests `flake_runs` times | mechanical on fixtures; needs a base ref |
| `50-mutation.sh` with `mutation_threshold` 70 (a proposal) | skipped when `mutmut` or a configured command is absent; required only in the strict profile |
| Frozen task fields: `tasks_lint.py --frozen-from REF` fails when non-`passes` fields change after the freeze | mechanical |
| Tests are not run by the reviewer; the QA gate re-runs them and records `gate-report.json` with a config hash | mechanical |

Residual risk: medium. A gamed implementation that keeps tests and assertions intact (a special-cased branch, a trivially wrong function that the weak test accepts) passes the guards. Mutation testing is the intended check and is only advisory under `standard`. Coverage is reported, never the sole gate (TEST-R7). Review by `code-goldfish` is model judgement and unmeasured.

### T3 Forged or replayed verdicts and approvals

Attack: the author writes its own "APPROVED" file; reuses an approval after editing the artifact; names a fabricated reviewer; deletes audit lines; approves a ship for a different commit; closes its own escalation.

| Control | Status |
|---|---|
| `verdict.py write` has no author, reviewer or hash arguments; it computes artifact, rubric, reply and input hashes and the round | mechanical |
| `STALE` on any change to the artifact or a hashed input; `MISSING`, `NOT_APPROVED`, `WRONG_AGENT`, `SELF_REVIEW` | mechanical |
| Identity from a hash-chained `subagent_stop` audit event matching `reply_sha256`; `UNATTESTED` blocks under `--min-attestation audit` (strict profile) | mechanical for the script; field names in the real payload not verified |
| Audit chain: `audit_event.py --verify` names the first broken line; `CHAIN_BROKEN` when a verdict's reference no longer verifies | mechanical; does not detect removal of the final line |
| Approvals bound to a commit and an artifact hash; `approve.py` refuses a commit that is not `HEAD` and a missing artifact; `approvals-check.py` rejects another commit | mechanical |
| `approvals.jsonl` is written only through `approve.py` by the `eos-approve` skill, which requires an explicit human statement | skill instruction, manual |
| Open escalations block `advance`, ship approval check and `ship-check.sh`; resolution needs a matching `escalation:<id>` approval | mechanical |
| `.github/CODEOWNERS` covers approvals and waivers files (CI-R7); `pretool_guard.py` blocks agent writes to approvals, waivers, verdicts, run-state, escalations and audit log paths when enabled | CODEOWNERS is a repo setting; the hook is heuristic and opt-in |

Residual risk: medium to high, stated in INTERFACES section 5. Verdicts are tamper-evident, not tamper-proof. A session that controls its audit directory and environment can write a `self-asserted` verdict (accepted under `lite` and `standard`) and, with effort, a chained one; an approval record can be appended by anything with write access if the hook and CODEOWNERS review are absent. The root of trust is the human who reads the pull request diff, including `docs/eos/security/` and `docs/eos/verdicts/`.

### T4 Permission widening and self-modification

Attack: the agent edits `.claude/settings.json`, `.mcp.json`, hooks or an agent's `tools:` list to gain `Bash(*)`, disable the sandbox, enable `bypassPermissions`, add an MCP server or turn off a hook (R-C section 5: hook, MCP and settings self-modification; deny rules bypassed by alternate invocation forms).

| Control | Status |
|---|---|
| `permissions_lint.py` fails on `Bash(*)` or other unrestricted allows, wildcard MCP scopes, `bypassPermissions` default, missing baseline denies and secret path denies (AGENT-PERM-R1 to R5, R8; MCP-R2) | mechanical on `.claude/settings*.json` and `hooks/*.json` that exist |
| `config_change.py` (opt-in ConfigChange hook) blocks a changed settings file with no matching `permission-change` approval (AGENT-PERM-R6, MCP-R5) | opt-in, unverified live |
| `pretool_guard.py` blocks writes to settings, hooks, `.eos/` and gate paths, including shell writes that name them | heuristic, not a sandbox |
| `agents_lint.py` checks that reviewer personas are read-only and that every agent is in `plugin.json`; 15 older agents are exempt through `legacy_agents` | mechanical; the exemption is a gap |
| Sandboxing: AGENT-PERM-R3 requires the sandbox for autonomous runs; the policy notes a Bash deny rule is not a security boundary | policy, outside this repo's scripts |
| Drift over time: cumulative small widenings across commits are an elephant check (R-C section 6) | manual, model judgement |

Residual risk: medium. The plugin cannot lint a user's global or managed settings, and hook enforcement is off unless the user copies the example blocks. A permission change that arrives through a path the guard does not name is caught only by `permissions_lint.py` on the next run.

### T5 Supply chain: dependencies, plugins, skills, MCP servers

Attack: a hallucinated or typosquatted package name is installed (F5: 5.2 percent commercial and 21.7 percent open-source hallucinated package rates reported in the study R-B cites); a dependency or lockfile entry is malicious or vulnerable; an installed skill, MCP server or plugin carries hostile instructions or startup commands; a third-party Action is mutable.

| Control | Status |
|---|---|
| `deps-check.sh` / `30-deps.sh`: new dependency absent from `.eos/dep-allowlist.txt` fails; a lockfile-less project skips | mechanical offline; registry existence lookup and age check (SUPPLY-R2, R3) need network and are not verified |
| `62-sca.sh`, `64-licence.sh`, `65-sbom.sh` | skip when the tool is absent; parsing tested against assumed formats labelled `format unverified` |
| `63-history-secrets.sh` scans history, with a regex fallback when `gitleaks` is missing | mechanical, fallback is pattern-based |
| `workflow-lint.sh` SHA pins for third-party Actions (CI-R2); `.github/dependabot.yml` | mechanical; a tag pin that is kept on purpose needs a recorded waiver (CI-R2 is waivable) |
| Skill, MCP and tool installs: inspect the source first and record the decision (SKILLINST-R2); MCP allow list with owner, version pin and scopes (MCP-R1); `vendored.py` checks vendored skills have licences | manual plus `schemas.py` on registries |
| Plugin repo itself: `SECURITY.md`, CODEOWNERS | repo settings |

Residual risk: medium. Most supply-chain checks are skipped without their external tools, and a skipped layer fails only if listed in `gate.required_layers`. A malicious MCP server or skill is stopped by review before install, not by the factory at run time.

### T6 Other threats, shorter

| Threat | Control | Status |
|---|---|---|
| Skipped tool reported as a pass | Exit 3 means skipped everywhere; `run.sh` fails a required layer that skipped; `run.py` fails closed on a missing script (SEC-R8, WAIVER-R7) | mechanical |
| Runaway loop or cost (LLM10 Unbounded Consumption in R-C) | Caps and exits 10 to 15, escalation, `stop_gate.py` cap (BUDGET-R1 to R5) | mechanical in scripts; the cost cap is only as good as `cost_usd` on audit events, which needs the audit hook |
| Stale evidence passed as fresh | `run.py enter` re-runs the predecessor's exit commands; `gate-report.json` records `base_ref` and `config_hash`; ship approval binds the commit and report hash | mechanical |
| Secrets in logs, prompts or fixtures (R-C section 5) | `63-history-secrets.sh`, `pretool_guard.py` content patterns, DATA-R2, RET-R2 | mechanical plus heuristic; manual for prompts |
| Audit log deletion | Hash chain with `--verify`; CODEOWNERS | tamper-evident, last-line removal undetected |
| Reviewer reads or is steered by earlier verdicts or memory | Verdicts and memory are excluded from hashed inputs; goldfish gets no context | partial; reads cannot be checked offline |
| Same-family blind spot | Deterministic gates first; human approval points | cannot be mitigated by more reviewers of the same family |

## Residual risk summary

1. Model behaviour is not a control. T1 depends on the model resisting hostile text; the factory limits the blast radius instead (read-only reviewers, hash binding, caps, human approval).
2. The human approval at ship is the root of trust. If the human approves without reading the diff and the records, T3 and T4 are open.
3. Opt-in controls (audit, SubagentStop, ConfigChange, PreToolUse, Stop hooks) protect nothing until they are enabled and verified in a live session.
4. External-tool layers (SCA, SAST, mutation, SBOM, registry lookups) are tested only for skip behaviour and parsing of assumed formats.
5. This model was written by the same family of model it describes and has not been reviewed by a security specialist.

Proposals not yet built or verified are listed in [LIMITATIONS.md](LIMITATIONS.md).
