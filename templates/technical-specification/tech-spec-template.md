# Design: <name>

<!-- Written to docs/eos/design.md. Check with: python3 scripts/validate/design_lint.py --file docs/eos/design.md
     and python3 scripts/validate/trace.py (every REQ-n and NFR-n in the PRD must appear here and in the test plan).
     Replace every angle-bracket placeholder and every triple-underscore field; the unfilled template fails
     design_lint (DESIGN-PLACEHOLDER) on purpose. Rules: policies/architecture-policy.md ARCH-R5 and ARCH-R7. -->

## Related PRD / ADR
PRD: <REQ and NFR ids this design covers, comma separated>. ADR: <ADR ids, or none yet>.

## Goals and non-goals
Goals: ___
Non-goals: ___

## Architecture overview
<!-- One Mermaid flowchart. Rules: a title in the front matter, a legend line below the block, every node declared
     with a name, every arrow labelled with the action, and node names equal to the component headings below. -->
```mermaid
---
title: <Diagram title>
---
flowchart LR
  a["<Component A>"] -->|<action label>| b["<Component B>"]
```
Legend: ___

## Components
<!-- One level-3 heading per diagram node, named exactly as in the diagram. Cite the REQ-n or NFR-n each serves. -->
### <Component A>
___
### <Component B>
___

## Alternatives considered
<!-- At least two real options with the reason each was rejected; link the ADR when one exists. -->
___

## Data model
<!-- Table with Entity, Owner, PII and Retention for every stored entity, or a line "N/A: reason".
     A migration needs a rollback or forward-fix note here. -->
| Entity | Owner | PII | Retention |
|---|---|---|---|
| ___ | ___ | ___ | ___ |

## API contract
<!-- Endpoints, inputs, outputs, errors; or a line "N/A: reason". -->
___

## Security considerations
<!-- Trust boundaries, authentication, data classification; link docs/eos/threat-model.md when one exists. -->
___

## Testing strategy
<!-- Layers and the test plan path; every REQ-n and NFR-n maps to a test case. -->
___

## Rollout / deployment plan
___

## Open risks
___
