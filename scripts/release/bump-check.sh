#!/usr/bin/env bash
# Check the declared version against the SemVer level implied by Conventional Commits (PD-R6, PD-R7).
#
# Usage: bump-check.sh [--root DIR] [--base REF] [--version-file F] [--changelog F] [--json]
#   --base          comparison ref (default: newest SemVer tag reachable from HEAD; none = pass, nothing to compare)
#   --version-file  default: first of .claude-plugin/plugin.json, package.json, VERSION, pyproject.toml
# Required level: feat = minor, fix/perf = patch, '!' or BREAKING CHANGE = major (0.y.z: major needs a minor bump).
# Declared level: declared version vs the base tag. Fails if declared < required, if the version went backwards,
# or if the bump is not in CHANGELOG.md. Exit: 0 pass, 1 fail, 2 usage.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
case "${1:-}" in -h|--help) sed -n '2,/^set -/p' "${BASH_SOURCE[0]}" | sed '$d;s/^# \{0,1\}//'; exit 0;; esac
exec "${EOS_PYTHON:-python3}" "$HERE/bump_check.py" "$@"
