# Hooks shipped with engineering-os

| Hook | State | Behaviour |
|---|---|---|
| `SessionStart` in `hooks.json` | on by default | Prints the EOS stage status when the project has a `docs/eos/` folder. Silent otherwise. Always exits 0; it can never block a session. |
| Audit event writer, `audit-event.hooks.example.json` | **off** (opt-in) | Appends a schema-valid event to the audit log after tool use. No network. Events are hash-chained; `audit-event.sh --verify FILE` checks the chain. |
| Enforcement hooks, `enforce.hooks.example.json` | **off** (opt-in) | PreToolUse guard, ConfigChange approval check, Stop and TaskCompleted quick gate, SubagentStop attestation. See below. |

## Enabling the audit hook

The plugin loader reads only `hooks.json`, so the audit hook ships as an example file and is disabled until you copy it.

1. Copy the `PostToolUse` block from `hooks/audit-event.hooks.example.json` into your project's `.claude/settings.json` (or `settings.local.json`) under `"hooks"`.
2. Replace `${CLAUDE_PLUGIN_ROOT}` with the absolute path of the installed plugin if your settings file does not expand it.
3. The example runs `audit-event.sh --hook`, which reads the hook payload on stdin and appends one JSON line to `${CLAUDE_PROJECT_DIR}/observability/audit/YYYY-MM-DD.jsonl` (override with `EOS_AUDIT_DIR`). Run `scripts/hooks/audit-event.sh --help` before relying on it.

To disable the status hook, turn the plugin off or remove the `SessionStart` entry from your own copy.

## Enforcement hooks (opt-in)

`hooks.json` is unchanged; enforcement ships as `enforce.hooks.example.json`. Copy the blocks you want into your project's `.claude/settings.json`, as for the audit hook. All scripts are in `scripts/hooks/`, read the hook JSON on stdin, need no network, and exit 2 to block (Claude Code hook convention; for these scripts exit 2 means "block", not "usage error"). An internal error exits 1, which Claude Code treats as non-blocking.

| Script | Event | Blocks (exit 2) when |
|---|---|---|
| `pretool_guard.py` | PreToolUse | a Write/Edit/MultiEdit/NotebookEdit targets a protected path (settings, `hooks/hooks.json`, workflows, `.eos/`, `scripts/gate/`, approvals, waivers, verdicts, run-state, escalations, audit log, agent memory); a Bash command that writes (redirect, tee, `sed -i`, cp, mv, rm, chmod, dd, truncate) names one; written content matches a secret pattern. Heuristic, not a sandbox. |
| `config_change.py` | ConfigChange | no `approvals.jsonl` record with `scope: permission-change` matches the sha256 of the changed file. |
| `stop_gate.py` | Stop, TaskCompleted | the quick gate (`gate/run.sh --quick`, override `EOS_STOP_GATE_CMD`) fails and fewer than `loop_max_iterations` blocks (default 5, `EOS_STOP_GATE_MAX`) were used in this session; after the cap it allows the stop and logs `stop_gate_cap`. A gate exit of 2 (misconfigured) or 3 (skipped) never blocks. Counter file: `observability/audit/stop-gate.counts.json`. |
| `subagent_stop.py` | SubagentStop | never. Writes a chained `subagent_stop` event with `agent_id`, `agent_type`, `parent_session_id` and `reply_sha256`; `verdict.py write` uses it to attest the reviewer (`attestation: audit`). |

Blocks and approvals are written to the audit log. Honest limits: the payload field names used (`tool_input.file_path`, `last_assistant_message`, `agent_id`, `agent_type`, `agent_transcript_path`, `source`, `stop_hook_active`) and the exact Stop, TaskCompleted, ConfigChange and SubagentStop semantics were not verified offline; the scripts parse defensively and the behaviour inside Claude Code is Live-unverified. The audit chain is tamper-evident only: removing the last line is not detected, and an agent that controls its own audit directory can forge events (see `docs/factory/INTERFACES.md` section 5).
