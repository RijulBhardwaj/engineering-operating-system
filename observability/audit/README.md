# Audit events

Append-only JSON lines (`YYYY-MM-DD.jsonl`), one event per line, each valid against
[`schemas/audit-event.schema.json`](../../schemas/audit-event.schema.json).

Writer: `scripts/hooks/audit-event.sh` (no network; run with `--help`). The build/fix loop
(`scripts/loops/build-fix-loop.sh`) writes one `build_fix_iteration` event per iteration here by default.
`scripts/validate/schemas.py` validates every line in this folder.
