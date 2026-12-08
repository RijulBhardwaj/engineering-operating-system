#!/usr/bin/env bash
# SAST (G-017): bandit on python projects; high severity findings fail; absent tool skips.
# shellcheck source=_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/_lib.sh"
exec "$PY" "$GATE_DIR/_tools.py" sast
