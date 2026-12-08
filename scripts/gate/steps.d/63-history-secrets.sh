#!/usr/bin/env bash
# Secret scan over full git history (G-017): gitleaks, else a regex fallback.
# shellcheck source=_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/_lib.sh"
exec "$PY" "$GATE_DIR/_tools.py" history
