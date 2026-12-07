#!/usr/bin/env bash
# Run a plugin hook script with whatever Python exists. Hooks FAIL OPEN: if no interpreter is found
# or the script crashes, print one warning to stderr and exit 0 so a broken hook never bricks a session.
# Usage: run-py.sh <script.py> [args...]   (stdin is passed through)
# Interpreter order: $EOS_PYTHON, python3, python, py -3 (Windows launcher under Git Bash).
S="${1:?usage: run-py.sh <script.py> [args...]}"; shift
if [ -n "${EOS_PYTHON:-}" ] && command -v "$EOS_PYTHON" >/dev/null 2>&1; then PY=("$EOS_PYTHON")
elif command -v python3 >/dev/null 2>&1 && python3 -c 'import sys' >/dev/null 2>&1; then PY=(python3)
elif command -v python >/dev/null 2>&1 && python -c 'import sys' >/dev/null 2>&1; then PY=(python)
elif command -v py >/dev/null 2>&1; then PY=(py -3)
else echo "engineering-os: no Python found; hook $(basename "$S") skipped (fail-open)" >&2; exit 0; fi
"${PY[@]}" "$S" "$@"
rc=$?
# 0 = allow/no decision, 2 = deliberate block. Anything else is a crash: fail open.
if [ $rc -ne 0 ] && [ $rc -ne 2 ]; then echo "engineering-os: hook $(basename "$S") failed (exit $rc); skipped (fail-open)" >&2; exit 0; fi
exit $rc
