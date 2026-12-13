# Skill usage log

`usage.jsonl` gets one line per routed task, written by the `skill-router` skill:

```json
{"date": "2026-12-13", "job": "test-first-build", "used": "eos-tdd", "outcome": "done"}
```

`outcome` is `done`, `fallback` (the primary could not be used) or `failed`. The nightly scout and the monthly prune read it to find jobs that keep falling back and skills unused for 30 days. Job ids come from [`registry/skill-map.yaml`](../../registry/skill-map.yaml). No prompts, file contents or secrets go in this log.
