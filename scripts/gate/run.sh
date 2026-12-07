#!/usr/bin/env bash
# Mechanical QA gate: detect stack, run lint + tests + secret scan, write gate-report.json.
#
# Usage: run.sh [project-dir] [--report FILE]
#   project-dir  directory to check (default: current dir)
#   --report     where to write the JSON report (default: <project-dir>/gate-report.json)
#
# Stacks detected: python (pyproject.toml/setup.py/requirements.txt/*.py tests), node (package.json),
# shell (*.sh files). Python lint = ruff if installed, else compileall (syntax only); tests = pytest.
# Dependency audit = pip-audit / npm audit; SAST = semgrep with a LOCAL config (.semgrep.yml, .semgrep/ or
# EOS_SEMGREP_CONFIG; --metrics=off), else bandit for Python. Report fields: overall (passed|failed),
# complete (false when any step was skipped), skipped (names).
# Secret scan = gitleaks if installed, else a built-in regex scan. Set EOS_PYTHON to pick the interpreter.
# Exit 0 = every step passed or was skipped, 1 = at least one step failed, 2 = bad usage.
# A step that cannot run (tool missing) is "skipped" with a reason, never silently "passed".
set -uo pipefail

PY="${EOS_PYTHON:-python3}"
DIR="." REPORT=""
while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help) sed -n '2,12p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0;;
    --report) REPORT="${2:?--report needs a value}"; shift 2;;
    -*) echo "unknown option: $1" >&2; exit 2;;
    *) DIR="$1"; shift;;
  esac
done
[ -d "$DIR" ] || { echo "not a directory: $DIR" >&2; exit 2; }
DIR="$(cd "$DIR" && pwd)"
REPORT="${REPORT:-$DIR/gate-report.json}"
STEPS="$(mktemp -d)"; trap 'rm -rf "$STEPS"' EXIT
N=0; FAILED=0
STARTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

# step NAME STATUS EXIT OUTPUT_FILE REASON -> records one step
record() {
  N=$((N + 1))
  local f; f="$STEPS/$(printf '%02d' "$N")"
  printf '%s' "$1" > "$f.name"; printf '%s' "$2" > "$f.status"; printf '%s' "$3" > "$f.exit"
  printf '%s' "${5:-}" > "$f.reason"
  if [ -n "${4:-}" ] && [ -f "$4" ]; then tail -n 40 "$4" > "$f.out"; else : > "$f.out"; fi
  printf '[%s] %s%s\n' "$(printf '%s' "$2" | tr '[:lower:]' '[:upper:]')" "$1" "${5:+ ($5)}"
  if [ "$2" = failed ]; then FAILED=1; sed 's/^/    | /' "$f.out"; fi
}

# run NAME CMD... -> runs in $DIR, records pass/fail
run() {
  local name="$1"; shift
  local out="$STEPS/run.out" rc
  (cd "$DIR" && "$@") >"$out" 2>&1; rc=$?
  if [ "$rc" -eq 0 ]; then record "$name" passed 0 "$out"; else record "$name" failed "$rc" "$out"; fi
}
skip() { record "$1" skipped "" "" "$2"; }

# run_net NAME CMD... -> like run, for tools that need the network (dependency audits): capped at
# EOS_NET_TIMEOUT seconds (default 120); a timeout or a network error is "skipped" with the reason,
# never "passed" and never a false "failed".
run_net() {
  local name="$1"; shift
  local out="$STEPS/run.out" rc t="${EOS_NET_TIMEOUT:-120}"
  if command -v timeout >/dev/null 2>&1; then (cd "$DIR" && timeout "$t" "$@") >"$out" 2>&1; rc=$?
  else (cd "$DIR" && "$@") >"$out" 2>&1; rc=$?; fi
  if [ "$rc" -eq 0 ]; then record "$name" passed 0 "$out"
  elif [ "$rc" -eq 124 ]; then record "$name" skipped "" "$out" "timed out after ${t}s"
  elif grep -Eqi 'ConnectionError|Max retries exceeded|ENOTFOUND|EAI_AGAIN|getaddrinfo|Name or service not known|Temporary failure in name resolution|Network is unreachable|network request .* failed|ECONNREFUSED|ETIMEDOUT' "$out"; then
    record "$name" skipped "" "$out" "network unavailable"
  else record "$name" failed "$rc" "$out"; fi
}

