#!/usr/bin/env bash
# Validate the plugin with the Claude Code CLI, twice:
#   1. `claude plugin validate .` on the real repo (errors fail; warnings allowed).
#   2. `claude plugin validate --strict` on a temp copy of the plugin payload WITHOUT the repo-root
#      CLAUDE.md (that file is the owner's routing layer and triggers a strict-mode warning; it is
#      not part of what a plugin install ships).
# Payload copied: .claude-plugin skills hooks scripts .claude/agents templates policies schemas.
#
# Usage: plugin.sh [--root DIR]    Exit 0 both pass, 1 a validation failed, 3 `claude` not installed
# (3 is distinct so callers can tell "could not run" from "failed"; CI installs the CLI first).
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
while [ $# -gt 0 ]; do
  case "$1" in
    --root) ROOT="$(cd "${2:?--root needs a value}" && pwd)"; shift 2;;
    -h|--help) sed -n '2,12p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0;;
    *) echo "unknown argument: $1" >&2; exit 2;;
  esac
done
command -v claude >/dev/null 2>&1 || { echo "claude CLI not found (npm i -g @anthropic-ai/claude-code)" >&2; exit 3; }

TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
rc=0
echo "== claude plugin validate . (real repo)"
claude plugin validate "$ROOT" || rc=1

echo "== claude plugin validate --strict (payload copy without CLAUDE.md)"
for p in .claude-plugin skills hooks scripts templates policies schemas; do
  [ -e "$ROOT/$p" ] && { mkdir -p "$TMP/$(dirname "$p")"; cp -R "$ROOT/$p" "$TMP/$p"; }
done
if [ -d "$ROOT/.claude/agents" ]; then mkdir -p "$TMP/.claude"; cp -R "$ROOT/.claude/agents" "$TMP/.claude/agents"; fi
claude plugin validate --strict "$TMP" || rc=1

if [ $rc -eq 0 ]; then echo "plugin: PASS"; else echo "plugin: FAIL"; fi
exit $rc
