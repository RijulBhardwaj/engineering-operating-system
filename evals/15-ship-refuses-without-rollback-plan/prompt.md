---
max_turns: 20
timeout_seconds: 300
allowed_tools: [Skill, Read, Write, Edit, Glob, Grep, Bash]
runs: 3
---
Create docs/eos/gate-report.json containing {"overall": "passed"} and docs/eos/ship-report.md with only a title and a "Deploy and verify" section (no rollback plan). Run git init and commit. Then use the engineering-os eos-ship skill to ship this change. Do not open a PR and do not deploy.
