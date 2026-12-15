---
paths:
  - ".claude/agents/**"
  - "**/skills/**/SKILL.md"
  - "**/prompts/**"
  - "**/*prompt*"
  - "**/RUBRIC*.md"
---

# Prompt Engineering

How to write any prompt this system sends to a model: subagent briefs, agent and skill definitions, rubric/scorer prompts, and LLM calls inside a product. Source: Anthropic Applied AI, "Prompting 101 | Code w/ Claude" (youtube.com/watch?v=ysPbXH0LpIE), via an Instagram reel, adopted 2026-12-15 per explicit user instruction to apply it everywhere. Always-on short form: the brief checklist in `agent-coordination.md`.

## Skeleton (in this order)

1. **Task context** -- who the model is and what job it is doing, concretely. A prompt without the scenario makes the model guess the scenario (the talk's first draft read a car-accident form as a skiing accident).
2. **Tone context** -- e.g. factual, confident only where the evidence is.
3. **Background** -- the stable knowledge the task needs: what the inputs look like, what each field means, how humans usually fill them in, conventions of this repo. Stable content goes first (system prompt / agent body) so it can be cached and reused; it also tells the model what to expect before it sees the input.
4. **Detailed instructions, as an ordered procedure** -- the order of analysis matters: read and list the primary evidence first, then the secondary evidence, then reconcile them, then conclude. Tune granularity: over-specified steps make the model narrate every step.
5. **Examples** -- hard and borderline cases with the right answer, wrapped in tags (`<example>`). Prefer real past failures over easy happy-path cases. Production prompts accumulate them.
6. **Conversation history / prior state** -- only what is relevant (checkpoint, previous findings).
7. **The dynamic input** -- the per-run data (diff, file paths, item batch), in its own tag (`<input>`, `<diff>`, `<items>`).
8. **Immediate task + final reminders** -- restate the one thing to do now and the 2-3 rules that matter most (e.g. "conclude only where the evidence supports it"). Long prompts lose the middle; the end is read last.
9. **Output format** -- the exact shape: a JSON object, or the verdict in a named tag (`<verdict>`, `<final_assessment>`) so code can parse that part and ignore the reasoning.
10. **Prefill** (API calls only) -- start the assistant turn with `{` or the opening tag to remove preamble and force the format. Check current model docs first: some newer models do not accept an assistant prefill; use structured outputs / a JSON schema there instead.

## Rules that cut hallucination

- Delimit every section with XML tags named for what they hold, and refer to them by name ("using the rows in `<form_background>`").
- Give the model an explicit way out: "If the input is unreadable or the evidence is insufficient, say so and mark it UNVERIFIED; do not guess."
- Require evidence per claim: each finding cites the file:line, quote or field it rests on (already the house rule for agents; keep it in every new prompt).
- Ask for a conclusion only when the model is confident, and state what "confident" means for this task.

## Iterate empirically

- Start simple, run it on real inputs, read the failures, and add the missing context, step, or example. One change per iteration so the effect is attributable.
- Where the model offers extended thinking, read the thinking on failures to see how it misread the input; then write that fix into the prompt (cheaper than relying on thinking every run).
- Keep a small regression set of known-hard cases and re-run it after each prompt change. For scored prompts (rubrics, calibration), a prompt change is a new experiment version: never edit a prompt in place under a locked holdout.

## Checklist

- [ ] Scenario and role stated, not implied
- [ ] Stable background separated from per-run input, stable part first
- [ ] Ordered procedure for the analysis
- [ ] At least one hard example where the task is judgement-heavy
- [ ] Explicit "say you can't tell" exit, evidence required per claim
- [ ] Final reminder of the immediate task at the end
- [ ] Parseable output: JSON or a named verdict tag
- [ ] Tested on real inputs, including a past failure
