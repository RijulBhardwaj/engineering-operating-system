#!/usr/bin/env bash
# Capped build/fix loop around a gate command.
#
# Usage: build-fix-loop.sh --cmd "<gate cmd>" [--max 5] [--audit-dir DIR] [--workdir DIR]
#                          [--fix-cmd "<cmd>"] [--state-file FILE] [--reset]
#
#   --cmd        gate command, run with `bash -c` inside --workdir (default: current dir)
#   --max        iteration cap (default 5)
#   --audit-dir  where audit events (jsonl) and loop state go (default: $EOS_AUDIT_DIR or
#                ./observability/audit)
#   --fix-cmd    self-driving mode: run this between failed iterations (scripts, demos, tests).
#                Without it each invocation is ONE iteration; state persists in --state-file
#                (default AUDIT_DIR/build-fix-loop.state), so the agent edits code and re-runs.
#   --reset      forget saved state first
#
# On failure prints a digest: a line `EOS_FAILURE_DIGEST {json}` plus the failing output tail.
# Exit codes: 0 gate passed | 10 iteration cap reached | 11 same failure fingerprint twice
#             12 no working-tree change since the previous failed iteration
#             1 gate failed, loop may continue (single-step mode only) | 2 bad usage
# Never edits or disables tests: it only runs the commands it is given.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AUDIT="$HERE/../hooks/audit-event.sh"
CMD="" MAX=5 AUDIT_DIR="${EOS_AUDIT_DIR:-observability/audit}" WORKDIR="." FIX="" STATE="" RESET=0

usage() { sed -n '2,19p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; }
while [ $# -gt 0 ]; do
  case "$1" in
    --cmd) CMD="${2:?--cmd needs a value}"; shift 2;;
    --max) MAX="${2:?--max needs a value}"; shift 2;;
    --audit-dir) AUDIT_DIR="${2:?}"; shift 2;;
    --workdir) WORKDIR="${2:?}"; shift 2;;
    --fix-cmd) FIX="${2:?}"; shift 2;;
    --state-file) STATE="${2:?}"; shift 2;;
    --reset) RESET=1; shift;;
    -h|--help) usage; exit 0;;
    *) echo "unknown argument: $1" >&2; usage >&2; exit 2;;
  esac
done
[ -n "$CMD" ] || { echo "--cmd is required" >&2; usage >&2; exit 2; }
case "$MAX" in ''|*[!0-9]*|0) echo "--max must be a positive integer" >&2; exit 2;; esac
[ -d "$WORKDIR" ] || { echo "workdir not found: $WORKDIR" >&2; exit 2; }
mkdir -p "$AUDIT_DIR"
AUDIT_DIR="$(cd "$AUDIT_DIR" && pwd)"
WORKDIR="$(cd "$WORKDIR" && pwd)"
STATE="${STATE:-$AUDIT_DIR/build-fix-loop.state}"
[ "$RESET" = 1 ] && rm -f "$STATE"

if command -v sha256sum >/dev/null 2>&1; then _SUM=(sha256sum); else _SUM=(shasum -a 256); fi
hash_stdin() { "${_SUM[@]}" | cut -d' ' -f1; }

tree_hash() {
  (cd "$WORKDIR" && find . -type f \
      -not -path './.git/*' -not -path '*/__pycache__/*' -not -path '*/.pytest_cache/*' \
      -not -path '*/node_modules/*' -not -path '*/.mypy_cache/*' -not -path '*/.ruff_cache/*' \
      -not -name '*.pyc' -not -name 'gate-report.json' -not -path "$AUDIT_DIR/*" \
      -not -path "./${AUDIT_DIR#"$WORKDIR"/}/*" -print0 \
    | LC_ALL=C sort -z | xargs -0 "${_SUM[@]}" 2>/dev/null | hash_stdin)
}

normalize() {
  sed -E 's/[0-9]+(\.[0-9]+)?(s|ms)\b/Nt/g; s/0x[0-9a-fA-F]+/0xN/g;
          s/[0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9:.]+Z?/TS/g; s#/(tmp|var/folders)/[^ :"]+#TMP#g;
          s/pid [0-9]+/pid N/g'
}

