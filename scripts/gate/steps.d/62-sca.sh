#!/usr/bin/env bash
# SCA (SUPPLY-R4, DEP-R4, G-017): osv-scanner or pip-audit over requirements/lock files only; offline skips.
# shellcheck source=_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/_lib.sh"
exec "$PY" "$GATE_DIR/_tools.py" sca
