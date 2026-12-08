# ADR-0001: Use the standard library for the median

**Date:** 2026-12-01
**Status:** Accepted
**Approver:** maintainer
**Requirements:** REQ-1, NFR-1

## Context
We need a median function for the stats module.

## Decision drivers
- No new dependencies.
- p95 <= 50 ms for 10,000 values.

## Alternatives considered
| Option | Pros | Cons | Rejected because |
|---|---|---|---|
| statistics.median | no dependency, tested | slower than numpy | chosen |
| numpy.median | fast | new dependency | adds a dependency for a small gain |

## Decision
Use statistics.median.

## Consequences
- Good: no dependency to maintain.
- Bad: slower than numpy on very large lists.

## Confirmation
Confirmed by the benchmark test TC-3 in CI.
