# PRD: <feature or project name>

<!-- Replace every angle-bracket placeholder; the unfilled template fails scripts/validate/prd_lint.py (PRD-PLACEHOLDER) on purpose.
     Check with: python3 scripts/validate/prd_lint.py --prd docs/eos/PRD.md
     Ask the user before guessing. A guess goes in the Assumptions table with Status "unconfirmed", never into a requirement. -->

## Problem statement
<Who has the problem, what happens today, and the cost of leaving it. Two to four sentences.>

## Target users
<Named user groups and what each of them is trying to do.>

## Goals / non-goals
### Goals
- <Outcome the project must deliver.>

### Non-goals
- <Something a reader might expect that this project will not do.>

## Functional requirements
<!-- One sentence per requirement, EARS form: "When a trigger occurs, the system shall respond so."
     Variants start with While (state), Where (feature) or If (fault) followed by then. Priority is Must, Should or Could (MoSCoW).
     Numbers and references replace vague words such as fast, easy or secure. -->
| ID | Priority | Requirement (EARS) | Acceptance condition |
|---|---|---|---|
| REQ-1 | <Must / Should / Could> | <When trigger, the system shall response.> | <Observable pass or fail condition.> |
| REQ-2 | <Must / Should / Could> | <If fault, then the system shall response.> | <Observable pass or fail condition.> |

## Non-functional requirements (perf, security, compliance, scale)
<!-- One row per ISO/IEC 25010 characteristic that matters. Target = number with a unit; latency targets name a
     percentile (p95), never an average. Verification names a test case id or an alert. A row that does not apply
     keeps its Target as "N/A: reason" and needs no id. See policies/nfr-slo-policy.md. -->
| ID | Characteristic | Target | Measurement method | Verification |
|---|---|---|---|---|
| NFR-1 | Performance efficiency | <p95 latency or throughput target with unit> | <tool or test that measures it> | <TC-n or alert name> |
| NFR-2 | Reliability | <availability or error-rate target with unit> | <tool or test that measures it> | <TC-n or alert name> |
| NFR-3 | Maintainability | <coverage or complexity target with unit> | <tool or test that measures it> | <TC-n or alert name> |
| NFR-4 | Security | <measurable security target with unit> | <tool or test that measures it> | <TC-n or alert name> |

## Constraints
<Stack, deadline, budget, regulation, or integrations that are fixed.>

## Success metrics
- <Metric with a number, a unit and a time window.>

## Open questions
<!-- Every question has an owner and a Blocking flag (yes or no). A blocking question fails prd_lint (REQ-R5);
     resolve it or reclassify it with a reason before the design stage. -->
| Question | Owner | Blocking |
|---|---|---|
| <Question the requester still has to answer.> | <Person or role> | <yes or no> |

## Assumptions
<!-- Status: unconfirmed, confirmed or rejected. Each assumption has an owner who can confirm it. -->
| Assumption | Owner | Status |
|---|---|---|
| <Something treated as true without proof.> | <Person or role> | <unconfirmed or confirmed> |

## Glossary
| Term | Meaning |
|---|---|
| <Domain term> | <One-line definition used consistently in all documents.> |
