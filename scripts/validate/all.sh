#!/usr/bin/env bash
# Run every validation layer and print PASS/FAIL per layer.
#
# Usage: all.sh [--json] [--root DIR] [--skip LAYER[,LAYER]]
#   --json      machine-readable result on stdout (layer output is included per layer)
#   --root DIR  validate another checkout/project root (default: this repo)
#   --skip L    do not run layer L (repeatable, comma separated); unknown name exits 2
#
# Layers: schemas, skills-lint, skill-map, links, counts (--check), vendored, shell (bash -n, plus shellcheck
# if installed), agents-lint, policies-lint, permissions-lint, rulesets, project-docs. skill-map and the
# last five report SKIP (not a failure) when their input is absent: registry/skill-map.yaml, .claude/agents,
# policies/, .claude/settings*.json or hooks/*.json, .github/rulesets/main.json, <root>/docs/eos. Needs PyYAML + jsonschema: python3 -m pip install -r tests/requirements.txt
# (set EOS_PYTHON to use a venv interpreter). Exit 0 all layers pass, 1 any layer fails.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
PY="${EOS_PYTHON:-python3}"
JSON=0
SKIP=" "
ALL_LAYERS=(schemas skills-lint skill-map links counts vendored shell agents-lint policies-lint permissions-lint rulesets project-docs)
while [ $# -gt 0 ]; do
  case "$1" in
    --json) JSON=1; shift;;
    --root) ROOT="$(cd "${2:?--root needs a value}" && pwd)"; shift 2;;
    --skip)
      for x in $(echo "${2:?--skip needs a value}" | tr ',' ' '); do
        case " ${ALL_LAYERS[*]} " in *" $x "*) SKIP="$SKIP$x ";; *) echo "unknown layer: $x" >&2; exit 2;; esac
      done
      shift 2;;
    -h|--help) sed -n '2,14p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0;;
    *) echo "unknown argument: $1" >&2; exit 2;;
  esac
done

TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
LAYERS=()
for l in "${ALL_LAYERS[@]}"; do case "$SKIP" in *" $l "*) ;; *) LAYERS+=("$l");; esac; done

shell_layer() {
  local files rc=0 f
  files="$(cd "$ROOT" && find . -name '*.sh' -not -path './.git/*' -not -path './node_modules/*' \
           -not -path './harness/skills/*' -not -path './harness/video-generation/_eval/*' | sort)"
  for f in $files; do bash -n "$ROOT/$f" || { echo "ERROR $f: bash -n failed"; rc=1; }; done
  if [ -z "$files" ]; then
    echo "shell: no .sh files"
  elif command -v shellcheck >/dev/null 2>&1; then
    # shellcheck disable=SC2086
    (cd "$ROOT" && shellcheck $files) || rc=1
    echo "shell: bash -n + shellcheck over $(echo "$files" | wc -l | tr -d ' ') file(s)"
  else
    echo "shell: bash -n over $(echo "$files" | wc -l | tr -d ' ') file(s); shellcheck NOT installed (skipped)"
  fi
  return $rc
}

# project-docs: run the spec/task lints whose input exists under docs/eos; a lint with no input
# is skipped, and the layer is n/a (exit 3) when nothing could be linted. Arguments follow
# INTERFACES.md section 2. A lint script that is missing while its input exists is a failure.
project_docs_layer() {
  local D="$ROOT/docs/eos" rc=0 ran=0
  [ -d "$D" ] || { echo "no docs/eos in $ROOT"; return 3; }
  try() { # try NAME INPUT-PATH ARGS...
    local n="$1" in="$2"; shift 2
    [ -e "$in" ] || return 0
    if [ ! -f "$HERE/$n" ]; then echo "ERROR $n: script missing"; rc=1; return 0; fi
    ran=$((ran + 1)); echo "-- $n"
    "$PY" "$HERE/$n" --root "$ROOT" --docs "$D" "$@" || rc=1
  }
  try prd_lint.py "$D/PRD.md"
  try tasks_lint.py "$D/features.json"
  try design_lint.py "$D/design.md"
  try nfr_lint.py "$D/PRD.md"
  try threat_lint.py "$D/threat-model.md"
  try adr_lint.py "$(compgen -G "$D/adr/ADR-*.md" | head -n1)"
  if [ -e "$D/PRD.md" ] && [ -e "$D/design.md" ] && [ -e "$D/test-plan.md" ]; then
    if [ -e "$D/features.json" ]; then try trace.py "$D/PRD.md" --tasks "$D/features.json"
    else try trace.py "$D/PRD.md"; fi
  fi
  [ "$ran" -gt 0 ] || { echo "no project docs to lint"; return 3; }
  return $rc
}

