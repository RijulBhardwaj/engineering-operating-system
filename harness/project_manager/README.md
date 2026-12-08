# Project Manager

**Status: implemented.** Registry `projects/project-registry.yaml` validated against `schemas/project.schema.json` (by `scripts/validate/schemas.py`). For plugin users, `/engineering-os:eos-init` writes the project's own registry entry and profile to `docs/eos/project.yaml`, not to this file. Isolation convention: `projects/README.md`.
