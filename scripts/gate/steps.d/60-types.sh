#!/usr/bin/env bash
# Type check (G-017): mypy when configured, tsc when tsconfig.json exists; else skipped.
# shellcheck source=_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/_lib.sh"
exec "$PY" "$GATE_DIR/_tools.py" types
