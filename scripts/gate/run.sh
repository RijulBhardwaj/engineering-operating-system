#!/usr/bin/env bash
# Mechanical QA gate: detect stack, run lint + tests + secret scan, write gate-report.json.
#
# Usage: run.sh [project-dir] [--report FILE] [--base REF] [--quick]
#   project-dir  directory to check (default: current dir)
#   --report     where to write the JSON report (default: <project-dir>/gate-report.json)
#   --base REF   git base for diff-based steps (default: origin/HEAD, else HEAD~1; none = those steps skip)
#   --quick      only layers lint, tests, guard
#
# Stacks detected: python (pyproject.toml/setup.py/requirements.txt/*.py tests), node (package.json),
# shell (*.sh files). Python lint = ruff if installed, else compileall (syntax only); tests = pytest.
# Dependency audit (62-sca) = osv-scanner, pip-audit or npm audit; SAST (61-sast) = semgrep with a LOCAL config (.semgrep.yml, .semgrep/ or
# EOS_SEMGREP_CONFIG; --metrics=off), else bandit for Python. Report fields: overall (passed|failed),
# complete (false when any step was skipped), skipped (names).
# Secret scan = gitleaks if installed, else a built-in regex scan. Set EOS_PYTHON to pick the interpreter.
# Plug-in steps: scripts/gate/steps.d/NN-<layer>.sh, then <project>/<gate.steps_dir> (default .eos/steps.d;
# add-only, a name equal to a plugin step exits 2). Config: gate: block of docs/eos/project.yaml.
# Exit 0 = nothing failed and no required layer (gate.required_layers) skipped or absent, 1 = otherwise,
# 2 = bad usage. A step that cannot run (tool missing, exit 3) is "skipped" with a reason, never "passed";
# step exit 3 never leaves run.sh.
set -uo pipefail

PY="${EOS_PYTHON:-python3}"
DIR="." REPORT="" BASE_ARG="" QUICK=0
PLUGIN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help) sed -n '2,19p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0;;
    --report) REPORT="${2:?--report needs a value}"; shift 2;;
    --base) BASE_ARG="${2:?--base needs a value}"; shift 2;;
    --quick) QUICK=1; shift;;
    -*) echo "unknown option: $1" >&2; exit 2;;
    *) DIR="$1"; shift;;
  esac
