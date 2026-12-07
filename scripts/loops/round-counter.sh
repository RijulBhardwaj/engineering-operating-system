#!/usr/bin/env bash
# Count review rounds of a named loop (goldfish, review, deploy-verify, ...) and enforce a cap.
#
# Usage: round-counter.sh <loop> [--cap N] [--reset] [--show] [--dir DIR]
#   <loop>   name, letters/digits/-/_ only
#   --cap    maximum rounds allowed (default 3; policies/delivery-loops.md)
#   --reset  set the count to 0 (new design / new change), then exit 0
#   --show   print the current count, change nothing
#   --dir    state directory (default docs/eos/rounds); every change is also appended to
#            <dir>/../audit/rounds.jsonl so a deleted counter still leaves a trail
# Exit: 0 round recorded and within cap, 10 cap exceeded (stop and escalate to the human), 2 bad usage.
set -euo pipefail
case "${1:-}" in -h|--help|"") sed -n '2,12p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; [ -n "${1:-}" ]; exit $?;; esac
LOOP="$1"; shift
[[ "$LOOP" =~ ^[A-Za-z0-9_-]+$ ]] || { echo "bad loop name: $LOOP" >&2; exit 2; }
CAP=3 MODE=inc DIR="docs/eos/rounds"
while [ $# -gt 0 ]; do
  case "$1" in
    --cap) CAP="${2:?--cap needs a value}"; shift 2;;
    --reset) MODE=reset; shift;;
    --show) MODE=show; shift;;
    --dir) DIR="${2:?--dir needs a value}"; shift 2;;
    *) echo "unknown option: $1" >&2; exit 2;;
  esac
done
[[ "$CAP" =~ ^[1-9][0-9]*$ ]] || { echo "--cap must be a positive integer" >&2; exit 2; }
mkdir -p "$DIR" "$DIR/../audit"
F="$DIR/$LOOP.count"
N=0; [ -f "$F" ] && N="$(tr -dc '0-9' < "$F")"; N="${N:-0}"
log() { printf '{"ts":"%s","loop":"%s","event":"%s","count":%s,"cap":%s}\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$LOOP" "$1" "$2" "$CAP" >> "$DIR/../audit/rounds.jsonl"; }
case "$MODE" in
  show) echo "$LOOP: $N/$CAP"; exit 0;;
  reset) echo 0 > "$F"; log reset 0; echo "$LOOP: reset"; exit 0;;
esac
N=$((N + 1)); echo "$N" > "$F"
if [ "$N" -gt "$CAP" ]; then
  log cap_exceeded "$N"
  echo "$LOOP: round $N exceeds cap $CAP. Stop: pick a materially different approach or escalate to the human. Raising the cap needs human approval." >&2
  exit 10
fi
log round "$N"; echo "$LOOP: round $N/$CAP"
