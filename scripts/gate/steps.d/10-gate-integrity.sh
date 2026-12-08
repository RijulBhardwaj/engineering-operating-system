#!/usr/bin/env bash
# Gate integrity (CI-R4, G-018): changes to .eos/**, workflows, scripts/gate/** or linter configs need an
# approval record scope gate-change whose artifact_sha256 is the hash of that diff (INTERFACES section 4).
# Produce the diff to approve with: _gate.py diff --root . --base REF > gate.diff
# shellcheck source=_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/_lib.sh"
need_base
APPR="${EOS_PROJECT_DIR:-.}/docs/eos/security/approvals.jsonl"
H="$("$PY" "$GATE_DIR/_gate.py" diff-hash --root "${EOS_PROJECT_DIR:-.}" --base "$EOS_BASE_REF")" || step_skip "cannot diff against $EOS_BASE_REF"
D="$("$PY" "$GATE_DIR/_gate.py" diff --root "${EOS_PROJECT_DIR:-.}" --base "$EOS_BASE_REF" | wc -c)"
[ "$D" -gt 0 ] || step_pass "no gate-sensitive paths changed"
if [ -f "$APPR" ] && "$PY" -c 'import json,sys
h=sys.argv[2]
for l in open(sys.argv[1]):
    try: r=json.loads(l)
    except ValueError: continue
    if r.get("scope")=="gate-change" and r.get("artifact_sha256")==h: sys.exit(0)
sys.exit(1)' "$APPR" "$H"; then
  step_pass "gate-sensitive diff approved ($H)"
fi
step_fail "gate-sensitive paths changed without a gate-change approval for diff $H"
