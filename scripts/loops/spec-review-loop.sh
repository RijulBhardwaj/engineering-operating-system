#!/usr/bin/env bash
# One round of the spec review loop per call (INTERFACES section 3).
#
# Usage: spec-review-loop.sh --artifact P [--max-rounds 3] [--require goldfish,elephant]
#                            [--root DIR] [--docs DIR] [--audit-dir DIR] [--run-id ID]
#
# Checks the current verdicts for the artifact with `verdict.py check`. The orchestrating
# session dispatches the reviewers, pipes each reply to `verdict.py write`, then calls this.
# State (round counter, last artifact hash) lives in <docs>/.spec-loop.state.
# Exit codes: 0 approved and fresh (state cleared) | 1 not yet approved, revise and re-review
#             10 round cap reached (calls escalate.py --reason review_rounds if present;
#             override with $EOS_ESCALATE) | 2 bad usage
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${EOS_PYTHON:-python3}"
ART="" MAXR=3 REQ="goldfish,elephant" ROOT="$PWD" DOCS="" AUDIT="" RUN_ID="${EOS_RUN_ID:-}"
usage() { sed -n '2,12p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; }
while [ $# -gt 0 ]; do
  case "$1" in
    --artifact) ART="${2:?}"; shift 2;;
    --max-rounds) MAXR="${2:?}"; shift 2;;
    --require) REQ="${2:?}"; shift 2;;
    --root) ROOT="${2:?}"; shift 2;;
    --docs) DOCS="${2:?}"; shift 2;;
    --audit-dir) AUDIT="${2:?}"; shift 2;;
    --run-id) RUN_ID="${2:?}"; shift 2;;
    -h|--help) usage; exit 0;;
    *) echo "unknown argument: $1" >&2; usage >&2; exit 2;;
  esac
done
[ -n "$ART" ] || { echo "--artifact is required" >&2; exit 2; }
case "$MAXR" in ''|*[!0-9]*|0) echo "--max-rounds must be a positive integer" >&2; exit 2;; esac
ROOT="$(cd "$ROOT" && pwd)"; DOCS="${DOCS:-$ROOT/docs/eos}"
STATE="$DOCS/.spec-loop.state"
CHECK=("$PY" "$HERE/../gate/verdict.py" check --root "$ROOT" --docs "$DOCS" --artifact "$ART" --require "$REQ" --max-rounds "$MAXR")
[ -n "$AUDIT" ] && CHECK+=(--audit-dir "$AUDIT")
ROUND=0; [ -f "$STATE" ] && ROUND="$(grep -E '^round=' "$STATE" | tail -1 | cut -d= -f2)"; ROUND="${ROUND:-0}"
ROUND=$((ROUND + 1))
echo "== spec-review-loop: round $ROUND/$MAXR for $ART"
"${CHECK[@]}"; RC=$?
mkdir -p "$DOCS"
case "$RC" in
  0) echo "== APPROVED and fresh"; rm -f "$STATE"; exit 0;;
  10)
    echo "== STOP: review round cap reached (exit 10). Escalate to the user; do not resubmit the same design."
    ESC="${EOS_ESCALATE:-$HERE/../factory/escalate.py}"
    if [ -f "$ESC" ]; then
      EOS_RUN_ID="$RUN_ID" "$PY" "$ESC" --root "$ROOT" --docs "$DOCS" --stage 3 --reason review_rounds \
        --detail "spec review of $ART reached $MAXR non-approved rounds" || echo "== warning: escalate.py failed" >&2
    else
      echo "== note: scripts/factory/escalate.py not found; open the escalation by hand" >&2
    fi
    rm -f "$STATE"; exit 10;;
  *) printf 'round=%s\nlast_exit=%s\n' "$ROUND" "$RC" > "$STATE"
     echo "== not approved (verdict check exit $RC). Revise the artifact, dispatch fresh reviewers, write verdicts, re-run."
     exit 1;;
esac
