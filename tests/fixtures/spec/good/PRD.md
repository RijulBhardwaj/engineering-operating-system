# PRD: Median helper

## Problem statement
Analysts using the stats module cannot compute a median, so they copy values into spreadsheets.

## Target users
Analysts who call the stats module from scripts.

## Goals / non-goals
### Goals
- Provide a median function in the stats module.

### Non-goals
- Weighted medians.

## Functional requirements
- REQ-1: When a caller passes a non-empty list of numbers, the stats module shall return the median value.
- REQ-2: If the list is empty, then the stats module shall raise a ValueError.

## Non-functional requirements (perf, security, compliance, scale)
| ID | Characteristic | Target | Measurement method | Verification |
|---|---|---|---|---|
| NFR-1 | Performance efficiency | p95 <= 50 ms for a list of 10,000 values | pytest benchmark | TC-3 |
| NFR-2 | Reliability | 0 uncaught exceptions across 1,000 fuzz cases | property test | TC-4 |
| NFR-3 | Maintainability | Line coverage >= 90 % | coverage report | TC-5 |
| - | Security | N/A: pure function with no I/O or credentials | n/a | n/a |

## Constraints
Python standard library only.

## Success metrics
- 100 % of analyst scripts in the sample set use median() instead of a spreadsheet within 30 days.

## Open questions
| Question | Owner | Blocking |
|---|---|---|
| Should median() accept generators? | maintainer | no |

## Assumptions
| Assumption | Owner | Status |
|---|---|---|
| Inputs fit in memory | maintainer | confirmed |
