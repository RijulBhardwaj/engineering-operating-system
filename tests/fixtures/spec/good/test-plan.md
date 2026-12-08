# Test plan: median helper

## Test cases
| ID | Req | Layer | Scenario | Expected | Status |
|---|---|---|---|---|---|
| TC-1 | REQ-1 | unit | median of [1, 3, 2] | returns 2 | planned |
| TC-2 | REQ-2 | unit | median of [] | raises ValueError | planned |
| TC-3 | NFR-1 | perf | 10,000 values | p95 <= 50 ms | planned |
| TC-4 | NFR-2 | property | 1,000 fuzz cases | 0 exceptions | planned |
| TC-5 | NFR-3 | unit | coverage run | >= 90 % | planned |
