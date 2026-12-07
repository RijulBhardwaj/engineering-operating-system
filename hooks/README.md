# Hooks shipped with engineering-os

| Hook | State | Behaviour |
|---|---|---|
| `SessionStart` in `hooks.json` | on by default | Prints the EOS stage status when the project has a `docs/eos/` folder. Silent otherwise. Always exits 0; it can never block a session. |
| Audit event writer, `audit-event.hooks.example.json` | **off** (opt-in) | Appends a schema-valid event to the audit log after tool use. No network. |

## Enabling the audit hook

The plugin loader reads only `hooks.json`, so the audit hook ships as an example file and is disabled until you copy it.

1. Copy the `PostToolUse` block from `hooks/audit-event.hooks.example.json` into your project's `.claude/settings.json` (or `settings.local.json`) under `"hooks"`.
2. Replace `${CLAUDE_PLUGIN_ROOT}` with the absolute path of the installed plugin if your settings file does not expand it.
3. The example runs `audit-event.sh --hook`, which reads the hook payload on stdin and appends one JSON line to `${CLAUDE_PROJECT_DIR}/observability/audit/YYYY-MM-DD.jsonl` (override with `EOS_AUDIT_DIR`). Run `scripts/hooks/audit-event.sh --help` before relying on it.

To disable the status hook, turn the plugin off or remove the `SessionStart` entry from your own copy.
