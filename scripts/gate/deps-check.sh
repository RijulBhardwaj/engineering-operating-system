#!/usr/bin/env bash
# Offline dependency check: new dependency names must be on the allowlist, must not be one edit away from a
# popular or allowlisted name (typosquat), and a lockfile must exist and change with the manifest.
# Registry existence lookup needs network and is not done here (SUPPLY-R2 remainder, SUPPLY-R3).
#
# Usage: deps-check.sh --base REF [--root DIR] [--allowlist FILE] [--json]
#   --allowlist FILE  one package name per line (default <root>/.eos/dep-allowlist.txt; # comments allowed)
# Manifests read: requirements*.txt, package.json (dependencies, devDependencies), pyproject.toml
# ([project] dependencies). Exit 0 pass, 1 findings, 2 usage, 3 skipped (no base, no git, or no lockfile).
case "${1:-}" in -h|--help) sed -n '2,9p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0;; esac
exec "${EOS_PYTHON:-python3}" "$(dirname "${BASH_SOURCE[0]}")/_deps.py" "$@"