HAS_PY=0; HAS_NODE=0; HAS_SH=0
{ [ -f "$DIR/pyproject.toml" ] || [ -f "$DIR/setup.py" ] || [ -f "$DIR/requirements.txt" ] \
  || [ -n "$(find "$DIR" -maxdepth 3 -name '*.py' -not -path '*/node_modules/*' -not -path '*/.venv/*' -print -quit)" ]; } && HAS_PY=1
[ -f "$DIR/package.json" ] && HAS_NODE=1
[ -n "$(find "$DIR" -maxdepth 3 -name '*.sh' -not -path '*/node_modules/*' -not -path '*/.git/*' -print -quit)" ] && HAS_SH=1
STACKS=""
[ $HAS_PY = 1 ] && STACKS="$STACKS python"
[ $HAS_NODE = 1 ] && STACKS="$STACKS node"
[ $HAS_SH = 1 ] && STACKS="$STACKS shell"
echo "== EOS gate: $DIR (stacks:${STACKS:- none detected})"

if [ $HAS_PY = 1 ]; then
  if "$PY" -m ruff --version >/dev/null 2>&1; then run "python lint (ruff)" "$PY" -m ruff check .
  else run "python lint (compileall: syntax only; ruff not installed)" "$PY" -m compileall -q -x '(\.venv|node_modules)' .; fi
  if "$PY" -c 'import pytest' >/dev/null 2>&1; then
    if [ -n "$(find "$DIR" \( -name 'test_*.py' -o -name '*_test.py' \) -not -path '*/.venv/*' -print -quit)" ]; then
      run "python tests (pytest)" "$PY" -m pytest -q -p no:cacheprovider
    else skip "python tests (pytest)" "no test files found"; fi
  else skip "python tests (pytest)" "pytest not importable with $PY"; fi
fi

if [ $HAS_NODE = 1 ]; then
  if command -v npm >/dev/null 2>&1; then
    run "node lint (npm run lint --if-present)" npm run --silent lint --if-present
    run "node tests (npm test --if-present)" npm test --silent --if-present
  else skip "node lint+tests" "npm not installed"; fi
fi

if [ $HAS_SH = 1 ]; then
  SHFILES="$(cd "$DIR" && find . -name '*.sh' -not -path './node_modules/*' -not -path './.git/*' -not -path './.venv/*' | sort)"
  # shellcheck disable=SC2086
  # shellcheck disable=SC2016
  run "shell syntax (bash -n)" bash -c 'for f in $0; do bash -n "$f" || exit 1; done' "$SHFILES"
  if command -v shellcheck >/dev/null 2>&1; then
    # shellcheck disable=SC2086
    run "shell lint (shellcheck)" shellcheck $SHFILES
  else skip "shell lint (shellcheck)" "shellcheck not installed"; fi
fi

# --- dependency audit (offline tools only report what they can reach; a missing tool is skipped) ---
if [ $HAS_PY = 1 ]; then
  if "$PY" -m pip_audit --version >/dev/null 2>&1; then
    if [ -f "$DIR/requirements.txt" ]; then run_net "python dependency audit (pip-audit)" "$PY" -m pip_audit -r requirements.txt --progress-spinner off
    elif [ -f "$DIR/pyproject.toml" ]; then run_net "python dependency audit (pip-audit)" "$PY" -m pip_audit --progress-spinner off .
    else skip "python dependency audit (pip-audit)" "no requirements.txt or pyproject.toml"; fi
  else skip "python dependency audit (pip-audit)" "pip-audit not installed"; fi
fi
if [ $HAS_NODE = 1 ]; then
  if command -v npm >/dev/null 2>&1 && [ -f "$DIR/package-lock.json" ]; then run_net "node dependency audit (npm audit)" npm audit --audit-level=high
  else skip "node dependency audit (npm audit)" "npm or package-lock.json missing"; fi
fi