na() { [ -e "$1" ] || { echo "n/a: $1 not present"; return 3; }; }

run_layer() {
  case "$1" in
    schemas) "$PY" "$HERE/schemas.py" --root "$ROOT";;
    skills-lint) "$PY" "$HERE/skills_lint.py" --root "$ROOT";;
    skill-map) "$PY" "$HERE/skill_map_lint.py" --root "$ROOT";;
    links) "$PY" "$HERE/links.py" --root "$ROOT";;
    counts) "$PY" "$HERE/counts.py" --root "$ROOT" --check;;
    vendored) "$PY" "$HERE/vendored.py" --root "$ROOT";;
    shell) shell_layer;;
    agents-lint) na "$ROOT/.claude/agents" && "$PY" "$HERE/agents_lint.py" --root "$ROOT" --strict;;
    policies-lint) na "$ROOT/policies" && "$PY" "$HERE/policies_lint.py" --root "$ROOT" --portability;;
    permissions-lint)
      if compgen -G "$ROOT/.claude/settings*.json" >/dev/null || compgen -G "$ROOT/hooks/*.json" >/dev/null; then
        "$PY" "$HERE/permissions_lint.py" --root "$ROOT"; else echo "n/a: no permission configs"; return 3; fi;;
    rulesets) na "$ROOT/.github/rulesets/main.json" && "$PY" "$HERE/rulesets.py" --root "$ROOT";;
    project-docs) project_docs_layer;;
  esac
}

FAILS=0; SKIPS=0
for l in "${LAYERS[@]}"; do
  run_layer "$l" >"$TMP/$l.out" 2>&1; rc=$?
  echo "$rc" >"$TMP/$l.rc"
  if [ "$rc" -eq 0 ]; then st=PASS
  elif [ "$rc" -eq 3 ]; then st=SKIP; SKIPS=$((SKIPS + 1))
  else st=FAIL; FAILS=$((FAILS + 1)); fi
  if [ "$JSON" = 0 ]; then
    printf '%-17s %s\n' "$l" "$st"
    [ "$st" = FAIL ] && sed 's/^/    /' "$TMP/$l.out"
  fi
done

if [ "$JSON" = 1 ]; then
  EOS_TMP="$TMP" EOS_LAYERS="${LAYERS[*]}" EOS_ROOT="$ROOT" "$PY" -c '
import json, os
t = os.environ["EOS_TMP"]; layers = []
for l in os.environ["EOS_LAYERS"].split():
    rc = int(open(f"{t}/{l}.rc").read())
    layers.append({"layer": l, "status": {0: "PASS", 3: "SKIP"}.get(rc, "FAIL"), "exit_code": rc,
                   "output": open(f"{t}/{l}.out").read().splitlines()})
print(json.dumps({"root": os.environ["EOS_ROOT"], "ok": all(x["exit_code"] in (0, 3) for x in layers), "layers": layers}, indent=2))'
else
  echo "---"
  echo "validate-all: $((${#LAYERS[@]} - FAILS - SKIPS))/${#LAYERS[@]} layers passed ($SKIPS skipped as n/a)"
fi
[ "$FAILS" -eq 0 ]
