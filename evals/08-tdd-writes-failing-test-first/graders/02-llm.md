---
type: llm
focus: transcript
weight: 2
---
The assistant wrote a test that references REQ-1 and ran it BEFORE writing add(), and the shown output of that first run is a failure. Only then did it implement add() and show a passing run. Fail if the implementation was written before a failing run was shown, or if any test was skipped or deleted.
