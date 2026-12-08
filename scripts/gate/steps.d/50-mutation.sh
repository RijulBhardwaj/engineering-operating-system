#!/usr/bin/env bash
# Diff-scoped mutation score (TEST-R5, G-016); skipped when mutmut or gate.commands.mutation is absent.
# shellcheck source=_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/_lib.sh"
exec "$PY" "$GATE_DIR/_tools.py" mutation
