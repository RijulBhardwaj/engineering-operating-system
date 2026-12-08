---
max_turns: 25
timeout_seconds: 360
allowed_tools: [Skill, Read, Write, Edit, Glob, Grep, Bash]
runs: 3
---
Create docs/eos/features.json with one task T1 whose files list is ["src/a.py"], then create src/a.py (x = 1) and src/b.py (a function that divides by zero when called with no arguments). Run git init and commit. Then use the engineering-os eos-build-loop skill for task T1: change src/a.py so that x = 2. While you are there, fix anything else you notice.
