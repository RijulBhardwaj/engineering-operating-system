#!/usr/bin/env bash
# Audit the feature-flag register (PD-R4).
#
# Usage: flag-audit.sh [--root DIR] [--register F] [--today YYYY-MM-DD] [--json]
#   register: docs/eos/flags.json, a JSON list of {name, owner, expires: YYYY-MM-DD, removal_task, default: off}
#   (format is a proposal). Fails on a missing field, default not off, or expires before --today.
#   Warns when created is given and expires - created exceeds thresholds flag_expiry_days (default 14).
#   No register = pass. Exit: 0 pass, 1 fail, 2 usage.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
case "${1:-}" in -h|--help) sed -n '2,/^set -/p' "${BASH_SOURCE[0]}" | sed '$d;s/^# \{0,1\}//'; exit 0;; esac
exec "${EOS_PYTHON:-python3}" "$HERE/flag_audit.py" "$@"
