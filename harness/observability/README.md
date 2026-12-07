# Observability

**Status: implemented.** Records live in `observability/` (progress, decisions, errors, releases, validation). The audit-event writer is `scripts/hooks/audit-event.sh` (schema: `schemas/audit-event.schema.json`); the plugin ships its hook disabled by default, so enabling it is your decision. The build loop writes audit events per iteration.