done
[ -d "$DIR" ] || { echo "not a directory: $DIR" >&2; exit 2; }
DIR="$(cd "$DIR" && pwd)"
REPORT="${REPORT:-$DIR/gate-report.json}"
STEPS="$(mktemp -d)"; trap 'rm -rf "$STEPS"' EXIT
N=0; FAILED=0; LAYER=""
CFG="$STEPS/config.json"
"$PY" "$PLUGIN/scripts/gate/_gate.py" config "$DIR" "$CFG" 2>/dev/null || echo '{"gate":{},"thresholds":{},"profile":"standard"}' > "$CFG"
cfgget() { "$PY" -c 'import json,sys; d=json.load(open(sys.argv[1])); 
for k in sys.argv[2].split("."): d=d.get(k) if isinstance(d,dict) else None
print(",".join(d) if isinstance(d,list) else ("" if d is None else d))' "$CFG" "$1"; }
PROFILE="$(cfgget profile)"
REQUIRED="$(cfgget gate.required_layers)"
[ "$PROFILE" = strict ] && case ",$REQUIRED," in *,mutation,*) ;; *) REQUIRED="${REQUIRED:+$REQUIRED,}mutation";; esac
if [ "$QUICK" = 1 ]; then
  Q=""; for l in ${REQUIRED//,/ }; do case "$l" in lint|tests|guard) Q="${Q:+$Q,}$l";; esac; done; REQUIRED="$Q"
fi
# base ref: explicit, else origin/HEAD, else HEAD~1, else none
GIT_OK=0
if [ "$(git -C "$DIR" rev-parse --show-toplevel 2>/dev/null)" = "$DIR" ]; then GIT_OK=1; fi
BASE=""
if [ "$GIT_OK" = 1 ]; then
  if [ -n "$BASE_ARG" ]; then
    git -C "$DIR" rev-parse --verify -q "$BASE_ARG^{commit}" >/dev/null || { echo "unresolvable --base: $BASE_ARG" >&2; exit 2; }
    BASE="$BASE_ARG"
  elif git -C "$DIR" rev-parse --verify -q "origin/HEAD^{commit}" >/dev/null; then BASE="origin/HEAD"
  elif git -C "$DIR" rev-parse --verify -q "HEAD~1^{commit}" >/dev/null; then BASE="HEAD~1"; fi
fi
STARTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

# step NAME STATUS EXIT OUTPUT_FILE REASON -> records one step
record() {
  N=$((N + 1))
  local f; f="$STEPS/$(printf '%02d' "$N")"
  printf '%s' "$1" > "$f.name"; printf '%s' "$2" > "$f.status"; printf '%s' "$3" > "$f.exit"
  printf '%s' "${5:-}" > "$f.reason"; printf '%s' "$LAYER" > "$f.layer"
  if [ "${ADVISORY:-0}" = 1 ]; then printf 1 > "$f.advisory"; else : > "$f.advisory"; fi
  if [ -n "${4:-}" ] && [ -f "$4" ]; then tail -n 40 "$4" > "$f.out"; else : > "$f.out"; fi
  printf '[%s] %s%s\n' "$(printf '%s' "$2" | tr '[:lower:]' '[:upper:]')" "$1" "${5:+ ($5)}"
  if [ "$2" = failed ] && [ "${ADVISORY:-0}" != 1 ]; then FAILED=1; fi
  if [ "$2" = failed ]; then sed 's/^/    | /' "$f.out"; fi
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
  LAYER=lint
  if "$PY" -m ruff --version >/dev/null 2>&1; then run "python lint (ruff)" "$PY" -m ruff check .
  else run "python lint (compileall: syntax only; ruff not installed)" "$PY" -m compileall -q -x '(\.venv|node_modules)' .; fi
  LAYER=tests
  if "$PY" -c 'import pytest' >/dev/null 2>&1; then
    if [ -n "$(find "$DIR" \( -name 'test_*.py' -o -name '*_test.py' \) -not -path '*/.venv/*' -print -quit)" ]; then
      run "python tests (pytest)" "$PY" -m pytest -q -p no:cacheprovider
    else skip "python tests (pytest)" "no test files found"; fi
  else skip "python tests (pytest)" "pytest not importable with $PY"; fi
fi

if [ $HAS_NODE = 1 ]; then
  LAYER=lint
  if command -v npm >/dev/null 2>&1; then
    run "node lint (npm run lint --if-present)" npm run --silent lint --if-present
    LAYER=tests
    run "node tests (npm test --if-present)" npm test --silent --if-present
  else LAYER=tests; skip "node lint+tests" "npm not installed"; fi
fi

if [ $HAS_SH = 1 ]; then
  LAYER=lint
  SHFILES="$(cd "$DIR" && find . -name '*.sh' -not -path './node_modules/*' -not -path './.git/*' -not -path './.venv/*' | sort)"
  # shellcheck disable=SC2086
  # shellcheck disable=SC2016
  run "shell syntax (bash -n)" bash -c 'for f in $0; do bash -n "$f" || exit 1; done' "$SHFILES"
  if command -v shellcheck >/dev/null 2>&1; then
    # shellcheck disable=SC2086
    run "shell lint (shellcheck)" shellcheck $SHFILES
  else skip "shell lint (shellcheck)" "shellcheck not installed"; fi
fi

# Dependency audit (SCA) and SAST run as plug-in steps 62-sca and 61-sast (scripts/gate/_tools.py).

# --- secret scan ---
LAYER=secrets
if [ "$QUICK" = 1 ]; then :
elif command -v gitleaks >/dev/null 2>&1; then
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

# --- plug-in steps (plugin dir first, then project-local; project steps add, never shadow) ---
PSTEPS="$PLUGIN/scripts/gate/steps.d"
PROJ_STEPS_REL="$(cfgget gate.steps_dir)"; PROJ_STEPS_REL="${PROJ_STEPS_REL:-.eos/steps.d}"
PROJ_STEPS="$DIR/$PROJ_STEPS_REL"
ls_steps() { [ -d "$1" ] && find "$1" -maxdepth 1 -type f -name '[0-9][0-9]-*' | sort; }
if [ -d "$PROJ_STEPS" ]; then
  for f in $(ls_steps "$PROJ_STEPS"); do
    if [ -e "$PSTEPS/$(basename "$f")" ]; then
      echo "project step shadows a plugin step: $PROJ_STEPS_REL/$(basename "$f")" >&2; exit 2
    fi
  done
fi
FEATURES=""; for c in "$DIR/docs/eos/features.json" "$DIR/features.json"; do [ -f "$c" ] && { FEATURES="$c"; break; }; done
THR="$STEPS/thresholds.json"; "$PY" -c 'import json,sys; json.dump(json.load(open(sys.argv[1]))["thresholds"], open(sys.argv[2],"w"))' "$CFG" "$THR"
for f in $(ls_steps "$PSTEPS") $(ls_steps "$PROJ_STEPS"); do
  base="$(basename "$f")"; stem="${base%.*}"; LAYER="${stem#*-}"
  if [ "$QUICK" = 1 ]; then case "$LAYER" in guard) ;; *) continue;; esac; fi
  if [ "$PROFILE" = lite ] && [ "$LAYER" = mutation ]; then skip "$stem" "profile lite skips mutation"; continue; fi
  ADVISORY=0; [ "$PROFILE" = standard ] && [ "$LAYER" = mutation ] && ADVISORY=1
  out="$STEPS/step.out"; sj="$STEPS/step.json"; rm -f "$sj"
  EOS_PROJECT_DIR="$DIR" EOS_PLUGIN_DIR="$PLUGIN" EOS_BASE_REF="$BASE" EOS_STEP_OUT="$sj" EOS_FEATURES="$FEATURES" \
    EOS_THRESHOLDS="$THR" EOS_PYTHON="$PY" EOS_CMD_TEST="$(cfgget gate.commands.test)" \
    EOS_CMD_LINT="$(cfgget gate.commands.lint)" EOS_CMD_MUTATION="$(cfgget gate.commands.mutation)" \
    EOS_DEP_ALLOWLIST="$(cfgget gate.dep_allowlist)" EOS_MUTATION_THRESHOLD="$(cfgget gate.mutation_threshold)" \
    bash -c 'cd "$EOS_PROJECT_DIR" && exec bash "$0"' "$f" >"$out" 2>&1; rc=$?
  detail=""; [ -f "$sj" ] && detail="$("$PY" -c 'import json,sys; print(json.load(open(sys.argv[1])).get("detail",""))' "$sj" 2>/dev/null)"
  case "$rc" in
    0) record "$stem" passed 0 "$out" "$detail";;
    3) record "$stem" skipped 3 "" "${detail:-$(tail -n 1 "$out")}";;
    1) record "$stem" failed 1 "$out" "$detail";;
    *) record "$stem" failed "$rc" "$out" "unexpected step exit code $rc";;
  esac
  ADVISORY=0
