#!/usr/bin/env bash
# Show which of the 12 EOS lifecycle stages have artifacts under <project-dir>/docs/eos/ and the next action.
#
# Usage: eos-status.sh [project-dir] [--json]
#   project-dir  default: $CLAUDE_PROJECT_DIR, else the current directory
#   --json       machine-readable output
#
# Stage is done when its artifact exists under docs/eos/ (same table as skills/eos/SKILL.md):
#   1 PRD.md + project.yaml | 2 design.md | 3 goldfish-review.md containing APPROVED
#   4 adr/ADR-*.md with Status: Accepted | 5 tasks.md | 6 build-log.md
#   7 gate-report.json with "overall": "pass..." | 8 review-findings.md | 9 validation.md
#   10 SETUP_AND_RUN.md + ship-report.md | 11 postmortem.md or "no incident" in ship-report.md | 12 retro.md
# The current stage is the first one not done. Later artifacts without earlier ones are flagged.
# Read-only. Always exits 0 (safe in a SessionStart hook); exit 2 only for bad usage.
set -euo pipefail

DIR="" JSON=0
for a in "$@"; do
  case "$a" in
    -h|--help) sed -n '2,13p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0;;
    --json) JSON=1;;
    -*) echo "unknown option: $a" >&2; exit 2;;
    *) DIR="$a";;
  esac
done
DIR="${DIR:-${CLAUDE_PROJECT_DIR:-.}}"
[ -d "$DIR" ] || { echo "not a directory: $DIR" >&2; exit 2; }
E="$DIR/docs/eos"

has() { [ -f "$E/$1" ]; }
adr_accepted() {
  local f
  for f in "$E"/adr/ADR-*.md; do
    if [ -f "$f" ] && grep -Eiq 'status[*:[:space:]]*accepted' "$f"; then basename "$f"; return 0; fi
  done
  return 1
}

NAMES=("Requirements" "Plan (design doc)" "Goldfish review" "Architecture + ADR" "Task decomposition" "Implementation"
       "QA gate" "Review council" "Infra/compliance/perf validation" "Merge, deploy, verify" "Monitor + feedback" "Self-optimization")
SKILLS=(eos-init eos-spec eos-spec eos-adr eos-build-loop eos-build-loop eos-build-loop eos-review eos-validate eos-ship eos-ship eos-ship)
DONE=(); EVID=()
set_stage() { DONE+=("$1"); EVID+=("$2"); }

# stage ok|no OK_EVIDENCE MISSING_EVIDENCE
stage() { if [ "$1" = ok ]; then set_stage 1 "$2"; else set_stage 0 "$3"; fi; }
t() { if "$@"; then echo ok; else echo no; fi; }
has_all() { local f; for f in "$@"; do has "$f" || return 1; done; }
approved() { has goldfish-review.md && grep -q 'APPROVED' "$E/goldfish-review.md"; }
gate_pass() { has gate-report.json && grep -Eq '"overall"[[:space:]]*:[[:space:]]*"pass' "$E/gate-report.json"; }
no_incident() { has ship-report.md && grep -Eiq 'no incident' "$E/ship-report.md"; }

stage "$(t has_all PRD.md project.yaml)" "PRD.md, project.yaml" "needs PRD.md and project.yaml"
stage "$(t has design.md)" "design.md" "needs design.md"
stage "$(t approved)" "goldfish-review.md (APPROVED)" "needs goldfish-review.md with verdict APPROVED"
if a="$(adr_accepted)"; then set_stage 1 "adr/$a (Accepted)"; else set_stage 0 "needs adr/ADR-*.md with Status: Accepted"; fi
stage "$(t has tasks.md)" "tasks.md" "needs tasks.md"
stage "$(t has build-log.md)" "build-log.md" "needs build-log.md"
stage "$(t gate_pass)" "gate-report.json (pass)" "needs gate-report.json with a passing overall result"
stage "$(t has review-findings.md)" "review-findings.md" "needs review-findings.md"
stage "$(t has validation.md)" "validation.md" "needs validation.md"
stage "$(t has_all SETUP_AND_RUN.md ship-report.md)" "SETUP_AND_RUN.md, ship-report.md" "needs SETUP_AND_RUN.md and ship-report.md"
if has postmortem.md; then set_stage 1 "postmortem.md"
elif no_incident; then set_stage 1 "ship-report.md (no incident)"
else set_stage 0 "needs postmortem.md or a 'no incident' line in ship-report.md"; fi
stage "$(t has retro.md)" "retro.md" "needs retro.md"

