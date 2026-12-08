# ADR-0001: Fix median with a sorted copy and the standard library

**Date:** 2026-12-08
**Status:** Accepted
**Approver:** maintainer
**Requirements:** REQ-2, NFR-1

## Context
The stats module computes the median by indexing a sorted copy at `len // 2`, which is wrong for even-length input.

## Decision drivers
- No new dependencies (PRD constraint).
- p95 <= 200 ms for 100,000 values.

## Alternatives considered
| Option | Pros | Cons | Rejected because |
|---|---|---|---|
| Branch on parity in the existing function | smallest change, no dependency | keeps our own code | chosen |
| statistics.median | tested in the standard library | changes the error type for empty input | would raise StatisticsError instead of ValueError (REQ-3) |
| numpy.median | fast | new dependency | PRD allows the standard library only |

## Decision
Keep the sorted-copy approach and return the mean of the two middle values when the length is even.

## Consequences
- Good: one function changes, no dependency, input list is not mutated.
- Bad: sorting is O(n log n); acceptable for the stated target.

## Confirmation
Confirmed by TC-2 and the timed case TC-4 in CI.
