# Changelog

All notable changes to the engineering operating system itself (not individual projects).

## [Unreleased]

### Added (v1.1, 2026-12-07)
- Enforcement hooks: `PreToolUse` Bash guard and `Stop` QA-gate hook (missing, failing or stale report), both fail open; `scripts/hooks/run-py.sh` interpreter fallback.
- `source_fingerprint` in `gate-report.json` for staleness checks.
- `scripts/validate/trace.py`: PRD `REQ-n` -> tasks -> tests traceability with orphan detection.
- `scripts/goldfish/fresh-review.sh`: goldfish review in a separate `claude -p` process, subagent fallback.
- Skills `eos-tdd`, `eos-debug`, `eos-verify`; EARS acceptance criteria and a clarify step in `eos-init` / `eos-spec`.
- `docs/STAGES.md`: stage-by-stage comparison with Spec Kit, superpowers, Kiro, Trail of Bits and Anthropic plugins.
- skills-lint rejects duplicate frontmatter keys. Evals 08 and 09.

### Changed (v1.1)
- `.claude/rules/ai-code-qa-gate.md` no longer names the owner's machine; that note moved to `knowledge/examples/profile/`.

### Added
- Claude Code plugin packaging (`engineering-os`, marketplace `eos`): manifests, eight `eos*` skills, an advisory SessionStart hook and a disabled-by-default audit hook, plus an ADR for the packaging decision.
- Validation layers, capped build/fix loop, project gate, audit-event writer, sample app, tests and CI jobs (`scripts/`, `tests/`, `examples/`, `.github/workflows/`).
- `LICENSE` (MIT), `THIRD_PARTY_NOTICES.md`, `CONTRIBUTING.md`, `ROADMAP.md`; reporting section in `SECURITY.md`.
- `bootstrap/doctor.sh --json` and `--plugin-mode`.
- Real content for the code-review, deployment, autonomous-development, testing and specification-driven-development workflow pages, and for each harness module README.

### Changed
- README rewritten: honest quickstart, counts generated between markers, the unverified `PASS=9` badge replaced by CI status.
- `FINAL_IMPLEMENTATION_REPORT.md` counts corrected; closed gaps marked.
- `doctor.sh` / `doctor.ps1`: a missing `gh` login, `~/.claude` or global CLAUDE.md link is now a WARN, never a failure.
- Owner's personal profile moved to `knowledge/examples/profile/`; registry entries marked as an example overlay.

### Fixed
- Removed the claim that the doctor check result is `PASS=9 WARN=0` from the README.

### Added
- Initial bootstrap of the engineering operating system: CLAUDE.md routing layer, agent personas, rules, bootstrap scripts, ADR process, project registry, CI quality gates. See `FINAL_IMPLEMENTATION_REPORT.md`.