fingerprint() { # failing-looking lines (else last 20 lines), normalized, hashed
  local f="$1" sel
  sel="$(grep -iE 'error|fail|assert|exception|traceback|not ok|✗' "$f" || true)"
  [ -n "$sel" ] || sel="$(tail -n 20 "$f")"
  printf '%s\n' "$sel" | normalize | hash_stdin
}

state_get() { [ -f "$STATE" ] && grep -E "^$1=" "$STATE" | tail -1 | cut -d= -f2- || true; }
state_put() { printf 'iteration=%s\nfingerprint=%s\ntree=%s\n' "$1" "$2" "$3" > "$STATE"; }

event() { # status outcome iteration exit fingerprint
  (cd "$WORKDIR" && "$AUDIT" --dir "$AUDIT_DIR" --actor build-fix-loop --type build_fix_iteration --status "$1" \
    --resource "$CMD" --details "$(printf '{"iteration":%s,"max":%s,"exit_code":%s,"fingerprint":"%s","outcome":"%s"}' \
    "$3" "$MAX" "$4" "$5" "$2")" >/dev/null) || true
}

ITER="$(state_get iteration)"; ITER="${ITER:-0}"
PREV_FP="$(state_get fingerprint)"; PREV_TREE="$(state_get tree)"
OUT="$(mktemp)"; trap 'rm -f "$OUT"' EXIT

while :; do
  ITER=$((ITER + 1))
  echo "== build-fix-loop: iteration $ITER/$MAX: $CMD"
  set +e; (cd "$WORKDIR" && bash -c "$CMD") >"$OUT" 2>&1; RC=$?; set -e

  if [ "$RC" -eq 0 ]; then
    tail -n 5 "$OUT"
    echo "== PASS on iteration $ITER"
    event passed pass "$ITER" 0 ""
    rm -f "$STATE"; exit 0
  fi

  FP="$(fingerprint "$OUT")"; TREE="$(tree_hash)"
  FAILING="$(grep -iE 'error|fail|assert|exception|traceback' "$OUT" | head -n 20 || true)"
  DIGEST="$(ITER="$ITER" MAX="$MAX" RC="$RC" FP="$FP" FAILING="$FAILING" TAIL="$(tail -n 30 "$OUT")" \
    "${EOS_PYTHON:-python3}" -c 'import json,os;e=os.environ;print(json.dumps({"iteration":int(e["ITER"]),"max":int(e["MAX"]),"exit_code":int(e["RC"]),"fingerprint":e["FP"],"failing_lines":e["FAILING"].splitlines(),"tail":e["TAIL"].splitlines()}))')"
  echo "EOS_FAILURE_DIGEST $DIGEST"
  tail -n 30 "$OUT"

  OUTCOME="" CODE=""
  if [ -n "$PREV_TREE" ] && [ "$TREE" = "$PREV_TREE" ]; then OUTCOME="no_progress"; CODE=12
  elif [ -n "$PREV_FP" ] && [ "$FP" = "$PREV_FP" ]; then OUTCOME="repeated_failure"; CODE=11
  elif [ "$ITER" -ge "$MAX" ]; then OUTCOME="cap_reached"; CODE=10
  fi
  if [ -n "$CODE" ]; then
    case "$CODE" in
      12) echo "== STOP: no working-tree change since the previous failed iteration (exit 12). Change code before re-running; do not loosen the gate.";;
      11) echo "== STOP: identical failure fingerprint twice (exit 11). Re-plan, escalate or involve the failure-recovery agent.";;
      10) echo "== STOP: iteration cap $MAX reached (exit 10). Escalate to the user with the digests above.";;
    esac
    event blocked "$OUTCOME" "$ITER" "$RC" "$FP"
    rm -f "$STATE"; exit "$CODE"
  fi

  event failed continue "$ITER" "$RC" "$FP"
  PREV_FP="$FP"; PREV_TREE="$TREE"
  state_put "$ITER" "$FP" "$TREE"
  if [ -z "$FIX" ]; then
    echo "== FAIL (iteration $ITER/$MAX). Fix the code, then re-run this command. Exit 1 = loop continues."
    exit 1
  fi
  echo "== applying fix-cmd"
  (cd "$WORKDIR" && bash -c "$FIX") || echo "== fix-cmd exited non-zero (continuing)"
done
