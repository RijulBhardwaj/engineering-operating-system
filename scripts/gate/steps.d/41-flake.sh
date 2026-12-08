#!/usr/bin/env bash
# Flake rerun (FLAKY-R1, G-015): new tests run flake_runs times; inconsistent results fail.
# shellcheck source=_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/_lib.sh"
exec "$PY" "$GATE_DIR/_tools.py" flake
