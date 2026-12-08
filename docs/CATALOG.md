# Factory Catalog

EOS ships its own skills and agents for every stage of the pipeline.
The external ones listed here are optional companions. Nothing third-party is vendored.
CC-BY-SA items are reference-only. Source of truth: `registry/factory-catalog.yaml` (last reviewed 2026-12-08).

## Licence rule

- MIT and Apache-2.0 items may be vendored, with a LICENSE file and attribution in THIRD_PARTY_NOTICES.md.
- Share-alike (CC-BY-SA) items and anything with `licence_verified: false`: reference only, never vendor.

## Catalog

| Stage | EOS skill | EOS agents | Companion | Repo | Licence | Why |
|---|---|---|---|---|---|---|
| 1 Requirements | eos-init | requirements-analyst, prd-goldfish | brainstorming | obra/superpowers | MIT | Turns a vague idea into questions and a design before any code. |
| 1 Requirements | eos-init | requirements-analyst, prd-goldfish | /speckit.clarify | github/spec-kit | MIT | Surfaces underspecified areas in a requirement. |
| 1 Requirements | eos-init | requirements-analyst, prd-goldfish | BMAD analyst and PM roles | bmad-code-org/BMAD-METHOD | MIT | Role prompts for requirements and product framing. |
| 1 Requirements | eos-init | requirements-analyst, prd-goldfish | Kiro specs (EARS requirements) | kiro.dev (docs) | docs, n/a (not verified) | Concept: EARS-style requirements in requirements.md. |
| 2 Specification | eos-spec | spec-writer | /speckit.specify | github/spec-kit | MIT | Writes a feature spec from a plain description. |
| 2 Specification | eos-spec | spec-writer | /speckit.constitution | github/spec-kit | MIT | Records project principles the spec must respect. |
| 2 Specification | eos-spec | spec-writer | Kiro specs (requirements/design/tasks) | kiro.dev (docs) | docs, n/a (not verified) | Concept: three-file spec layout. |
| 3 Plan review | eos-spec | design-goldfish, design-elephant, plan-goldfish | /speckit.analyze | github/spec-kit | MIT | Cross-checks spec, plan and tasks for gaps. |
| 3 Plan review | eos-spec | design-goldfish, design-elephant, plan-goldfish | architect-reviewer | VoltAgent/awesome-claude-code-subagents | MIT | Independent review of a design before build. |
| 3 Plan review | eos-spec | design-goldfish, design-elephant, plan-goldfish | writing-plans | obra/superpowers | MIT | Checks a plan is concrete enough to execute. |
| 4 Architecture and ADR | eos-adr | software-architect | architect-reviewer | VoltAgent/awesome-claude-code-subagents | MIT | Reviews architecture choices and trade-offs. |
| 4 Architecture and ADR | eos-adr | software-architect | /speckit.plan | github/spec-kit | MIT | Produces a technical plan from a spec. |
| 4 Architecture and ADR | eos-adr | software-architect | BMAD architect role | bmad-code-org/BMAD-METHOD | MIT | Architect role prompt and design workflow. |
| 5 Task planning | eos-build-loop | task-planner, plan-goldfish | writing-plans | obra/superpowers | MIT | Breaks work into small, verifiable steps. |
| 5 Task planning | eos-build-loop | task-planner, plan-goldfish | /speckit.tasks | github/spec-kit | MIT | Generates an ordered task list from a plan. |
| 5 Task planning | eos-build-loop | task-planner, plan-goldfish | executing-plans | obra/superpowers | MIT | Runs a written plan step by step with checkpoints. |
| 6 Implementation | eos-build-loop, eos-tdd, eos-refactor | implementer, backend-engineer, frontend-engineer, data-engineer, ai-ml-engineer | subagent-driven-development | obra/superpowers | MIT | One fresh subagent per task with review between. |
| 6 Implementation | eos-build-loop, eos-tdd, eos-refactor | implementer, backend-engineer, frontend-engineer, data-engineer, ai-ml-engineer | /speckit.implement | github/spec-kit | MIT | Executes the task list. |
| 6 Implementation | eos-build-loop, eos-tdd, eos-refactor | implementer, backend-engineer, frontend-engineer, data-engineer, ai-ml-engineer | using-git-worktrees | obra/superpowers | MIT | Isolated worktrees for parallel branches. |
| 6 Implementation | eos-build-loop, eos-tdd, eos-refactor | implementer, backend-engineer, frontend-engineer, data-engineer, ai-ml-engineer | wshobson agents and plugins | wshobson/agents | MIT | Large set of language and domain agents. |
| 6-7 Testing | eos-tdd, eos-build-loop, eos-test-design | test-engineer, qa-engineer, test-runner | test-driven-development | obra/superpowers | MIT | Enforces red, green, refactor. |
| 6-7 Testing | eos-tdd, eos-build-loop, eos-test-design | test-engineer, qa-engineer, test-runner | test-automator | VoltAgent/awesome-claude-code-subagents | MIT | Builds automated test suites. |
| 6-7 Testing | eos-tdd, eos-build-loop, eos-test-design | test-engineer, qa-engineer, test-runner | qa-expert | VoltAgent/awesome-claude-code-subagents | MIT | Test planning and quality strategy. |
| 6-7 Testing | eos-tdd, eos-build-loop, eos-test-design | test-engineer, qa-engineer, test-runner | /speckit.checklist | github/spec-kit | MIT | Quality checklist for requirements. |
| 6-7 Debugging | eos-debug | debugger | systematic-debugging | obra/superpowers | MIT | Root-cause process before any fix. |
| 6-7 Debugging | eos-debug | debugger | debugger | VoltAgent/awesome-claude-code-subagents | MIT | Agent persona for isolating failures. |
| 7 QA gate | eos-build-loop, eos-verify, eos-validate | test-runner, quality-gatekeeper | verification-before-completion | obra/superpowers | MIT | No done claim without fresh evidence. |
| 7 QA gate | eos-build-loop, eos-verify, eos-validate | test-runner, quality-gatekeeper | static-analysis | trailofbits/skills | CC-BY-SA-4.0 | Static analysis workflows (reference only). |
| 7 QA gate | eos-build-loop, eos-verify, eos-validate | test-runner, quality-gatekeeper | /speckit.checklist | github/spec-kit | MIT | Checks requirement quality before sign-off. |
| 8 Code review | eos-review | code-reviewer, adversarial-verifier, code-goldfish | requesting-code-review | obra/superpowers | MIT | Structured request for review of a change. |
| 8 Code review | eos-review | code-reviewer, adversarial-verifier, code-goldfish | receiving-code-review | obra/superpowers | MIT | Handles review feedback with verification. |
| 8 Code review | eos-review | code-reviewer, adversarial-verifier, code-goldfish | code-review | anthropics/claude-plugins-official | unverified (per plugin) (not verified) | Official review plugin. |
| 8 Code review | eos-review | code-reviewer, adversarial-verifier, code-goldfish | code-reviewer | VoltAgent/awesome-claude-code-subagents | MIT | Agent persona for diff review. |
| 8-9 Security | eos-review, eos-validate, eos-threat-model | security-engineer, adversarial-verifier, threat-modeler | differential-review | trailofbits/skills | CC-BY-SA-4.0 | Security-focused review of changes (reference only). |
| 8-9 Security | eos-review, eos-validate, eos-threat-model | security-engineer, adversarial-verifier, threat-modeler | insecure-defaults | trailofbits/skills | CC-BY-SA-4.0 | Finds unsafe default configuration (reference only). |
| 8-9 Security | eos-review, eos-validate, eos-threat-model | security-engineer, adversarial-verifier, threat-modeler | security-auditor | VoltAgent/awesome-claude-code-subagents | MIT | Agent persona for security audit. |
| 8-9 Security | eos-review, eos-validate, eos-threat-model | security-engineer, adversarial-verifier, threat-modeler | security-scanning | wshobson/agents | MIT | Security scanning plugin in the collection. |
| 9 Performance | eos-validate | performance-engineer | performance-engineer | VoltAgent/awesome-claude-code-subagents | MIT | Agent persona for profiling and tuning. |
| 9 Performance | eos-validate | performance-engineer | wshobson agents and plugins | wshobson/agents | MIT | Performance-related agents in the collection. |
| 9 Supply chain | eos-validate | dependency-auditor | supply-chain-risk-auditor | trailofbits/skills | CC-BY-SA-4.0 | Dependency risk review (reference only). |
| 9 Supply chain | eos-validate | dependency-auditor | semgrep-rule-creator | trailofbits/skills | CC-BY-SA-4.0 | Custom Semgrep rules (reference only). |
| 10 Documentation | eos-ship | technical-writer | docx | anthropics/skills | see repo (document skills may be source-available, not open source) (not verified) | Word document output. |
| 10 Documentation | eos-ship | technical-writer | pdf | anthropics/skills | see repo (document skills may be source-available, not open source) (not verified) | PDF output. |
| 10 Documentation | eos-ship | technical-writer | pptx | anthropics/skills | see repo (document skills may be source-available, not open source) (not verified) | Slide deck output. |
| 10 Release | eos-ship, eos-approve | release-manager, devops-engineer, cloud-engineer | finishing-a-development-branch | obra/superpowers | MIT | Merge, PR or discard options at branch end. |
| 10 Release | eos-ship, eos-approve | release-manager, devops-engineer, cloud-engineer | commit-commands | anthropics/claude-plugins-official | unverified (per plugin) (not verified) | Commit and PR helper commands. |
| 10 Release | eos-ship, eos-approve | release-manager, devops-engineer, cloud-engineer | pr-review-toolkit | anthropics/claude-plugins-official | unverified (per plugin) (not verified) | PR review helpers. |
| 11 Operations | eos-ship, eos-incident | sre-engineer, failure-recovery, sre-reviewer | wshobson agents and plugins | wshobson/agents | MIT | Infra, incident and observability agents. |
| 12 Retrospective | eos-ship | retro-facilitator | BMAD epic retrospectives | bmad-code-org/BMAD-METHOD | MIT | Retrospective workflow after each epic. |
| any Orchestration | eos | engineering-lead, codebase-explorer, audit-evidence | dispatching-parallel-agents | obra/superpowers | MIT | Runs independent tasks in parallel. |
| any Orchestration | eos | engineering-lead, codebase-explorer, audit-evidence | agent-organizer | VoltAgent/awesome-claude-code-subagents | MIT | Coordinates multi-agent work. |
| any Orchestration | eos | engineering-lead, codebase-explorer, audit-evidence | skill-creator | anthropics/claude-plugins-official | unverified (per plugin) (not verified) | Helps author new skills. |

## How to add an entry

1. Edit `registry/factory-catalog.yaml`: add the entry under the right stage.
2. Keep `licence_verified` honest: `true` only if the licence is stated on the repo front page; otherwise `false`.
3. Update the table above to match.
4. Run `bash scripts/validate/all.sh`.
