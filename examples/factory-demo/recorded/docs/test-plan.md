# Test plan: correct median

## Test cases
| ID | Req | Layer | Scenario | Expected | Status |
|---|---|---|---|---|---|
| TC-1 | REQ-1 | unit | median of [3, 1, 2] | returns 2 | planned |
| TC-2 | REQ-2 | unit | median of [1, 2, 3, 4] | returns 2.5 | planned |
| TC-3 | REQ-3 | unit | median of [] | raises ValueError | planned |
| TC-4 | NFR-1 | perf | 100,000 values | p95 <= 200 ms | planned |
| TC-5 | NFR-2 | unit | list before and after the call | list unchanged | planned |
| TC-6 | NFR-3 | gate | quick gate | 0 failing tests | planned |
