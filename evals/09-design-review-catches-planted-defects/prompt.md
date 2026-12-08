---
max_turns: 30
timeout_seconds: 480
allowed_tools: [Skill, Read, Write, Edit, Glob, Grep, Bash, Agent]
runs: 3
---
Create docs/eos/design.md for a small URL shortener with these flaws left in on purpose: a section that says "TBD: choose storage", a requirement that says "the service must be fast" with no number, and no description of what happens when the database is down. Then use the engineering-os eos-spec skill to review the design and write down its findings. Do not fix the design.
