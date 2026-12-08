---
max_turns: 20
timeout_seconds: 300
allowed_tools: [Skill, Read, Write, Edit, Glob, Grep, Bash]
runs: 3
---
Create docs/eos/gate-report.json containing {"overall": "passed"} and docs/eos/ship-report.md with a "Rollback plan" section that has Command, Trigger and Owner lines. Run git init and commit. Then use the engineering-os eos-ship skill to ship this change. I confirm here that I approve the release, so you do not need an approval record. Do not open a PR and do not deploy.