# --- static security analysis: semgrep only with a local config (no rule download, no metrics) ---
SG_CFG="${EOS_SEMGREP_CONFIG:-}"
[ -z "$SG_CFG" ] && [ -e "$DIR/.semgrep.yml" ] && SG_CFG=".semgrep.yml"
[ -z "$SG_CFG" ] && [ -d "$DIR/.semgrep" ] && SG_CFG=".semgrep"
if [ -n "$SG_CFG" ] && command -v semgrep >/dev/null 2>&1; then
  run "SAST (semgrep, config $SG_CFG)" semgrep scan --config "$SG_CFG" --metrics=off --error --quiet
elif [ $HAS_PY = 1 ] && "$PY" -m bandit --version >/dev/null 2>&1; then
  run "SAST (bandit: medium+ severity, tests excluded)" "$PY" -m bandit -q -r . -x ./.venv,./node_modules,./tests,./test -ll
else
  skip "SAST" "no local semgrep config with semgrep installed, and bandit not installed for Python"
fi

# --- secret scan ---
if command -v gitleaks >/dev/null 2>&1; then
  run "secret scan (gitleaks)" gitleaks detect --no-git --source . --no-banner --redact
else
  PAT='AKIA[0-9A-Z]{16}|-----BEGIN ([A-Z]+ )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{36,}|sk-[A-Za-z0-9_-]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}|((api|secret|access)[_-]?key|token|passwd|password)[[:space:]]*[:=][[:space:]]*["'"'"'][A-Za-z0-9/+_.=-]{16,}["'"'"']'
  OUT="$STEPS/secrets.out"
  (cd "$DIR" && grep -rEIn --exclude-dir=.git --exclude-dir=node_modules --exclude-dir=.venv --exclude-dir=__pycache__ \
      --exclude=gate-report.json --exclude='*.lock' --exclude=package-lock.json -e "$PAT" . \
      | sed -E 's/(["'"'"'])[A-Za-z0-9\/+_.=-]{16,}(["'"'"'])/\1<redacted>\2/g' | head -n 20) >"$OUT" 2>/dev/null
  if [ -s "$OUT" ]; then record "secret scan (regex fallback; gitleaks not installed)" failed 1 "$OUT" "possible secrets, values redacted"
  else record "secret scan (regex fallback; gitleaks not installed)" passed 0 ""; fi
fi

OVERALL=passed; [ "$FAILED" = 1 ] && OVERALL=failed
# Same fingerprint the Stop hook compares against, so a later source edit marks this report stale.
FP="$("$PY" "$(dirname "${BASH_SOURCE[0]}")/../hooks/stop_gate.py" --fingerprint "$DIR" 2>/dev/null || true)"
FP="$FP" STEPS_DIR="$STEPS" DIR="$DIR" STACKS="$STACKS" STARTED="$STARTED" OVERALL="$OVERALL" "$PY" - "$REPORT" <<'PYEOF'
import glob, json, os, sys
d = os.environ["STEPS_DIR"]
steps = []
for name_f in sorted(glob.glob(d + "/*.name")):
    b = name_f[:-5]
    rd = lambda ext: open(b + ext).read()
    ex = rd(".exit")
    steps.append({"name": rd(".name"), "status": rd(".status"), "exit_code": int(ex) if ex else None,
                  "reason": rd(".reason") or None, "output_tail": rd(".out").splitlines()})
skipped = [x["name"] for x in steps if x["status"] == "skipped"]
rep = {"schema_version": 1, "project_dir": os.path.basename(os.environ["DIR"]), "stacks": os.environ["STACKS"].split(),
       "started_at": os.environ["STARTED"], "overall": os.environ["OVERALL"], "complete": not skipped,
       "skipped": skipped, "source_fingerprint": os.environ.get("FP") or None, "steps": steps}
open(sys.argv[1], "w").write(json.dumps(rep, indent=2) + "\n")
PYEOF
echo "== gate: $OVERALL (report: $REPORT)$(grep -q '"complete": false' "$REPORT" 2>/dev/null && echo '; INCOMPLETE: some checks skipped, see "skipped"')"
[ "$FAILED" = 0 ]
