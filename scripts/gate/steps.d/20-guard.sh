#!/usr/bin/env bash
# Guard step: guard-tests.sh against the base ref (G-013). EOS_TASK selects a features.json task.
# shellcheck source=_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/_lib.sh"
need_base
args=(--base "$EOS_BASE_REF" --root "${EOS_PROJECT_DIR:-.}")
[ -n "${EOS_FEATURES:-}" ] && [ -n "${EOS_TASK:-}" ] && args+=(--features "$EOS_FEATURES" --task "$EOS_TASK")
relay bash "$GATE_DIR/guard-tests.sh" "${args[@]}"
