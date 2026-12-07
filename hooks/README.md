# Hooks shipped with engineering-os

| Hook | State | Behaviour |
|---|---|---|
| `SessionStart` in `hooks.json` | on by default | Prints the EOS stage status and `policies/DIGEST.md` (the one-page rules) when the project has a `docs/eos/` folder. Silent otherwise. Always exits 0; it can never block a session. |
| `PreToolUse` Bash guard, `scripts/hooks/guard_bash.py` | on | Denies force-push (`-f`, `--force`, `+ref`; `--force-with-lease` only toward main/master), deleting remote main/master (`:main`, `--delete`), `--no-verify` / `commit -n`, `reset --hard` while on main/master, and `rm -rf` of `/`, `~`, `$HOME`, `$PWD`, `.`, `..`, `.git`, `*`. Re-parses `bash -c`, `eval`, `$(...)`, backticks and subshells. Quoted text (a commit message that mentions `--no-verify`) is allowed. **Asks** for human confirmation (`permissionDecision: ask`) before pushes to main/master (including `HEAD:main` and a plain `git push` on main), `git merge` while on main/master, `gh pr merge`, `gh workflow run`, deploy-like scripts (`npm run deploy`, `make release`), wrapped tools (`npx vercel --prod`, `python -m twine upload`), merges through `gh api`, `gh release create`, and deploy or publish commands (`kubectl apply/delete`, `terraform apply/destroy`, `helm install/upgrade`, `docker push`, `npm/cargo publish`, `twine upload`, `vercel --prod`, `fly deploy` and similar). `--dry-run` never asks; deny wins over ask. How `ask` resolves in a headless `claude -p` run depends on Claude Code's permission mode and is not tested here: do not run deploys through an unattended agent. |
| `Stop` QA-gate check, `scripts/hooks/stop_gate.py` | on in EOS projects at stage 5+ | Blocks the session from finishing once when `docs/eos/gate-report.json` is missing, failing, or stale (its `source_fingerprint`, a hash of source file contents, no longer matches). Commits, docs-only turns and generated output (`__pycache__`, `node_modules`, `dist`, ...) never make it stale. Never blocks twice in a row (`stop_hook_active`). Opt out per project with `enforce_gate: false` in `docs/eos/project.yaml`; a visible warning then shows on every stop. |
| Audit event writer, `audit-event.hooks.example.json` | **off** (opt-in) | Appends a schema-valid event to the audit log after tool use. No network. |

## Enabling the audit hook

The plugin loader reads only `hooks.json`, so the audit hook ships as an example file and is disabled until you copy it.

1. Copy the `PostToolUse` block from `hooks/audit-event.hooks.example.json` into your project's `.claude/settings.json` (or `settings.local.json`) under `"hooks"`.
2. Replace `${CLAUDE_PLUGIN_ROOT}` with the absolute path of the installed plugin if your settings file does not expand it.
3. The example runs `audit-event.sh --hook`, which reads the hook payload on stdin and appends one JSON line to `${CLAUDE_PROJECT_DIR}/observability/audit/YYYY-MM-DD.jsonl` (override with `EOS_AUDIT_DIR`). Run `scripts/hooks/audit-event.sh --help` before relying on it.

## Failure behaviour and limits

- Every hook **fails open**: `scripts/hooks/run-py.sh` picks `$EOS_PYTHON`, `python3`, `python`, then `py -3`; with no interpreter, or if a script crashes, it prints one warning and exits 0. A broken hook never stops a session.
- The guard is a seatbelt against accidents, not a sandbox against a determined agent: it does not resolve variable indirection (`$CMD`), and the agent could edit `enforce_gate`. Tamper-resistant enforcement is out of scope for this plugin.
- Known gaps (documented, not fixed): the guard does not resolve variables (`$CMD`) or nested `$(...)` inside `$(...)`; before the first gate run at stage 5+, a missing report blocks one stop per turn even on question-only turns (set `enforce_gate: false` until code exists if that is noisy). The fingerprint reads every source file (files over 1 MB by size only), so a very large repo makes the Stop hook slower; its timeout is 30 s and a timeout fails open.
- Try the guard without a session: `echo '{"tool_input":{"command":"git push -f"}}' | python3 scripts/hooks/guard_bash.py`.

To disable the status hook, turn the plugin off or remove the `SessionStart` entry from your own copy.
