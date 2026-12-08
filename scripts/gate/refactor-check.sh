#!/usr/bin/env bash
# Refactor safety (G-058): a refactor must not edit tests, and must not rename and edit a file in one commit.
#
# Usage: refactor-check.sh --base REF [--root DIR] [--json]
#   Checks every commit in REF..HEAD (git rename detection, so R<100 = renamed and edited) and the
#   working tree against REF for edits to test files.
# Exit 0 pass, 1 findings, 2 usage, 3 skipped (no base ref or not a git repository).
case "${1:-}" in -h|--help) sed -n '2,8p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0;; esac
exec "${EOS_PYTHON:-python3}" "$(dirname "${BASH_SOURCE[0]}")/_refactor.py" "$@"
