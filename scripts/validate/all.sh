#!/usr/bin/env bash
# Run every validation layer and print PASS/FAIL per layer.
#
# Usage: all.sh [--json] [--root DIR]
#   --json      machine-readable result on stdout (layer output is included per layer)
#   --root DIR  validate another checkout/project root (default: this repo)
#
# Layers: schemas, skills-lint, links, counts (--check), vendored, shell (bash -n, plus shellcheck
# if installed). Needs PyYAML + jsonschema: python3 -m pip install -r tests/requirements.txt
# (set EOS_PYTHON to use a venv interpreter). Exit 0 all layers pass, 1 any layer fails.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
PY="${EOS_PYTHON:-python3}"
JSON=0
while [ $# -gt 0 ]; do
  case "$1" in
    --json) JSON=1; shift;;
    --root) ROOT="$(cd "${2:?--root needs a value}" && pwd)"; shift 2;;
    -h|--help) sed -n '2,10p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0;;
    *) echo "unknown argument: $1" >&2; exit 2;;
  esac
done

TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
LAYERS=(schemas skills-lint agents-lint policies-lint links counts vendored shell)

shell_layer() {
  local files rc=0 f
  files="$(cd "$ROOT" && find . -name '*.sh' -not -path './.git/*' -not -path './node_modules/*' \
           -not -path './harness/skills/*' -not -path './harness/video-generation/_eval/*' | sort)"
  for f in $files; do bash -n "$ROOT/$f" || { echo "ERROR $f: bash -n failed"; rc=1; }; done
  if command -v shellcheck >/dev/null 2>&1; then
    # shellcheck disable=SC2086
    (cd "$ROOT" && shellcheck $files) || rc=1
    echo "shell: bash -n + shellcheck over $(echo "$files" | wc -l | tr -d ' ') file(s)"
  else
    echo "shell: bash -n over $(echo "$files" | wc -l | tr -d ' ') file(s); shellcheck NOT installed (skipped)"
  fi
  return $rc
}

run_layer() {
  case "$1" in
    schemas) "$PY" "$HERE/schemas.py" --root "$ROOT";;
    skills-lint) "$PY" "$HERE/skills_lint.py" --root "$ROOT";;
    agents-lint) "$PY" "$HERE/agents_lint.py" --root "$ROOT";;
    policies-lint) "$PY" "$HERE/policies_lint.py" --root "$ROOT";;
    links) "$PY" "$HERE/links.py" --root "$ROOT";;
    counts) "$PY" "$HERE/counts.py" --root "$ROOT" --check;;
    vendored) "$PY" "$HERE/vendored.py" --root "$ROOT";;
    shell) shell_layer;;
  esac
}

FAILS=0
for l in "${LAYERS[@]}"; do
  run_layer "$l" >"$TMP/$l.out" 2>&1; rc=$?
  echo "$rc" >"$TMP/$l.rc"
  if [ "$rc" -eq 0 ]; then st=PASS; else st=FAIL; FAILS=$((FAILS + 1)); fi
  if [ "$JSON" = 0 ]; then
    printf '%-13s %s\n' "$l" "$st"
    [ "$rc" -ne 0 ] && sed 's/^/    /' "$TMP/$l.out"
  fi
done

if [ "$JSON" = 1 ]; then
  EOS_TMP="$TMP" EOS_LAYERS="${LAYERS[*]}" EOS_ROOT="$ROOT" "$PY" -c '
import json, os
t = os.environ["EOS_TMP"]; layers = []
for l in os.environ["EOS_LAYERS"].split():
    rc = int(open(f"{t}/{l}.rc").read())
    layers.append({"layer": l, "status": "PASS" if rc == 0 else "FAIL", "exit_code": rc,
                   "output": open(f"{t}/{l}.out").read().splitlines()})
print(json.dumps({"root": os.environ["EOS_ROOT"], "ok": all(x["exit_code"] == 0 for x in layers), "layers": layers}, indent=2))'
else
  echo "---"
  echo "validate-all: $((${#LAYERS[@]} - FAILS))/${#LAYERS[@]} layers passed"
fi
[ "$FAILS" -eq 0 ]
