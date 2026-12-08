#!/usr/bin/env bash
# Design gate: lints plus verdict check for stages 2 and 3 (INTERFACES sections 3, 6, 8).
#
# Usage: design-gate.sh [--profile lite|standard|strict] [--no-verdict] [--root DIR] [--docs DIR]
#   --profile     default from project.yaml: strict if risk_tier high; lite if size small and
#                 risk_tier low; else standard
#   --no-verdict  lints only (stage 2); without it also `verdict.py check` on design.md
#                 requiring goldfish and elephant (strict adds --min-attestation audit)
# Lints run from scripts/validate (override dir: $EOS_LINT_DIR): prd_lint, adr_lint (when
# ADRs exist), design_lint, nfr_lint, threat_lint (these three skipped under lite), trace.
# A lint script that is missing counts as a failure, never as a pass.
# Exit codes: 0 pass | 1 any check failed | 2 usage | 10 verdict review rounds exceeded
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${EOS_PYTHON:-python3}"
LINTS="${EOS_LINT_DIR:-$HERE/../validate}"
PROFILE="" NOV=0 ROOT="$PWD" DOCS=""
while [ $# -gt 0 ]; do
  case "$1" in
    --profile) PROFILE="${2:?--profile needs a value}"; shift 2;;
    --no-verdict) NOV=1; shift;;
    --root) ROOT="${2:?}"; shift 2;;
    --docs) DOCS="${2:?}"; shift 2;;
    -h|--help) sed -n '2,14p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0;;
    *) echo "unknown argument: $1" >&2; exit 2;;
  esac
done
[ -d "$ROOT" ] || { echo "root not found: $ROOT" >&2; exit 2; }
ROOT="$(cd "$ROOT" && pwd)"; DOCS="${DOCS:-$ROOT/docs/eos}"
if [ -z "$PROFILE" ]; then
  PROFILE="$("$PY" - "$ROOT" "$DOCS" <<'PYEOF'
import pathlib, sys
root, docs = map(pathlib.Path, sys.argv[1:3])
d = {}
try:
    import yaml
    for c in (docs / "project.yaml", root / "project.yaml"):
        if c.is_file():
            d = yaml.safe_load(c.read_text()) or {}
            break
except Exception:
    pass
tier, size = d.get("risk_tier"), d.get("size")
print("strict" if tier == "high" else "lite" if size == "small" and tier == "low" else "standard")
PYEOF
)"
fi
case "$PROFILE" in lite|standard|strict) ;; *) echo "bad profile: $PROFILE" >&2; exit 2;; esac
echo "== design-gate: profile $PROFILE, docs $DOCS"
FAIL=0
lint() { # name args...
  local name="$1"; shift
  if [ ! -f "$LINTS/$name" ]; then echo "[FAIL] $name (script not found in $LINTS)"; FAIL=1; return; fi
  if out="$("$PY" "$LINTS/$name" --root "$ROOT" --docs "$DOCS" "$@" 2>&1)"; then echo "[PASS] $name"
  else echo "[FAIL] $name"; printf '%s\n' "$out" | sed 's/^/    | /'; FAIL=1; fi
}
lint prd_lint.py
ls "$DOCS"/adr/ADR-*.md >/dev/null 2>&1 && lint adr_lint.py
if [ "$PROFILE" != lite ]; then lint design_lint.py; lint nfr_lint.py; lint threat_lint.py
else echo "[SKIP] design_lint.py nfr_lint.py threat_lint.py (profile lite)"; fi
lint trace.py --prd "$DOCS/PRD.md" --design "$DOCS/design.md" --test-plan "$DOCS/test-plan.md"
RC=0
if [ "$NOV" = 0 ]; then
  V=("$PY" "$HERE/verdict.py" check --root "$ROOT" --docs "$DOCS" --artifact "$DOCS/design.md" --require "goldfish,elephant")
  [ "$PROFILE" = strict ] && V+=(--min-attestation audit)
  if out="$("${V[@]}" 2>&1)"; then echo "[PASS] verdict check"
  else RC=$?; echo "[FAIL] verdict check"; printf '%s\n' "$out" | sed 's/^/    | /'; FAIL=1; fi
fi
if [ "$RC" = 10 ]; then echo "FAIL design-gate: review rounds exceeded"; exit 10; fi
[ "$FAIL" = 0 ] && { echo "PASS design-gate"; exit 0; }
echo "FAIL design-gate"; exit 1
