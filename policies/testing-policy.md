# Testing Policy

## Rules

1. Follow the test pyramid: many unit tests, fewer integration tests, few end-to-end tests. Add security, regression and performance tests where the risk justifies them.
2. Write tests first for new behaviour; for a bug, write a test that reproduces it before the fix.
3. Every non-trivial logic path (branch, loop, parser, money or security path) has a runnable test.
4. Cover these edge cases: empty and null input, boundary values, malformed data, concurrent access, and error conditions.
5. Never report a skipped, flaky-skipped or xfail test as passing. Report skips as skips.
6. A known-failing test marked skip or xfail cannot merge without a linked issue stating why and when it will be fixed.
7. Run mutation testing where the platform supports it (for example Stryker for JS/TS, mutmut for Python on Linux). If it cannot run, say so; do not fake it.
   Why: a green suite with weak assertions is false confidence.
8. Coverage targets are set per project in its registry entry, not as a blanket number.
9. Tests use synthetic data and do not depend on network or execution order.
10. Integration tests prove new code works with existing modules, not only in isolation.

## Checked by

- `scripts/gate/run.sh` runs lint, type check, tests and security scan and writes `docs/eos/gate-report.json`.
- `scripts/hooks/stop_gate.py` blocks finishing on a missing, failing or stale report.
- `scripts/validate/trace.py`: each REQ-n has a test.
- Rules 4, 6, 7: manual review.
