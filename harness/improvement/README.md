# Improvement

**Status: manual procedure.** `scripts/discovery/registry-refresh-check.sh` re-checks registry entries against upstream metadata when you run it; there is no scheduled job. The stage 12 self-optimization loop in [workflows/end-to-end-development](../../workflows/end-to-end-development/README.md) says what it may and may not edit. Treat registry entries with an old `last_reviewed` as possibly stale.