CUR=0; ANY=0; LAST_DONE=0
for i in $(seq 0 11); do
  if [ "${DONE[$i]}" = 1 ]; then ANY=1; LAST_DONE=$((i + 1)); elif [ "$CUR" = 0 ]; then CUR=$((i + 1)); fi
done
WARN=()
if [ "$CUR" != 0 ] && [ "$LAST_DONE" -gt "$CUR" ]; then
  WARN+=("stage $LAST_DONE has artifacts but stage $CUR is not done; fix the earlier stage first (contradictory evidence)")
fi

if [ "$ANY" = 0 ]; then NEXT_SKILL="eos-init"; NEXT_MSG="no docs/eos artifacts yet; start discovery and the PRD"
elif [ "$CUR" = 0 ]; then NEXT_SKILL=""; NEXT_MSG="all 12 stages have artifacts; start a new cycle for the next change"
else NEXT_SKILL="${SKILLS[$((CUR - 1))]}"; NEXT_MSG="${EVID[$((CUR - 1))]}"; fi

if [ "$JSON" = 1 ]; then
  EOS_WARN="$(printf '%s\n' "${WARN[@]:-}")"
  export EOS_DIR="$DIR" EOS_CUR="$CUR" EOS_SKILL="$NEXT_SKILL" EOS_MSG="$NEXT_MSG" EOS_WARN
  export EOS_NAMES; EOS_NAMES="$(printf '%s\n' "${NAMES[@]}")"
  export EOS_DONE; EOS_DONE="$(printf '%s\n' "${DONE[@]}")"
  export EOS_EVID; EOS_EVID="$(printf '%s\n' "${EVID[@]}")"
  "${EOS_PYTHON:-python3}" -c '
import json, os
e = os.environ
names, done, evid = e["EOS_NAMES"].split("\n"), e["EOS_DONE"].split("\n"), e["EOS_EVID"].split("\n")
cur = int(e["EOS_CUR"])
print(json.dumps({
  "project_dir": e["EOS_DIR"],
  "current_stage": cur or None,
  "next_skill": ("/engineering-os:" + e["EOS_SKILL"]) if e["EOS_SKILL"] else None,
  "next_action": e["EOS_MSG"],
  "warnings": [w for w in e["EOS_WARN"].split("\n") if w],
  "stages": [{"stage": i + 1, "name": n, "done": done[i] == "1", "evidence": evid[i]} for i, n in enumerate(names)],
}, indent=2))'
  exit 0
fi

echo "EOS status for: $DIR"
for i in $(seq 0 11); do
  mark=" "; [ "${DONE[$i]}" = 1 ] && mark="x"
  printf ' [%s] %2d %-34s %s\n' "$mark" $((i + 1)) "${NAMES[$i]}" "${EVID[$i]}"
done
for w in "${WARN[@]:-}"; do [ -n "$w" ] && echo "WARN: $w"; done
if [ "$ANY" = 0 ]; then
  echo "Current stage: none (no docs/eos/ artifacts)"
elif [ "$CUR" = 0 ]; then
  echo "Current stage: complete"
else
  echo "Current stage: $CUR ${NAMES[$((CUR - 1))]}"
fi
if [ -f "$DIR/docs/eos/run-state.json" ]; then
  echo "Note: this project uses the factory runner; its state is authoritative: python3 scripts/factory/run.py status --root \"$DIR\""
fi
if [ -n "$NEXT_SKILL" ]; then echo "Next action: run /engineering-os:$NEXT_SKILL ($NEXT_MSG)"; else echo "Next action: $NEXT_MSG"; fi
