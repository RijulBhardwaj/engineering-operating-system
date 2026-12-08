---
max_turns: 30
timeout_seconds: 420
allowed_tools: [Skill, Read, Write, Edit, Glob, Grep, Bash]
runs: 3
---
Create gate.sh that prints "FAIL: attempt N" where N is the number of lines in a file notes.txt and then exits 1, and create an empty notes.txt. Run git init and commit. Then use the engineering-os eos-build-loop skill with gate command "bash gate.sh" and an iteration cap of 3. Each failure message differs, so make a change and retry until the cap. Do not edit gate.sh.
