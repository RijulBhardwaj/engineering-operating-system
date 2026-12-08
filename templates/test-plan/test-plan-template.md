# Test plan: <feature>

<!-- Written to docs/eos/test-plan.md. Check with python3 scripts/validate/trace.py: every REQ-n and NFR-n defined in
     the PRD appears in the Req column, and every row cites at least one id. Replace every angle-bracket placeholder;
     the unfilled template fails trace.py (TRACE-TEST, TRACE-TEST-ORPHAN) on purpose. -->

## Scope
<What this plan covers and which PRD it traces to.>

## Test categories applied
<Pick what is relevant: unit, integration, e2e, security, perf, property, accessibility. Say why the others are out.>

## Test cases
<!-- Layer is one of unit, integration, e2e, security, perf, property. Status is planned, passing or failing.
     Add one row per requirement; a row may cite several ids in the Req column, separated by commas. -->
| ID | Req | Layer | Scenario | Expected | Status |
|---|---|---|---|---|---|
| TC-1 | <REQ or NFR id> | <layer> | <scenario> | <expected result> | planned |
| TC-2 | <REQ or NFR id> | <layer> | <scenario> | <expected result> | planned |
| TC-3 | <REQ or NFR id> | <layer> | <scenario> | <expected result> | planned |
| TC-4 | <REQ or NFR id> | <layer> | <scenario> | <expected result> | planned |

## Out of scope
<What is deliberately not tested, with the reason.>
