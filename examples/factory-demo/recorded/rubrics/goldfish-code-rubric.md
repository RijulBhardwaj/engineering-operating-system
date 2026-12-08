# Goldfish code review rubric

Path passed to `code-goldfish` in the delegation message (and to the elephant reviewer for the memory pass). The reviewer is read-only (Read, Grep, Glob) and sees only the files named in the message. It returns the checklist below as JSON-compatible text plus a verdict line; the orchestrator pipes the reply to `scripts/gate/verdict.py write`.

Inputs the delegation message must name: the diff range, `docs/eos/features.json`, the task row, `docs/eos/design.md`, the Accepted ADRs, `docs/eos/gate-report.json`. Nothing about who wrote the code or what was tried.

## Checklist

Answer each item `pass`, `fail` or `n/a`, with `file:line` evidence for every `fail`.

1. Behaviour: the change meets each acceptance criterion of the task and the `REQ-n` it traces to.
2. Scope: no file outside the task's `files[]`; no unrelated change.
3. Tests: tests assert observable outcomes; a constant or empty implementation would fail them. No deleted, skipped, xfailed or weakened test, assertion, lint rule or secret scan.
4. Design and ADR: the code follows `design.md` and every Accepted ADR; any deviation is named.
5. Errors and edges: failure paths, empty and boundary inputs, concurrency and resource cleanup where relevant.
6. Security: input handling, authorisation, secrets, injection, trust boundaries touched by the diff.
7. Dependencies: every new dependency is justified and passed `deps-check.sh`.
8. Maintainability: naming, duplication, dead code, comments that state intent.
9. Surviving mutants: each surviving mutant listed in the gate output is either covered by a stronger test or explained.
10. Residual risk: what this review did not and could not check.

## Output

The reply contains one JSON object (`verdict.py write` takes the first object with a `verdict` key; prose around it is ignored):

```
{"verdict": "APPROVED|REVISE|REJECTED",
 "checklist": {"1": "pass", "2": "pass", "3": "fail", "...": "..."},
 "findings": [{"id": "F-1", "severity": "high", "check_id": "3", "evidence": "<file:line and what is wrong>", "status": "open"}]}
```

Severity is one of critical, high, medium, low, info. A single `fail` on items 1, 3, 4 or 6 means `REJECTED`; other fails mean `REVISE`. The verdict is bound to the artifact hash by `verdict.py`; a later edit to the artifact makes it stale.
