#!/usr/bin/env bash
# Red then green (TEST-R2, G-015): each new python test fails on the base ref and passes now.
# shellcheck source=_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/_lib.sh"
exec "$PY" "$GATE_DIR/_tools.py" redgreen
