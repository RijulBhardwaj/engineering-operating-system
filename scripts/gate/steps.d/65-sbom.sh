#!/usr/bin/env bash
# CycloneDX SBOM via syft (SUPPLY-R5, G-060); zero components fail; absent tool skips.
# shellcheck source=_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/_lib.sh"
exec "$PY" "$GATE_DIR/_tools.py" sbom
