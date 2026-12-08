#!/usr/bin/env bash
# Run the eos-ship readiness lines; refuses (exit 1) if any fails.
#
# Usage: ship-check.sh [--root DIR] [--commit SHA] [--today YYYY-MM-DD] [--json]
# Checks: approval (approvals-check.py --scope ship), verdicts (verdict.py check on design.md and
# review-findings.md), waivers (waiver-check.py), open escalations, version bump, changelog, gate report
# overall passed, SBOM, flag audit, rollback plan in ship-report. Gate scripts are looked up in
# EOS_GATE_DIR (default: this plugin's scripts/gate). Exit: 0 all pass, 1 any fail, 2 usage.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
case "${1:-}" in -h|--help) sed -n '2,/^set -/p' "${BASH_SOURCE[0]}" | sed '$d;s/^# \{0,1\}//'; exit 0;; esac
exec "${EOS_PYTHON:-python3}" "$HERE/ship_check.py" "$@"
