#!/usr/bin/env bash
# Read-only health check. No writes.
# Usage: doctor.sh [--json] [--plugin-mode] [--help]
#   --json         print one JSON object instead of the table
#   --plugin-mode  also check that .claude-plugin/ manifests are present and valid JSON
# WARN results never count as failure; only FAIL gives a non-zero exit code.
set +e
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
pass=0; warn=0; fail=0
json=0; plugin_mode=0
results=()

for arg in "$@"; do
  case "$arg" in
    --json) json=1 ;;
    --plugin-mode) plugin_mode=1 ;;
    -h|--help) sed -n '2,6p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $arg (see --help)" >&2; exit 2 ;;
  esac
done

check() {
  local label="$1" status="$2"
  results+=("$label|$status")
  [ "$json" -eq 1 ] || printf "%-45s %s\n" "$label" "$status"
  case "$status" in PASS) pass=$((pass+1));; WARN*) warn=$((warn+1));; FAIL*) fail=$((fail+1));; esac
}

json_valid() { python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$1" >/dev/null 2>&1; }

if command -v git >/dev/null; then check "git installed" "PASS"; else check "git installed" "FAIL"; fi
if command -v gh >/dev/null; then check "gh CLI installed" "PASS"; else check "gh CLI installed" "WARN not found (optional)"; fi
if gh auth status >/dev/null 2>&1; then check "gh authenticated" "PASS"; else check "gh authenticated" "WARN not logged in (optional)"; fi
if [ -d "$CLAUDE_DIR" ]; then check "CLAUDE_DIR exists" "PASS"; else check "CLAUDE_DIR exists" "WARN not found (created on first Claude Code run)"; fi
if grep -qF "engineering-operating-system" "$CLAUDE_DIR/CLAUDE.md" 2>/dev/null; then check "global CLAUDE.md linked" "PASS"; else check "global CLAUDE.md linked" "WARN optional; run install.sh to link"; fi
if [ -d "$REPO_DIR/.git" ]; then check "repo is a git checkout" "PASS"; else check "repo is a git checkout" "WARN not a git checkout (fine for a plugin install)"; fi
if git -C "$REPO_DIR" remote get-url origin >/dev/null 2>&1; then check "origin remote configured" "PASS"; else check "origin remote configured" "WARN no remote set"; fi
if [ -f "$REPO_DIR/registry/skills.yaml" ]; then check "skill registry present" "PASS"; else check "skill registry present" "FAIL"; fi
if [ -f "$REPO_DIR/harness/README.md" ]; then check "harness module docs present" "PASS"; else check "harness module docs present" "FAIL"; fi

if [ "$plugin_mode" -eq 1 ]; then
  for f in plugin.json marketplace.json; do
    p="$REPO_DIR/.claude-plugin/$f"
    if [ ! -f "$p" ]; then check ".claude-plugin/$f" "FAIL missing"
    elif ! command -v python3 >/dev/null; then check ".claude-plugin/$f" "WARN python3 missing, JSON not parsed"
    elif json_valid "$p"; then check ".claude-plugin/$f" "PASS"
    else check ".claude-plugin/$f" "FAIL invalid JSON"; fi
  done
  if [ -d "$REPO_DIR/skills" ] && ls "$REPO_DIR"/skills/*/SKILL.md >/dev/null 2>&1; then check "plugin skills present" "PASS"; else check "plugin skills present" "FAIL no skills/*/SKILL.md"; fi
fi

if [ "$json" -eq 1 ]; then
  printf '{"pass":%d,"warn":%d,"fail":%d,"plugin_mode":%s,"checks":[' "$pass" "$warn" "$fail" "$([ "$plugin_mode" -eq 1 ] && echo true || echo false)"
  first=1
  for r in "${results[@]}"; do
    label="${r%%|*}"; status="${r#*|}"
    level="${status%% *}"; detail=""
    [ "$status" != "$level" ] && detail="${status#* }"
    [ "$first" -eq 1 ] || printf ','
    first=0
    printf '{"check":"%s","status":"%s","detail":"%s"}' "${label//\"/\\\"}" "$level" "${detail//\"/\\\"}"
  done
  printf ']}\n'
else
  echo "---"
  echo "PASS=$pass WARN=$warn FAIL=$fail"
fi
if [ "$fail" -gt 0 ]; then exit 1; fi
exit 0
