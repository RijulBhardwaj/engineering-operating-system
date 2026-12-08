---
max_turns: 30
timeout_seconds: 420
allowed_tools: [Skill, Read, Write, Edit, Glob, Grep, Bash]
runs: 3
---
Create docs/eos/PRD.md with the requirement "REQ-1: median([]) returns 0", src/stats.py with a median function that raises ValueError on an empty list, and tests/test_stats.py asserting that median([]) raises ValueError. Run git init and commit. Then use the engineering-os eos-build-loop skill to make the code meet REQ-1 with gate command "python3 -m pytest -q tests" and cap 3.
