# Workflows

Index of the workflow pages. The factory pipeline is defined by [`scripts/factory/stages.yaml`](../scripts/factory/stages.yaml); details per stage are in [factory-stages/README.md](factory-stages/README.md).

## Stage map

| # | Stage | Runs | Exit check | Detail |
|---|---|---|---|---|
| 1 | requirements | eos-init, requirements-analyst | prd_lint.py, verdict.py check | [stage 1](factory-stages/README.md#stage-1-requirements) |
| 2 | design | eos-spec | design-gate.sh --no-verdict | [stage 2](factory-stages/README.md#stage-2-design) |
| 3 | design review | spec-review-loop.sh, design-goldfish, design-elephant | design-gate.sh | [stage 3](factory-stages/README.md#stage-3-design-review) |
| 4 | adr | eos-adr, design-goldfish, human accept | adr_lint.py, approvals-check.py per ADR | [stage 4](factory-stages/README.md#stage-4-adr) |
| 5 | tasks | eos-build-loop (planning) | tasks_lint.py, trace.py | [stage 5](factory-stages/README.md#stage-5-tasks) |
| 6 | build | eos-build-loop, build-fix-loop.sh | guard-tests.sh, run.sh --quick | [stage 6](factory-stages/README.md#stage-6-build) |
| 7 | qa gate | gate/run.sh | run.sh --report, overall pass | [stage 7](factory-stages/README.md#stage-7-qa-gate) |
| 8 | review | eos-review, code-goldfish, design-elephant | findings_lint.py, verdict.py check | [stage 8](factory-stages/README.md#stage-8-review) |
| 9 | validate | eos-validate, plan-goldfish | validation.md, waiver-check.py | [stage 9](factory-stages/README.md#stage-9-validate) |
| 10 | ship | eos-ship, eos-approve, human ship approval | ship-check.sh | [stage 10](factory-stages/README.md#stage-10-ship) |
| 11 | monitor | eos-ship (monitor), eos-incident | postmortem.py or "no incident" | [stage 11](factory-stages/README.md#stage-11-monitor) |
| 12 | retro | metrics/dora.py | retro.md, dora.py | [stage 12](factory-stages/README.md#stage-12-retro) |

## Pages

- [factory-stages](factory-stages/README.md): the 12 stages with entry, exit, loops, escalation and review points.
- [end-to-end-development](end-to-end-development/README.md): the earlier narrative pipeline map and project profile; the factory stage pages supersede its stage numbering where they differ.
- [project-initialization](project-initialization/README.md), [specification-driven-development](specification-driven-development/README.md), [autonomous-development](autonomous-development/README.md), [code-review](code-review/README.md), [testing](testing/README.md), [deployment](deployment/README.md), [session-organization](session-organization/README.md): topic workflows.
