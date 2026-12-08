# shellcheck shell=bash
# Helpers for gate steps (sourced, not a step: the loader only runs NN-<layer> files).
# A step exits 0 passed, 1 failed, 3 skipped, and may write {status, detail} to $EOS_STEP_OUT.
PY="${EOS_PYTHON:-python3}"
export GATE_DIR="${EOS_PLUGIN_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)}/scripts/gate"

_step_out() {
  [ -n "${EOS_STEP_OUT:-}" ] || return 0
  "$PY" -c 'import json,sys; json.dump({"status":sys.argv[1],"detail":sys.argv[2]}, open(sys.argv[3],"w"))' \
    "$1" "$2" "$EOS_STEP_OUT"
}
step_pass() { _step_out passed "${1:-}"; [ -z "${1:-}" ] || echo "$1"; exit 0; }
step_fail() { _step_out failed "$1"; echo "$1"; exit 1; }
step_skip() { _step_out skipped "$1"; echo "SKIP: $1"; exit 3; }
have() { command -v "$1" >/dev/null 2>&1; }
need_base() { [ -n "${EOS_BASE_REF:-}" ] || step_skip "no base ref (not a git repository root, or no origin/HEAD or HEAD~1); pass --base REF"; }
# run a gate script, mapping its exit code onto the step result (0 pass, 3 skip, else fail)
relay() {
  local out rc; out="$("$@" 2>&1)"; rc=$?
  case "$rc" in
    0) step_pass "$(printf '%s' "$out" | tail -n 1)";;
    3) step_skip "$(printf '%s' "$out" | tail -n 1 | sed 's/^SKIP [^:]*: //')";;
    *) printf '%s\n' "$out"; _step_out failed "$(printf '%s' "$out" | tail -n 1)"; exit 1;;
  esac
}
