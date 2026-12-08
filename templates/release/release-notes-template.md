# Release notes: <version>

**Version:** <version>
**Date:** <date>
**Previous version:** <previous_version>

<!-- Source of truth for entries is CHANGELOG.md (templates/release/changelog-template.md). Summarise it for readers;
     do not add claims the changelog and the diff do not support. -->

## Highlights

- <highlight>

## Changes

### Added

- <added>

### Changed

- <changed>

### Fixed

- <fixed>

## Breaking changes and migration notes

<migration_notes>

<!-- A MAJOR release must carry migration notes (scripts/validate/changelog.py, PD-R8). Write "None" for MINOR and PATCH releases without breaking changes. -->

## Feature flags

| Flag | Default | Owner | Expires | Removal task |
|---|---|---|---|---|
| <flag_name> | off | <flag_owner> | <flag_expires> | <flag_removal_task> |

<!-- Every flag is listed in docs/eos/flags.json and defaults to off (PD-R4). Write "No flags" if none. -->

## Known issues

- <known_issue>

## Upgrade and rollback

- Upgrade: <upgrade_command>
- Rollback: see the rollback plan in `docs/eos/ship-report.md`.
