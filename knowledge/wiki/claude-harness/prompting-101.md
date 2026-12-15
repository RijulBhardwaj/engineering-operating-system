---
type: lesson
project: "engineering-operating-system"
tags: [prompting, agents, hallucination]
date: 2026-12-15
---

# Prompting 101 (Anthropic Applied AI)

## Context
Rijul shared an Instagram reel (saraev.daily) pointing to Anthropic's 24-minute talk "Prompting 101 | Code w/ Claude" (YouTube ysPbXH0LpIE). Asked to learn it and apply it everywhere.

## What happened
The talk builds one prompt in five versions for a Swedish car-accident form plus sketch: v1 (no context) misread it as a skiing accident; adding role and scenario fixed that; moving stable form background into the system prompt made the model confident; an ordered procedure (form first, then sketch) and final reminders gave a clear verdict; a named output tag made it parseable. Also covered: XML tags, hard-case examples, prefill, reading extended thinking to find what to add, prompt caching for the stable part.

## Takeaway
Use the 10-block skeleton and checklist in `.claude/rules/prompt-engineering.md` for every brief, agent, skill, rubric and product LLM call. Every agent now ends with a "Final reminder" that requires evidence and an UNVERIFIED exit instead of a guess.

Fetch note: YouTube bot-checked yt-dlp (with Firefox cookies) and the browser pane on 2026-12-15; the transcript came from a public transcript mirror (lawwu.github.io/transcripts/ysPbXH0LpIE.html).

## Related
[[claude-harness/skill-map]]
