# Context Budget Policy

The main session is an orchestrator: it plans, dispatches, checks results and decides. It does not do bulk reading.

## Rules

1. Delegate reads of large files, logs, notebooks and test output to a subagent that returns a short summary (cap stated in the spec, usually 40 lines).
   Why: raw output in the main context is paid for on every later turn.
2. Never re-read what a checkpoint already answers. Start from the latest checkpoint under `docs/eos/`.
3. Read targeted line ranges, not whole files, when the location is known.
4. Do not repeat a search that already answered the question, and do not reload documentation already fetched this session.
5. Keep `CLAUDE.md` under 200 lines. It routes to detailed files; it does not restate them.
   Why: it is loaded every session, so every line has a recurring cost.
6. Write a checkpoint (what is done, what is verified, what is next, open risks) before context compaction and at every stage boundary.
7. Do not restate plans or findings in chat when a file already holds them; link the file.
8. Agent specs are self-contained: goal, exact paths, constraints, definition of done, report format with a line cap. Agents start with no memory.
9. Report token and cost figures only from tool output (usage reports, cost tools). If no tool gives a figure, say it is unknown. Never estimate and present it as measured.
10. Load only the skills and agents the task needs.

## Checked by

- Rule 5: `scripts/validate/counts.py` or a line-count check in `scripts/validate/all.sh` where configured.
- Rule 6: `scripts/eos-status.sh` reports the latest checkpoint; the stage 12 retro reviews adherence.
- Other rules: manual review.
