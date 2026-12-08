# PRD: Correct median for even-length input

## Problem statement
`sample_app.stats.median` returns the upper middle element for even-length input, so `median([1, 2, 3, 4])` gives 3 instead of 2.5. Analysts who call it from scripts get wrong summaries and have no signal that they are wrong.

## Target users
Analysts who call the stats module from scripts and compare its output with a spreadsheet.

## Goals / non-goals
### Goals
- Return the arithmetic mean of the two middle values for even-length input.
- Keep the existing odd-length and empty-input behaviour.

### Non-goals
- Weighted medians.
- Accepting generators or other non-sequence input.

## Functional requirements
| ID | Priority | Requirement (EARS) | Acceptance condition |
|---|---|---|---|
| REQ-1 | Must | When a caller passes a list with an odd number of values, the stats module shall return the middle value of the sorted list. | `median([3, 1, 2])` returns 2. |
| REQ-2 | Must | When a caller passes a list with an even number of values, the stats module shall return the mean of the two middle values of the sorted list. | `median([1, 2, 3, 4])` returns 2.5. |
| REQ-3 | Must | If the list is empty, then the stats module shall raise a ValueError. | `median([])` raises ValueError. |

## Non-functional requirements (perf, security, compliance, scale)
| ID | Characteristic | Target | Measurement method | Verification |
|---|---|---|---|---|
| NFR-1 | Performance efficiency | p95 <= 200 ms for a list of 100,000 values | timed pytest case | TC-4 |
| NFR-2 | Reliability | 0 changes to the caller's list across 1 call | pytest equality check | TC-5 |
| NFR-3 | Maintainability | 0 failing tests in the quick gate | `scripts/gate/run.sh --quick` | TC-6 |
| NFR-4 | Security | N/A: pure function with no I/O, credentials or network | n/a | n/a |

## Constraints
Python standard library only; the public name and signature `median(values)` do not change.

## Success metrics
- 0 failing tests in the sample app after the change, measured in the quick gate on the shipped commit.

## Open questions
| Question | Owner | Blocking |
|---|---|---|
| Should median() accept generators? | maintainer | no |

## Assumptions
| Assumption | Owner | Status |
|---|---|---|
| Inputs fit in memory | maintainer | confirmed |

## Glossary
| Term | Meaning |
|---|---|
| median | The middle value of a sorted list; for an even count, the mean of the two middle values. |
