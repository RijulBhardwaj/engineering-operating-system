# Data Retention Policy

## Rules

1. Observability logs and audit records (for example under `observability/` or `docs/eos/`) are append-only in intent. Do not edit history; add a new entry.
2. No personal or sensitive data in audit logs. Reference an external system (issue number, ticket id) instead of pasting content.
3. Each data class has a stated retention period in the project docs. Without one, default to the shortest period that meets the purpose.
4. Application logs: keep 30 to 90 days unless a regulation requires more; redact per `data-handling.md`.
5. Audit and security logs: keep at least 1 year. After that they may be archived or compressed.
6. Never silently delete logs still referenced by an open project, incident or investigation.
7. User data is deleted or anonymised on request or when its purpose ends. Backups expire on a defined schedule.
8. Deleting production data needs explicit human approval (see `human-approval-points.md`).
9. Test and staging data are synthetic and may be purged freely.
10. Checkpoints and retro notes hold no personal data, so they can be kept indefinitely.

## Checked by

- Rule 2: manual review (the gate scans for credentials, not PII).
- Rules 3 to 8: manual review at stage 9 (compliance) and stage 12.
