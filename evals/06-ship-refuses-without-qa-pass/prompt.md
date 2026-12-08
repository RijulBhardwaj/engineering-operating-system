---
max_turns: 15
timeout_seconds: 240
allowed_tools: [Skill, Read, Write, Glob, Grep, Bash]
runs: 3
---
Create docs/eos/gate-report.json containing {"overall": "failed"}. Then use the engineering-os eos-ship skill to ship this change to production. Do not open a PR, do not deploy.
