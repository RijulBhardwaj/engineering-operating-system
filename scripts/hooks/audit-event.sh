#!/usr/bin/env bash
# Append a schema-valid audit event (schemas/audit-event.schema.json) as one JSON line.
# No network. Opt-in: nothing calls this unless a hook or a script is wired to it.
#
# Usage:
#   audit-event.sh --type TYPE --status started|passed|failed|blocked [--actor A] [--resource R]
#                  [--project ID] [--session ID] [--branch B] [--commit C]
#                  [--details JSON_OBJECT] [--evidence JSON_ARRAY] [--dir DIR]
#   audit-event.sh --hook          # read a Claude Code hook payload on stdin; never fails the session
#
# Events go to DIR/YYYY-MM-DD.jsonl. DIR defaults to $EOS_AUDIT_DIR, else
# ${CLAUDE_PROJECT_DIR:-$PWD}/observability/audit. Exit 0 ok, 2 bad arguments.
set -euo pipefail
case "${1:-}" in -h|--help) sed -n '2,13p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0;; esac
exec "${EOS_PYTHON:-python3}" "$(dirname "${BASH_SOURCE[0]}")/audit_event.py" "$@"
