# Factory demo: one request through all 12 stages

A committed worked example of the factory chain (`docs/factory/INTERFACES.md` section 9). The request in
`request.md` (fix the seeded median bug in `examples/sample-app`) is taken from stage 1 to stage 12 by
`scripts/factory/run.py walk --dry-run`. No model ran, no network was used, nothing was deployed.

## Replay

    python3 scripts/factory/run.py walk --walk examples/factory-demo/walk.json --dry-run

The walk copies `examples/sample-app` to a temp directory, then for each stage places the recorded files, runs
the real stage exit commands from `scripts/factory/stages.yaml` and `advance`. It exits 0 only if all 12 stages
pass. Add `--workdir DIR --keep` to inspect the result (`DIR/docs/eos/`). `tests/test_e2e_factory.py` replays it
and then breaks the result on purpose to show each gate fails closed.

## What is hand-authored and what is real

Hand-authored stand-ins (written by a person for this example; NO MODEL WAS RUN to produce them):
- `recorded/replies/*.txt`: the four reviewer replies (requirements-analyst, design-goldfish, design-elephant,
  code-goldfish). They are canned text in the reply shape `verdict.py write` reads.
- `recorded/docs/PRD.md`, `design.md`, `test-plan.md`, `slo.md`, `threat-model.md`, `adr/ADR-0001-*.md`,
  `features.json` (and `features.after-build.json`, the same tasks with `passes: true`), `build-log.md`,
  `review-findings.md`, `validation.md`, `ship-report.md`, `retro.md`, `flags.json`, `CHANGELOG.md`.
  The build log is written by hand: the build loop did not run.
- `recorded/docs/security/sbom.cdx.json`: a minimal CycloneDX file with no components. `syft` was not run; the
  app has no third-party dependencies.
- The fix itself in `recorded/patched/` is `examples/sample-app/expected/fix.patch` applied, plus three added tests
  (`test_median_even_with_negative_values`, `test_median_even_does_not_mutate_input`,
  `test_median_large_list_is_fast`; the gate's red-green layer needs new tests that fail on the base).
- `recorded/rubrics/` are copies of `policies/requirements-policy.md`, `policies/design-review-policy.md` and
  `templates/governance/goldfish-code-rubric.md`, placed in the project because `verdict.py` reads the rubric
  from the project root.

Real outputs of the real scripts (produced by the walk, copied by `record.py`; they change in timestamps, run id
and commit shas each run):
- `recorded/outputs/verdicts/*.json`: written by `verdict.py write` from the recorded replies.
- `recorded/audit/subagent-stops.jsonl`: hash-chained `subagent_stop` events written by running
  `scripts/hooks/subagent_stop.py` on each recorded reply, so the verdicts carry `attestation: audit`. The
  `agent_id` and session id values in it are invented for the example.
- `recorded/outputs/approvals.jsonl`: written by `approve.py write` (ADR-0001 and ship, both bound to a commit and
  the artifact hash). The approver `maintainer` is a stand-in for a human; the walk cannot prompt one.
- `recorded/outputs/gate-report.json`, `run-state.json`, `walk-result.json`, `ship-check.txt`,
  `walk-transcript.txt`.
- `project/` is the post-ship tree from the same run: sample app, fix, and `docs/eos/`. It has no `.git` and no
  walk `.gitignore` (which would hide `observability/`, where the verdict audit events live), so `ship-check.sh`
  cannot run on it in place; it runs in the walk's temp repo.

`expected/` holds the checks the tests compare against: `walk-result.expected.json` (exit code of every step and
`advance` per stage) and `ship-check.expected.txt`.

## Stage by stage

| Stage | Recorded input | Real check |
|---|---|---|
| 1 requirements | PRD, reply, rubric | `prd_lint.py`, `verdict.py write` then `check` |
| 2 design | design, test plan, SLO, threat model | `design-gate.sh --no-verdict` |
| 3 design review | two replies | `design-gate.sh` with goldfish and elephant verdicts; a commit of the docs |
| 4 adr | ADR-0001 | `adr_lint.py`, `approve.py write` (scope `adr:1`), `approvals-check.py` |
| 5 tasks | `features.json` | `tasks_lint.py`, `trace.py` |
| 6 build | patched app, changelog, version | `guard-tests.sh`, `run.sh --quick` |
| 7 qa gate | SBOM stand-in | `run.sh --report docs/eos/gate-report.json` (red-green, flake, SAST, secret scan) |
| 8 review | findings, reply | `findings_lint.py`, `verdict.py check` |
| 9 validate | `validation.md` | `waiver-check.py` |
| 10 ship | ship report | `approve.py write` (scope `ship`), `ship-check.sh` |
| 11 monitor | none | ship report states "no incident" (no postmortem) |
| 12 retro | `retro.md` | `dora.py` |

## Known limits of the example

- The ADR approval is written by a `run` step calling `approve.py` directly, not the walk's `approve` key. The
  runner substitutes `{commit}` in the stage 4 check with the commit recorded at the last `advance`, and the
  `approve` key first makes a new commit, so the two never match. The walk therefore commits the docs at the end
  of stage 3 and approves at that same HEAD.
- The review findings name `base: HEAD~1`, which is the first commit of the walk's temp repo at stage 8.
- The "no incident" line is recorded, not observed: there was no deployment and no monitoring window.
- Reviewer replies are not independent: the same person wrote the artifacts and the replies.

## Re-recording

    python3 examples/factory-demo/record.py

Replaces `recorded/outputs/` and `project/` from a fresh walk. It does not touch authored inputs.
