#!/usr/bin/env bash
# Guard against test weakening: deleted tests, added skip/xfail, dropped assert counts, growth of
# lint/type suppressions, edited linter configs, and (with a task) files outside the task scope.
#
# Usage: guard-tests.sh --base REF [--root DIR] [--features FILE --task ID] [--task-files GLOB[,GLOB]] [--json]
#   --base REF        git ref to diff the working tree against (untracked files are included)
#   --features FILE   features.json (default <root>/docs/eos/features.json); with --task ID the task's
#                     files[] are the allowed files, and touches_tests: true exempts test edits
#   --task-files GLOB manual override of the allowed files (repeatable, comma separated, ** supported)
# Exit 0 clean, 1 findings, 2 usage, 3 skipped (no base ref or not a git repository).
case "${1:-}" in -h|--help) sed -n '2,10p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0;; esac
exec "${EOS_PYTHON:-python3}" "$(dirname "${BASH_SOURCE[0]}")/_guard.py" "$@"