done
ADVISORY=0

# --- required layers: a skipped or absent layer in gate.required_layers is a failure ---
UNMET=""
for l in ${REQUIRED//,/ }; do
  npass=0; nskip=0
  for lf in "$STEPS"/*.layer; do
    [ -f "$lf" ] || continue
    [ "$(cat "$lf")" = "$l" ] || continue
    case "$(cat "${lf%.layer}.status")" in passed) npass=$((npass + 1));; skipped) nskip=$((nskip + 1));; esac
  done
  if [ "$npass" = 0 ] || [ "$nskip" -gt 0 ]; then
    why="no step ran"; [ "$nskip" -gt 0 ] && why="$nskip step(s) skipped"
    UNMET="${UNMET:+$UNMET|}$l: $why"; FAILED=1
    echo "[FAILED] required layer $l ($why)"
  fi
done

OVERALL=passed; [ "$FAILED" = 1 ] && OVERALL=failed
# Same fingerprint the Stop hook compares against, so a later source edit marks this report stale.
FP="$("$PY" "$(dirname "${BASH_SOURCE[0]}")/../hooks/stop_gate.py" --fingerprint "$DIR" 2>/dev/null || true)"
FP="$FP" STEPS_DIR="$STEPS" CFG="$CFG" BASE="$BASE" REQUIRED="$REQUIRED" UNMET="$UNMET" DIR="$DIR" STACKS="$STACKS" STARTED="$STARTED" OVERALL="$OVERALL" "$PY" "$PLUGIN/scripts/gate/_gate.py" report "$STEPS" "$REPORT"
echo "== gate: $OVERALL (report: $REPORT)$(grep -q '"complete": false' "$REPORT" 2>/dev/null && echo '; INCOMPLETE: some checks skipped, see "skipped"')"
[ "$FAILED" = 0 ]
