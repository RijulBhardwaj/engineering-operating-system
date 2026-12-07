# Third-party notices

The MIT licence in [`LICENSE`](LICENSE) covers this repository's own content. The folders
below under `harness/skills/` are vendored from upstream projects and keep their upstream
licences. Each upstream licence was checked against the upstream repository on 2026-12-07.
These folders are not part of the `engineering-os` plugin skills (`skills/`); they are
optional harness material for the repository owner's own setup.

| Folder | Upstream | Licence | Licence file |
|---|---|---|---|
| `harness/skills/unslop/` | https://github.com/heydamir/unslop (Damir Sokolovsky, @heydamir) | CC BY 4.0 | `harness/skills/unslop/LICENSE` |
| `harness/skills/agent-desktop/` | https://github.com/vercel-labs/agent-desktop (Vercel Labs) | Apache-2.0 | `harness/skills/agent-desktop/LICENSE` |
| `harness/skills/rag-architect/` | https://github.com/Jeffallan/claude-skills (Jeffallan) | MIT | `harness/skills/rag-architect/LICENSE` |
| `harness/skills/git-worktree/` | https://github.com/FlorianBruniaux/claude-code-ultimate-guide (`examples/skills/git-worktree`) | CC BY-SA 4.0 | see below |

## unslop (CC BY 4.0)

Created by Damir Sokolovsky ([@heydamir](https://x.com/heydamir)). Licensed under CC BY 4.0:
you may use, change and share it, including commercially, if you credit the author and link
back to https://github.com/heydamir/unslop. Files are vendored unchanged. Do not remove the
credit in `harness/skills/unslop/SKILL.md` from any copy.

## agent-desktop (Apache-2.0)

From https://github.com/vercel-labs/agent-desktop, Apache License 2.0 (full text in
`harness/skills/agent-desktop/LICENSE`). This repository vendors only the skill files
(`agent-desktop`, `agent-desktop-windows`, `jev-desktop`), not the agent-desktop binary or
source.

## rag-architect (MIT)

From https://github.com/Jeffallan/claude-skills (`skills/rag-architect`), maintained by
Jeffallan. The upstream MIT licence text is reproduced in
`harness/skills/rag-architect/LICENSE` (upstream states "Copyright (c) 2025" with no named
holder).

## git-worktree (CC BY-SA 4.0, share-alike)

From https://github.com/FlorianBruniaux/claude-code-ultimate-guide, file
`examples/skills/git-worktree/SKILL.md`. The upstream repository's root `LICENSE` is
Attribution-ShareAlike 4.0 International (https://creativecommons.org/licenses/by-sa/4.0/).
Its README also says reusable templates use CC0 1.0 and to check the licence files for mixed
content; we could not confirm a separate CC0 grant for this skill, so we apply the stricter
CC BY-SA 4.0.

Attribution: "git-worktree" by Florian Bruniaux, from claude-code-ultimate-guide, licensed
CC BY-SA 4.0. Share-alike: if you adapt this skill and distribute the result, you must
release your adaptation under CC BY-SA 4.0 (or a compatible licence). The file is vendored
unchanged here; the share-alike condition applies to that file and adaptations of it, not to
the rest of this repository.
