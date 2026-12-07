# Stage map: EOS skills vs best-in-class references

Researched 2026-12-07. For each stage: the EOS skill, the best-known public equivalents, their licence, and what EOS took from them. EOS vendors none of these; it borrows ideas in its own wording and recommends installing the originals alongside where they add something EOS does not do. Sources and the full research note: [`research_notes/2026-12-07-factory-v1.1-plan.md`](research_notes/2026-12-07-factory-v1.1-plan.md).

| Stage | EOS skill / mechanism | Best-in-class references | Licence | Taken into EOS | Install alongside? |
|---|---|---|---|---|---|
| 1 Requirements | `eos-init` | GitHub Spec Kit `/speckit.constitution`, `/speckit.specify`; Kiro requirements.md | MIT; Kiro docs | EARS acceptance criteria, `REQ-n` ids | Optional |
| 2 Plan + clarify | `eos-spec` | Spec Kit `/speckit.clarify`, `/speckit.plan`; superpowers brainstorming, writing-plans | MIT; MIT | Clarify batch before design; alternatives required | Optional |
| 3 Independent plan review | `eos-spec` + `scripts/goldfish/fresh-review.sh` | Elephant-goldfish model; fresh `claude -p` process | n/a | Separate process with no memory, settings or MCP; new reviewer each round | n/a |
| 4 Architecture | `eos-adr` | ADR practice (Nygard), Anthropic `engineering:architecture` skill | n/a | ADR template, supersede-not-drift rule | Optional |
| 5 Tasks + consistency | `eos-build-loop` + `scripts/validate/trace.py` | Spec Kit `/speckit.tasks`, `/speckit.analyze`; Kiro tasks.md | MIT | Mechanical PRD -> task -> test trace, orphan check | No (EOS covers) |
| 6 Build | `eos-build-loop`, `eos-tdd` | superpowers test-driven-development, subagent-driven-development | MIT | Red-green-refactor with `REQ-n` in tests; leaf subagents per task | Optional |
| 6-7 Debug | `eos-debug` | superpowers systematic-debugging | MIT | Reproduce, isolate, one hypothesis at a time, regression test | Optional |
| 7 QA gate | `scripts/gate/run.sh`, `build-fix-loop.sh`, `Stop` hook | superpowers verification-before-completion; Claude Code Stop hooks | MIT; docs | Capped loop with circuit breaker; Stop hook blocks on missing/failing/stale gate; `eos-verify` | No (EOS enforces) |
| 8 Review | `eos-review` | Anthropic `code-review`, `pr-review-toolkit` plugins | Anthropic marketplace | Parallel reviewers per concern plus an adversarial verifier | Yes: `code-review` as an extra reviewer |
| 8-9 Security | `eos-review`, `eos-validate` | Trail of Bits skills (differential-review, static-analysis, insecure-defaults, sharp-edges, variant-analysis); Anthropic `security-guidance` | CC BY-SA 4.0; Anthropic | Pass names and checklist ideas only (share-alike, so not vendored) | Yes, for security-sensitive projects |
| Guardrails | `PreToolUse` Bash guard | Claude Code PreToolUse hooks | docs | Deny force-push, `--no-verify`, hard reset on main, `rm -rf` of root/home/cwd | n/a |
| 10-12 Ship, monitor, retro | `eos-ship` | superpowers finishing-a-development-branch; Anthropic `commit-commands` | MIT; Anthropic | Readiness table that refuses on a failing or stale gate | Optional |

## Agents per stage

Every stage now has at least one EOS agent (30 in total, with model tiers), and the full per-stage list of companion skills and agents with licences is in [`CATALOG.md`](CATALOG.md) / `registry/factory-catalog.yaml`. `scripts/validate/agents_lint.py` fails if a stage loses its agent.

## Installing the companions

```text
/plugin install superpowers@claude-plugins-official   # MIT: TDD, debugging, planning skills
/plugin marketplace add trailofbits/skills             # CC BY-SA 4.0: security audit skills
/plugin menu                                           #   then pick differential-review, static-analysis, ...
```

The two commands above were copied from each project's README on 2026-12-07. Anthropic's `code-review` plugin is in the official marketplace; install it from `/plugin menu`. Recheck the READMEs if a command fails. If two plugins both trigger on the same request, invoke the one you want by its full name (`/engineering-os:eos-tdd`).

## What is deliberately not copied

- No third-party skill text is vendored in this change. Trail of Bits skills are share-alike, so copying them would change this repo's licence terms for those files.
- Spec Kit's command set is not reproduced one to one: EOS keeps one `docs/eos/` folder per project and a 12-stage router rather than per-feature spec folders.
