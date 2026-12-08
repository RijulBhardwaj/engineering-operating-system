#!/usr/bin/env bash
# Dependency step: deps-check.sh against the base ref (G-014, SUPPLY-R1, SUPPLY-R2, DEP-R3).
# shellcheck source=_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/_lib.sh"
need_base
args=(--base "$EOS_BASE_REF" --root "${EOS_PROJECT_DIR:-.}")
[ -n "${EOS_DEP_ALLOWLIST:-}" ] && args+=(--allowlist "$EOS_DEP_ALLOWLIST")
relay bash "$GATE_DIR/deps-check.sh" "${args[@]}"
