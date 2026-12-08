# Design: median helper

## Related PRD / ADR
PRD: REQ-1, REQ-2, NFR-1, NFR-2, NFR-3. ADR: ADR-0001.

## Architecture overview
```mermaid
---
title: Median helper components
---
flowchart LR
  caller["Caller script"] -->|calls median| stats["Stats module"]
  stats -->|validates input| validator["Input validator"]
```
Legend: boxes are components, arrows are calls labelled with the action.

## Components
### Caller script
Calls median (REQ-1).
### Stats module
Computes the median (REQ-1, NFR-1, NFR-3).
### Input validator
Handles errors appropriately.

## Data model
TBD: <fill in entities>

| Entity | Owner | PII | Retention |
|---|---|---|---|
| Sample list | Stats module | no | not stored |

No migration is needed.
