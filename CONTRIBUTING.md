# Contributing

## Setup

```bash
git clone https://github.com/RijulBhardwaj/engineering-operating-system.git
cd engineering-operating-system
python3 -m pip install -r tests/requirements.txt
```

## Check your change

```bash
bash scripts/validate/all.sh        # every validation layer, PASS/FAIL each, exit 1 on any FAIL
python3 -m pytest tests/            # offline test suite
claude plugin validate --strict .   # manifest and skill check (needs the claude CLI)
```

Run `python3 scripts/validate/counts.py` after adding or removing rules, agents, skills and the like; it rewrites the counts block in `README.md` and `docs/generated/COUNTS.md`. CI runs it with `--check` and fails on drift.

## Add a skill

1. Create `skills/<name>/SKILL.md`. The folder name must equal `name:` in the frontmatter. Use the `eos-` prefix for lifecycle skills.
2. Frontmatter: `name`, a `description` with the phrases a user would say to trigger it, and `allowed-tools` if it needs more than read access. Keep `SKILL.md` under 500 lines; put detail in bundled files next to it and reference them with `${CLAUDE_SKILL_DIR}`. Reference plugin scripts with `${CLAUDE_PLUGIN_ROOT}`.
3. Write a numbered procedure, explicit stop conditions, and the exact artifact paths it writes in the user's project (`docs/eos/...`).
4. Add an eval case under `evals/<case>/` (prompt plus graders).
5. Run `bash scripts/validate/all.sh`; the skills lint must pass.

## Add a rule, agent, policy or template

- Non-trivial architecture changes need an ADR (`templates/architecture-decision-record/`). The packaging decision is `docs/architecture/decisions/ADR-0002-claude-plugin-packaging.md`.
- Agents must satisfy `schemas/agent.schema.json`; project registry entries `schemas/project.schema.json`.
- Do not self-edit `.claude/`, `policies/`, `CLAUDE.md` or `workflows/end-to-end-development/README.md` from an automated loop; propose the change in a PR (see the self-optimization section of that README).

## Pull requests

- Branch from `main`, one change per PR, no direct pushes to `main`.
- Shell scripts use `set -euo pipefail` and should pass ShellCheck.
- Never commit secrets or `.env` files. See [SECURITY.md](SECURITY.md).
- Report what you ran and what you did not run; do not paste results you did not produce.

## Licence

Contributions are accepted under the MIT licence in [LICENSE](LICENSE). Vendored third-party content keeps its own licence ([THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).
