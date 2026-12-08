# Design: correct median

## Related PRD / ADR
PRD: REQ-1, REQ-2, REQ-3, NFR-1, NFR-2, NFR-3. ADR: ADR-0001.

## Architecture overview
```mermaid
---
title: Median fix components
---
flowchart LR
  caller["Caller script"] -->|calls median| stats["Stats module"]
  stats -->|rejects empty list| validator["Input validator"]
```
Legend: boxes are components, arrows are calls labelled with the action.

## Components
### Caller script
Calls median (REQ-1, REQ-2).
### Stats module
Sorts a copy of the input and returns the middle value or the mean of the middle pair (REQ-1, REQ-2, NFR-1, NFR-2, NFR-3).
### Input validator
Raises ValueError for an empty list (REQ-3).

## Data model
| Entity | Owner | PII | Retention |
|---|---|---|---|
| Sample list | Stats module | no | not stored |

No migration is needed.
