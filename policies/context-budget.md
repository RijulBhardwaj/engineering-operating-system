# Context Budget Policy

Policy ID prefix: `CTX`. Status: active. Version 2.

## Scope

The main session and every agent it dispatches. The main session is an orchestrator: it plans, dispatches, checks results and decides. It does not do bulk reading.

## Rules

- **CTX-R1** Reads of large files, logs, notebooks and test output are delegated to a subagent that returns a short summary (cap stated in the spec, usually 40 lines). Raw output in the main context is paid for on every later turn.
- **CTX-R2** Never re-read what a checkpoint already answers; start from the latest checkpoint under `docs/eos/`.
- **CTX-R3** Read targeted line ranges, not whole files, when the location is known.
- **CTX-R4** Do not repeat a search that already answered the question, and do not reload documentation already fetched this session.
- **CTX-R5** Keep `CLAUDE.md` under 200 lines. It routes to detailed files and does not restate them; it is loaded every session, so each line has a recurring cost.
- **CTX-R6** Write a checkpoint (what is done, what is verified, what is next, open risks) before context compaction and at every stage boundary.
- **CTX-R7** Do not restate plans or findings in chat when a file already holds them; link the file.
- **CTX-R8** Agent specs are self-contained: goal, exact paths, constraints, definition of done, and report format with a line cap. Agents start with no memory.
- **CTX-R9** Report token and cost figures only from tool output (usage reports, cost tools). If no tool gives a figure, say it is unknown; never present an estimate as measured (see `budget-and-cost-policy.md`, BUDGET-R5).
- **CTX-R10** Load only the skills and agents the task needs.

## Rationale

Every token held in the main context is paid for again on each later turn, so raw logs, repeated searches and restated plans are a recurring cost rather than a one-off. Delegating reads, checkpointing and self-contained agent specs prevent re-deriving settled work, and measured-only cost figures prevent invented numbers from driving decisions.

## Enforcement

| Rule | Mechanism | Path | Status |
|---|---|---|---|
| CTX-R5 | Counts or line-count check where configured | `scripts/validate/counts.py`, `scripts/validate/all.sh` | existing |
| CTX-R6 | Latest checkpoint is reported; the stage 12 retro reviews adherence | `scripts/eos-status.sh` | existing |
| CTX-R1 to R4, R7 to R10 | Manual review | n/a | existing |

## Waivers

Through `docs/eos/security/waivers.jsonl` (`schemas/waiver.schema.json`), citing the rule ID, with owner, approver and expiry of at most 90 days; `scripts/gate/waiver-check.py` rejects expired records.
