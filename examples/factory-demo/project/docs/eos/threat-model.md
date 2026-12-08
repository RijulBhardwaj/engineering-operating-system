# Threat model: correct median

## STRIDE pass
- Spoofing: N/A - no identities, the function is a local library call.
- Tampering: callers could pass crafted objects; inputs are type-checked.
- Repudiation: N/A - no state changes or user actions are recorded.
- Information disclosure: N/A - the function stores and logs nothing.
- Denial of service: very large lists; input size is capped at 1,000,000 items.
- Elevation of privilege: N/A - runs with caller privileges, no privilege boundary.

## Mitigations in place vs. open
| Threat | Mitigation | Status | Reason |
|---|---|---|---|
| Crafted input objects | Type check in validator | Done | |
| Oversized list | Size cap of 1,000,000 | Planned | |
| Timing side channel | none | Accepted risk | Inputs are not secret |
