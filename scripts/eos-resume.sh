#!/usr/bin/env bash
# Resume an EOS factory run: verify the tree hash saved in run-state.json and print the next step.
#
# Usage: eos-resume.sh [project-dir]
#   project-dir  default: $CLAUDE_PROJECT_DIR, else the current directory
# Thin wrapper over `scripts/factory/run.py resume`. Exit 0 prints the next step; exit 1 when the
# tree changed since the saved hash (TREE_CHANGED, names the stage) or there is no run-state.
set -euo pipefail
case "${1:-}" in -h|--help) sed -n '2,7p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0;; esac
DIR="${1:-${CLAUDE_PROJECT_DIR:-.}}"
[ -d "$DIR" ] || { echo "not a directory: $DIR" >&2; exit 2; }
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "${EOS_PYTHON:-python3}" "$HERE/factory/run.py" resume --root "$DIR"
