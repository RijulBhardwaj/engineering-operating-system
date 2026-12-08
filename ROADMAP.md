# Roadmap

Things deliberately not built, with the reason. Nothing here is promised for a date.

| Item | Why it is not built | What would trigger it |
|---|---|---|
| Custom multi-agent orchestration engine (`harness/core`, `harness/execution`) | The platform's Agent and Workflow tools already dispatch subagents; a parallel engine would be duplicate infrastructure. | A concrete limit of those tools that blocks a real project. |
| Always-on process monitor and automatic recovery (`harness/process_monitor`, `harness/recovery`) | Needs a persistent host this project does not have. `scripts/health/process-check.sh` is the on-demand substitute. | A host that can run a daemon, and a real stalled-job incident. |
| Scheduled self-improvement job (`harness/improvement`) | Same host limit. The refresh script runs by hand. | Same as above. |
| Real deployment through the harness (`harness/deployment`) | No application has shipped through it, so the deploy steps are untested. | The first project that reaches stage 10. |
| PowerShell versions of the new validators and scripts | `.ps1` parity exists only for `bootstrap/` (`doctor.ps1` has no `-Json`). Validators need Python, which runs on Windows, but the wrapper scripts are bash. | A Windows user who needs them. |
| `sync.ps1` | `sync.sh` runs under git-bash. | A pure-PowerShell machine. |
| Required status checks and secret scanning on `main` | GitHub repository settings, not code. See `FINAL_IMPLEMENTATION_REPORT.md`. | Owner changes the settings. |
| Executed plugin evals | The eval cases are authored but need an API key to run. | Someone runs `claude plugin eval` with a key. |
| Mutation testing and live UI walkthrough automation | Described in `.claude/rules/ai-code-qa-gate.md`; `scripts/gate/run.sh` does not run them. | A project that needs them in CI. |

## Licence review

All four vendored skill folders under `harness/skills/` had their upstream licence confirmed on 2026-12-07 (see `THIRD_PARTY_NOTICES.md`), so none was removed. `git-worktree` is CC BY-SA 4.0 (share-alike); if the owner prefers not to carry that condition, delete `harness/skills/git-worktree/`.
