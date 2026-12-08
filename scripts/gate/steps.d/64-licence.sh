#!/usr/bin/env bash
# Licence allowlist (SUPPLY-R6, G-017): pip-licenses output against .eos/licence-allowlist.txt.
# shellcheck source=_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/_lib.sh"
exec "$PY" "$GATE_DIR/_tools.py" licence
