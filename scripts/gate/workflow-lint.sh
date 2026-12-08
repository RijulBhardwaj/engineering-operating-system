#!/usr/bin/env bash
# Lint GitHub workflows: SHA-pinned actions (CI-R2), explicit permissions (CI-R1), script injection from
# event fields and pull_request_target checkout of pull request code (CI-R3).
#
# Usage: workflow-lint.sh [--root DIR] [--waivers FILE] [--today YYYY-MM-DD] [--json]
#   --waivers FILE  waivers.jsonl; an unexpired record whose `rule` equals the finding rule and whose `scope`
#                   is `*` or a substring of the workflow path suppresses it (CI-R3 cannot be waived).
#                   Default: <root>/.eos/waivers.jsonl, else <root>/docs/eos/security/waivers.jsonl.
# Exit 0 pass, 1 findings, 2 usage, 3 skipped (PyYAML missing).
case "${1:-}" in -h|--help) sed -n '2,10p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0;; esac
exec "${EOS_PYTHON:-python3}" "$(dirname "${BASH_SOURCE[0]}")/_workflow_lint.py" "$@"
