# Process Monitor

**Status: on-demand script, not a daemon.** `scripts/health/process-check.sh` reports RUNNING, DONE or STALLED for a PID; it does not kill or retry anything. It was run against a live PID during the original build (see `observability/progress/`) and is not covered by the automated tests. An always-on watcher is in [ROADMAP.md](../../ROADMAP.md).
