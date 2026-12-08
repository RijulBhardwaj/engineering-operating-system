#!/usr/bin/env bash
# Goldfish review in a truly fresh Claude Code process (no conversation, no project settings).
#
# Usage: fresh-review.sh <design.md> <out.md> [--model M] [--budget USD]
#   Copies ONLY the design file into a new temp dir, runs `claude -p` there with the Read tool only,
#   no user/project/local settings, no MCP servers, no session persistence, and appends the
#   reviewer's answer to <out.md> as "## Round N (fresh session)". The temp dir is always removed.
#   The design file's text is sent to the model: do not put secrets in it.
# Env: CLAUDE_BIN (default: claude) lets tests inject a stub.
# Exit: 0 verdict recorded, 1 reviewer ran but gave no VERDICT line, 2 bad usage,
#       3 claude CLI unavailable or failed -> fall back to the subagent goldfish in eos-spec.
set -uo pipefail
case "${1:-}" in -h|--help|"") sed -n '2,13p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; [ -n "${1:-}" ]; exit $?;; esac
DESIGN="$1"; OUT="${2:?usage: fresh-review.sh <design.md> <out.md>}"; shift 2
MODEL="sonnet" BUDGET="1"
while [ $# -gt 0 ]; do
  case "$1" in
    --model) MODEL="${2:?}"; shift 2;;
    --budget) BUDGET="${2:?}"; shift 2;;
    *) echo "unknown option: $1" >&2; exit 2;;
  esac
done
[ -f "$DESIGN" ] || { echo "design file not found: $DESIGN" >&2; exit 2; }
CLAUDE="${CLAUDE_BIN:-claude}"
command -v "$CLAUDE" >/dev/null 2>&1 || { echo "claude CLI not found; fall back to the subagent goldfish in eos-spec" >&2; exit 3; }

WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
cp "$DESIGN" "$WORK/design.md"
PROMPT='You are a cold reviewer with no prior context. Read ONLY ./design.md. Judge it:
- Is the problem stated so a stranger understands it?
- Is the approach the simplest that satisfies the stated requirements?
- Are the alternatives real, and are rejections justified by evidence?
- Are risks named with mitigations?
- Is every acceptance criterion testable?
- Any hidden assumption, missing failure mode, security gap or scope creep?
If you need context the file does not give, that is itself a finding.
Answer in under 300 words. First line exactly: VERDICT: APPROVED or VERDICT: REVISE or VERDICT: REJECT. Then numbered reasons, each tagged [blocking] or [non-blocking].'

RES="$WORK/result.txt"
if ! (cd "$WORK" && "$CLAUDE" -p "$PROMPT" --tools Read --setting-sources "" --strict-mcp-config \
      --no-session-persistence --model "$MODEL" --max-budget-usd "$BUDGET" --output-format text </dev/null) >"$RES" 2>"$WORK/err.txt"; then
  echo "claude -p failed (not signed in, budget, or network): $(head -c 300 "$WORK/err.txt")" >&2
  echo "fall back to the subagent goldfish in eos-spec" >&2
  exit 3
fi
N="$(grep -c '^## Round ' "$OUT" 2>/dev/null)"; N=$(( ${N:-0} + 1 ))
SEP=""; [ -s "$OUT" ] && SEP=$'\n'
printf '%s## Round %s (fresh session, model %s)\n\n%s\n' "$SEP" "$N" "$MODEL" "$(cat "$RES")" >> "$OUT"
V="$(grep -Eo 'VERDICT: (APPROVED|REVISE|REJECT)' "$RES" | head -1)"
[ -n "$V" ] || { echo "reviewer gave no VERDICT line; recorded anyway as round $N" >&2; exit 1; }
echo "$V (round $N recorded in $OUT)"
